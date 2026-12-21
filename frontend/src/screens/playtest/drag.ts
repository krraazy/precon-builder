import { useCallback, useRef, useState, type PointerEvent as ReactPointerEvent, type RefObject } from "react"

import type { TableCard, ZoneName } from "./types"

export type Drag = { card: TableCard; from: ZoneName }
export type Drop = { zone: ZoneName; x?: number; y?: number }

/** Dragging a card with the pointer. The card's copy follows the pointer without redrawing the table (its place is
 *  written straight to the element), and on release the pile under the pointer takes it. Anywhere else is the
 *  battlefield, at the spot where it was let go, counted in card widths. */
export function useDrag({ field, probe, snap, onDrop }: { /** The battlefield's own sheet: places on it are measured from its corner. */ field: RefObject<HTMLDivElement | null>; /** An element one card wide. */ probe: RefObject<HTMLDivElement | null>; snap: boolean; onDrop: (drag: Drag, drop: Drop) => void }) {
  const [drag, setDrag] = useState<Drag | null>(null)
  const ghost = useRef<HTMLDivElement | null>(null)
  const at = useRef({ x: 0, y: 0 })
  /** True for a moment after a drag, so the click that ends it does nothing. */
  const just = useRef(false)

  const put = () => {
    if (ghost.current) ghost.current.style.translate = `${at.current.x}px ${at.current.y}px`
  }
  const setGhost = useCallback((el: HTMLDivElement | null) => {
    ghost.current = el
    if (el) el.style.translate = `${at.current.x}px ${at.current.y}px`
  }, [])

  const start = (e: ReactPointerEvent<HTMLElement>, card: TableCard, from: ZoneName) => {
    if (e.button !== 0) return
    const box = e.currentTarget.getBoundingClientRect()
    const cw = probe.current?.offsetWidth || 96
    // The copy is one battlefield card wide, whatever the size of the card it was picked up from.
    const k = cw / box.width
    const off = { x: (e.clientX - box.left) * k, y: (e.clientY - box.top) * k }
    const from0 = { x: e.clientX, y: e.clientY }
    let live = false
    const move = (ev: PointerEvent) => {
      if (!live) {
        if (Math.hypot(ev.clientX - from0.x, ev.clientY - from0.y) < 5) return
        live = true
        just.current = true
        setDrag({ card, from })
      }
      at.current = { x: ev.clientX - off.x, y: ev.clientY - off.y }
      put()
    }
    const up = (ev: PointerEvent) => {
      window.removeEventListener("pointermove", move)
      window.removeEventListener("pointerup", up)
      window.removeEventListener("pointercancel", up)
      if (!live) return
      setDrag(null)
      window.setTimeout(() => (just.current = false))
      if (ev.type === "pointercancel") return
      const hit = document
        .elementsFromPoint(ev.clientX, ev.clientY)
        .map((el) => el.closest<HTMLElement>("[data-drop]"))
        .find(Boolean)
      const zone = hit?.dataset.drop
      if (zone === "none") return
      if (zone) return onDrop({ card, from }, { zone: zone as ZoneName })
      const sheet = field.current?.getBoundingClientRect()
      if (!sheet) return
      const bar = 3.5 * parseFloat(getComputedStyle(document.documentElement).fontSize)
      const grid = (n: number) => Math.max(0, snap ? Math.round(n * 4) / 4 : Math.round(n * 100) / 100)
      onDrop({ card, from }, { zone: "battlefield", x: grid((ev.clientX - off.x - sheet.left) / cw), y: grid((ev.clientY - off.y - sheet.top - bar) / cw) })
    }
    window.addEventListener("pointermove", move)
    window.addEventListener("pointerup", up)
    window.addEventListener("pointercancel", up)
  }

  return { drag, start, setGhost, just, ghost }
}
