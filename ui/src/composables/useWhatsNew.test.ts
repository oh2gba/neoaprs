import { nextTick, ref } from "vue";
import { beforeEach, describe, expect, it } from "vitest";
import { useWhatsNew } from "@/composables/useWhatsNew";
import { compareVersions } from "@/lib/releasenotes";

beforeEach(() => localStorage.clear());

const seen = (): string | null => localStorage.getItem("NeoAPRS.seen-version");

describe("useWhatsNew", () => {
  it("on a first visit only remembers the version, when it is known", async () => {
    const version = ref("");
    const whatsNew = useWhatsNew(version);
    expect(seen()).toBeNull();
    version.value = "0.12.0";
    await nextTick();
    expect(whatsNew.updatedFrom.value).toBeNull();
    expect(seen()).toBe("0.12.0");
  });

  it("has the line after an update, from the version this browser saw before, until it is dismissed; then not again for that version", () => {
    localStorage.setItem("NeoAPRS.seen-version", "0.10.2");
    const first = useWhatsNew(ref("0.12.0"));
    expect(first.updatedFrom.value).toBe("0.10.2");
    expect(seen()).toBe("0.10.2");
    expect(useWhatsNew(ref("0.12.0")).updatedFrom.value).toBe("0.10.2");
    first.dismiss();
    expect(first.updatedFrom.value).toBeNull();
    expect(seen()).toBe("0.12.0");
    expect(useWhatsNew(ref("0.12.0")).updatedFrom.value).toBeNull();
  });

  it("opens the notes of every version since the one seen before from the line, which goes; and the notes of this version alone from Settings", () => {
    localStorage.setItem("NeoAPRS.seen-version", "0.11.0");
    const whatsNew = useWhatsNew(ref("0.12.0"));
    whatsNew.showUpdate();
    expect(whatsNew.open.value).toEqual({ version: "0.12.0", since: "0.11.0" });
    expect(whatsNew.updatedFrom.value).toBeNull();
    expect(seen()).toBe("0.12.0");
    whatsNew.close();
    expect(whatsNew.open.value).toBeNull();
    whatsNew.show();
    expect(whatsNew.open.value).toEqual({ version: "0.12.0", since: "" });
  });

  it("has no line for the same version, an older one (a copy put back) or a remembered text that is no version, and remembers the one that runs", () => {
    for (const before of ["0.12.0", "0.13.0", "nonsense"]) {
      localStorage.setItem("NeoAPRS.seen-version", before);
      expect(useWhatsNew(ref("0.12.0")).updatedFrom.value).toBeNull();
      expect(seen()).toBe("0.12.0");
    }
  });
});

describe("useWhatsNew with the version the daemon was updated from", () => {
  it("opens from Settings the notes of every version after the one the daemon was updated from, two versions back", () => {
    localStorage.setItem("NeoAPRS.seen-version", "0.43.0");
    const whatsNew = useWhatsNew(ref("0.43.0"), ref("0.42.2"));
    expect(whatsNew.updatedFrom.value).toBeNull();
    whatsNew.show();
    expect(whatsNew.open.value).toEqual({ version: "0.43.0", since: "0.42.2" });
  });

  it("goes back from the line to the older of the browser's and the daemon's version", () => {
    localStorage.setItem("NeoAPRS.seen-version", "0.42.1");
    const whatsNew = useWhatsNew(ref("0.44.0"), ref("0.41.0"));
    expect(whatsNew.updatedFrom.value).toBe("0.41.0");
    whatsNew.showUpdate();
    expect(whatsNew.open.value).toEqual({ version: "0.44.0", since: "0.41.0" });
    localStorage.setItem("NeoAPRS.seen-version", "0.40.4");
    expect(useWhatsNew(ref("0.44.0"), ref("0.41.0")).updatedFrom.value).toBe("0.40.4");
  });

  it("takes the daemon's version when it comes with the hello after the page started", async () => {
    localStorage.setItem("NeoAPRS.seen-version", "0.42.0");
    const [version, before] = [ref(""), ref("")];
    const whatsNew = useWhatsNew(version, before);
    version.value = "0.44.0";
    before.value = "0.41.0";
    await nextTick();
    expect(whatsNew.updatedFrom.value).toBe("0.41.0");
  });

  it("leaves the daemon's version out when it is no version, the running one or a newer one", () => {
    for (const daemon of ["", "nonsense", "0.43.0", "0.44.0"]) {
      const whatsNew = useWhatsNew(ref("0.43.0"), ref(daemon));
      whatsNew.show();
      expect([daemon, whatsNew.open.value]).toEqual([daemon, { version: "0.43.0", since: "" }]);
    }
  });
});

describe("compareVersions", () => {
  it("compares as the daemon does: by number, a missing part as 0, a candidate before its release", () => {
    expect(compareVersions("0.10.0", "0.9.0")).toBe(1);
    expect(compareVersions("0.9.0", "0.10.0")).toBe(-1);
    expect(compareVersions("1.0", "1.0.0")).toBe(0);
    expect(compareVersions("1.0.0-rc1", "1.0.0")).toBe(-1);
    expect(compareVersions("1.0.0-rc2", "1.0.0-rc1")).toBe(1);
  });
});
