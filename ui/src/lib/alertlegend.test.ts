import { afterEach, describe, expect, it, vi } from "vitest";
import { t } from "@/i18n";
import { alertLegend } from "@/lib/alertlegend";
import { APP_WINDOWS, openedAt, openedInApp } from "@/test/fakealert";

afterEach(() => {
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

describe("the tip of the daemon's alert box", () => {
  it("names the window's chime where the box is the window's only alert (Linux and Windows)", () => {
    for (const agent of ["Windows, WebView2", "Linux, WebKitGTK"] as const) {
      openedInApp(APP_WINDOWS[agent]);
      expect(alertLegend.tip, agent).toEqual([t("settings.alerts.tip1_window")]);
    }
  });

  it("points to the window's own box on a Mac, and to the browser's in a browser", () => {
    openedInApp(APP_WINDOWS["macOS, WKWebView"]);
    expect(alertLegend.tip).toEqual([t("settings.alerts.tip1_app"), t("settings.alerts.tip2_app")]);
    vi.unstubAllGlobals();
    sessionStorage.clear();
    openedAt("192.168.1.20");
    expect(alertLegend.tip).toEqual([t("settings.alerts.tip1"), t("settings.alerts.tip2")]);
  });
});
