import { useSyncExternalStore } from "react"

/** The widths where the top bar puts buttons away, the same as Tailwind's `max-sm`, `max-bar` and `max-xl`. In rem,
 *  so the browser's zoom moves them the way it moves the CSS. */
export const PHONE = "(width < 40rem)"
export const TIGHT = "(width < 51rem)"
export const NARROW = "(width < 80rem)"

/** True while the window matches a media query: what the top bar puts away is then offered in the Actions menu. */
export function useMedia(query: string) {
  return useSyncExternalStore(
    (changed) => {
      const list = window.matchMedia(query)
      list.addEventListener("change", changed)
      return () => list.removeEventListener("change", changed)
    },
    () => window.matchMedia(query).matches,
    () => false,
  )
}
