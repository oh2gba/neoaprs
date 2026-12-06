// The Android app's bridge, which only its WebView has (`window.NeoApp`): the page knows by it that
// it runs in the app.

export interface NeoAppBridge {
  /** The system's Save dialog for a file, its bytes in base64. */
  save(filename: string, mime: string, base64: string): void;
}

/** The bridge, when the page runs in the Android app. */
export function neoApp(): NeoAppBridge | undefined {
  const app = (globalThis as { NeoApp?: Partial<NeoAppBridge> }).NeoApp;
  return typeof app?.save === "function" ? (app as NeoAppBridge) : undefined;
}

/** Whether the page runs in the Android app. */
export const inAndroidApp = (): boolean => neoApp() !== undefined;
