// The page is shown once its own fonts (styles/fonts.css) are there, so no text is laid out in one font and
// then another. Fonts that have not come within the block period of `font-display: block` are never used
// by this page: `fonts-late` puts the system's stacks in their place, and the next start has them cached.

/** The block period CSS Fonts 4 recommends for `font-display: block`. */
export const FONT_WAIT_MS = 3000;

const FACES = ['14px "Atkinson Hyperlegible Next"', '14px "Atkinson Hyperlegible Mono"'];

export async function waitForFonts(
  fonts: FontFaceSet | undefined = document.fonts,
  root: HTMLElement = document.documentElement,
): Promise<void> {
  if (fonts === undefined) return;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const late = new Promise<boolean>((resolve) => {
    timer = setTimeout(() => resolve(false), FONT_WAIT_MS);
  });
  const loaded = Promise.all(FACES.map((face) => fonts.load(face))).then(
    (found) => found.every((faces) => faces.length > 0),
    () => false,
  );
  const there = await Promise.race([loaded, late]);
  clearTimeout(timer);
  if (!there) root.classList.add("fonts-late");
}
