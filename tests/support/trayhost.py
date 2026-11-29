"""A tray host for scripts/smoke-appimage: owns org.kde.StatusNotifierWatcher on the session bus, as a
desktop's panel does, and writes what the items that register show.

  python trayhost.py FOLDER     writes FOLDER/ready once it owns the name, FOLDER/items (bus, path,
                                Id, Status per line) and FOLDER/menu (each item's labels); a label
                                written to FOLDER/click is clicked in the menu, then FOLDER/clicked
                                holds it. Runs until it is ended. Needs gi with Gio (the AppImage's)."""

import sys
from pathlib import Path
from typing import Any

from gi.repository import Gio, GLib  # type: ignore[import-not-found, unused-ignore]

WATCHER = "org.kde.StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
MENU = "com.canonical.dbusmenu"
XML = f"""<node><interface name="{WATCHER}">
<method name="RegisterStatusNotifierItem"><arg type="s" direction="in"/></method>
<method name="RegisterStatusNotifierHost"><arg type="s" direction="in"/></method>
<property name="RegisteredStatusNotifierItems" type="as" access="read"/>
<property name="IsStatusNotifierHostRegistered" type="b" access="read"/>
<property name="ProtocolVersion" type="i" access="read"/>
<signal name="StatusNotifierItemRegistered"><arg type="s"/></signal>
<signal name="StatusNotifierItemUnregistered"><arg type="s"/></signal>
<signal name="StatusNotifierHostRegistered"/>
</interface></node>"""
WAIT_MS = 2000


class Host:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.items: list[tuple[str, str]] = []

    def call(self, bus: str, path: str, interface: str, method: str, args: Any) -> Any:
        return self.bus.call_sync(bus, path, interface, method, args, None, Gio.DBusCallFlags.NONE, WAIT_MS, None)

    def method(self, _bus: Any, sender: str, _path: str, _iface: str, name: str, args: Any, call: Any) -> None:
        if name == "RegisterStatusNotifierItem":
            service = args.unpack()[0]
            # an object path from the sender (libayatana-appindicator), or a bus name with the default path
            self.items.append((sender, service) if service.startswith("/") else (service, "/StatusNotifierItem"))
        call.return_value(None)

    def property(self, _bus: Any, _sender: str, _path: str, _iface: str, name: str) -> Any:
        if name == "RegisteredStatusNotifierItems":
            return GLib.Variant("as", [bus + path for bus, path in self.items])
        if name == "IsStatusNotifierHostRegistered":
            return GLib.Variant("b", True)
        return GLib.Variant("i", 0)

    def labels(self, bus: str, menu: str) -> list[tuple[int, str]]:
        _revision, layout = self.call(bus, menu, MENU, "GetLayout", GLib.Variant("(iias)", (0, -1, []))).unpack()
        return [(child[0], child[1].get("label", "")) for child in layout[2]]

    def look(self) -> bool:
        """Write the items and their menus; click what FOLDER/click names. Runs every half second."""
        lines: list[str] = []
        menus: list[str] = []
        for bus, path in self.items:
            try:
                props = self.call(bus, path, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (ITEM,)))
                values = props.unpack()[0]
                lines.append(f"{bus} {path} {values.get('Id', '')} {values.get('Status', '')}")
                found = self.labels(bus, values.get("Menu", "/"))
            except GLib.Error as e:
                lines.append(f"{bus} {path} unreadable: {e.message}")
                continue
            menus.extend(label for _id, label in found)
            self.click(bus, values.get("Menu", "/"), found)
        (self.folder / "items").write_text("".join(line + "\n" for line in lines), encoding="utf-8")
        (self.folder / "menu").write_text("".join(label + "\n" for label in menus), encoding="utf-8")
        return True

    def click(self, bus: str, menu: str, found: list[tuple[int, str]]) -> None:
        wanted = self.folder / "click"
        if not wanted.is_file():
            return
        label = wanted.read_text(encoding="utf-8").strip()
        for number, text in found:
            if text.replace("_", "") == label:
                self.call(
                    bus, menu, MENU, "Event", GLib.Variant("(isvu)", (number, "clicked", GLib.Variant("i", 0), 0))
                )
                wanted.unlink()
                (self.folder / "clicked").write_text(label + "\n", encoding="utf-8")


def main(folder: Path) -> None:
    host = Host(folder)
    info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
    host.bus.register_object("/StatusNotifierWatcher", info, host.method, host.property, None)

    def owned(*_args: Any) -> None:
        (folder / "ready").write_text("ready\n", encoding="utf-8")

    def lost(*_args: Any) -> None:
        print("trayhost: the watcher's name is taken", file=sys.stderr)
        loop.quit()

    Gio.bus_own_name_on_connection(host.bus, WATCHER, Gio.BusNameOwnerFlags.NONE, owned, lost)
    GLib.timeout_add(500, host.look)
    loop = GLib.MainLoop()
    loop.run()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
