// The Masterclass on the project's site, opened in the page's language.
import { MASTERCLASS_URL } from "@/lib/links";

/** The Masterclass in the language `lang` (a code of ui/src/i18n/locales.ts). */
export const masterclassUrl = (lang: string): string => `${MASTERCLASS_URL}?lang=${encodeURIComponent(lang)}`;

/** The Masterclass's PATH deck in the language `lang`. */
export const masterclassPathUrl = (lang: string): string => `${MASTERCLASS_URL}path/?lang=${encodeURIComponent(lang)}`;
