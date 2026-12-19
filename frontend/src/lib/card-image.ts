/** Card art comes from Scryfall. A hosted preview can't load remote images, so a build made with
 *  VITE_LOCAL_CARD_IMAGES=1 reads copies from ./cards/ beside the page instead (docs/frontend/setup.md). */
export const cardImage = (url: string) =>
  // A live deck's art already comes through the app's own cache (/img).
  url.startsWith("/img") ? url : import.meta.env.VITE_LOCAL_CARD_IMAGES ? `./cards/${url.split("/").pop()?.slice(0, 4)}.jpg` : url
