/** The art alone, for a card picture: Scryfall's `art` WebP of the same printing and face, beside the `normal` JPEG
 *  (art/ for normal/, .webp for .jpg, the same ?version). It replaces the art_crop JPEG, which Scryfall stops serving
 *  after 2027-01-01. A picture coming through the app's cache (/img?u=) gets the art through it too. */
export function artImage(url: string): string {
  if (url.startsWith("/img?u=")) return `/img?u=${encodeURIComponent(artImage(decodeURIComponent(url.slice(7))))}`
  return url.replace("cards.scryfall.io/normal/", "cards.scryfall.io/art/").replace(/\.jpg(?=\?|$)/, ".webp")
}

/** Scryfall's rule for showing an art crop: the artist and the copyright beside it. */
export const artCredit = (artist?: string | null) => `${artist ? `Art by ${artist} · ` : ""}™ & © Wizards of the Coast`

/** Card art comes from Scryfall. A hosted preview can't load remote images, so a build made with
 *  VITE_LOCAL_CARD_IMAGES=1 reads copies from ./cards/ beside the page instead (docs/frontend/setup.md). */
export const cardImage = (url: string) =>
  // A live deck's art already comes through the app's own cache (/img).
  url.startsWith("/img") ? url : import.meta.env.VITE_LOCAL_CARD_IMAGES ? `./cards/${url.split("/").pop()?.slice(0, 4)}.jpg` : url
