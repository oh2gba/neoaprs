// Saving a file the page made: the support file, the Packets list.
/**
 * Save a file the way a link would: an object URL, a click on a downloading link, the URL
 * revoked a moment later.
 */
export function saveFile(
  blob: Blob,
  filename: string,
  doc: Document = document,
  urls: Pick<typeof URL, "createObjectURL" | "revokeObjectURL"> = URL,
): void {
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
