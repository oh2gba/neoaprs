// Saving a file the page made: the support file, the Packets list.
import { neoApp, type NeoAppBridge } from "@/lib/neoapp";

/** The blob's bytes in base64. */
function base64Of(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const url = typeof reader.result === "string" ? reader.result : "";
      resolve(url.slice(url.indexOf(",") + 1));
    };
    reader.onerror = () => reject(reader.error ?? new Error("unreadable"));
    reader.readAsDataURL(blob);
  });
}

/**
 * Save a file the way a link would: an object URL, a click on a downloading link, the URL
 * revoked a moment later. In the Android app, which takes no download, its bridge saves it.
 */
export function saveFile(
  blob: Blob,
  filename: string,
  doc: Document = document,
  urls: Pick<typeof URL, "createObjectURL" | "revokeObjectURL"> = URL,
  app: NeoAppBridge | undefined = neoApp(),
): void {
  if (app !== undefined) {
    void base64Of(blob).then((base64) => app.save(filename, blob.type, base64));
    return;
  }
  const url = urls.createObjectURL(blob);
  const link = doc.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  link.hidden = true;
  doc.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => urls.revokeObjectURL(url), 1000);
}
