import { useEffect } from "react"

import { cardImage } from "@/lib/card-image"

import { useTable } from "./store"

const FLIGHT = 420
const STAGGER = 80
/** More cards than this in one draw arrive without a flight each. */
const MOST = 7

/** How far a hand card is turned, in radians, from its place in the fan. */
const rad = (el: HTMLElement) => (Number(el.closest<HTMLElement>("[data-angle]")?.dataset.angle ?? 0) * Math.PI) / 180

/** A drawn card's trip: it lifts off the library face down, turns face up on the way and lands on its place in the
 *  hand, where the cards have stepped apart for it (.hand-arriving in index.css hides the real card until then and
 *  glows it once). The copies that fly are drawn outside React, like the dragged card, and nothing is shown to a
 *  player who asked their system for less motion. */
export function DrawFlight() {
  const drew = useTable((t) => t.drew)
  useEffect(() => {
    if (!drew) return
    const done = window.setTimeout(() => useTable.getState().drew?.key === drew.key && useTable.setState({ drew: null }), FLIGHT + STAGGER * drew.ids.length + 1200)
    const from = document.querySelector<HTMLElement>("[data-drop=library]")?.getBoundingClientRect()
    if (!from || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return () => window.clearTimeout(done)
    const seat = useTable.getState().game.seats.find((s) => s.id === useTable.getState().game.viewing)
    const made: HTMLElement[] = []
    // Where each card will lie once the hand has made room: measured with the hand's own animation held still.
    const slots = [...document.querySelectorAll<HTMLElement>("[data-drop=hand] .hand-arriving")]
    for (const el of slots) el.style.animation = "none"
    const targets = drew.ids.slice(0, MOST).map((id) => {
      const el = document.querySelector<HTMLElement>(`[data-drop=hand] [data-card="${id}"]`)
      if (!el) return null
      // The card lies turned in the fan: its middle and its own width say where the copy lands, and how turned.
      const box = el.getBoundingClientRect()
      return { x: box.left + box.width / 2, y: box.top + box.height / 2, width: el.offsetWidth * (box.width / (el.offsetWidth * Math.abs(Math.cos(rad(el))) + el.offsetHeight * Math.abs(Math.sin(rad(el))))), angle: Number(el.closest<HTMLElement>("[data-angle]")?.dataset.angle ?? 0) }
    })
    for (const el of slots) el.style.animation = ""
    drew.ids.slice(0, MOST).forEach((id, i) => {
      const to = targets[i]
      const card = seat?.zones.hand.find((c) => c.id === id)
      if (!to || !card) return
      const fly = document.createElement("div")
      Object.assign(fly.style, { position: "fixed", left: `${from.left}px`, top: `${from.top}px`, width: `${from.width}px`, height: `${from.height}px`, zIndex: "60", pointerEvents: "none", transformOrigin: "50% 50%", perspective: "60rem" })
      const turn = document.createElement("div")
      Object.assign(turn.style, { position: "absolute", inset: "0", transformStyle: "preserve-3d" })
      const face = { position: "absolute", inset: "0", borderRadius: "0.5rem", overflow: "hidden", backfaceVisibility: "hidden", border: "1px solid var(--input)", background: "var(--card)" }
      const back = document.createElement("div")
      Object.assign(back.style, face, { transform: "rotateY(180deg)" })
      const front = document.createElement("div")
      Object.assign(front.style, face)
      if (card.image) {
        const img = document.createElement("img")
        img.src = cardImage(card.image)
        img.alt = ""
        Object.assign(img.style, { width: "100%", height: "100%", objectFit: "cover" })
        front.append(img)
      }
      turn.append(back, front)
      fly.append(turn)
      document.body.append(fly)
      made.push(fly)
      const scale = to.width / from.width
      const dx = to.x - (from.left + from.width / 2)
      const dy = to.y - (from.top + from.height / 2)
      const timing: KeyframeAnimationOptions = { duration: FLIGHT, delay: i * STAGGER, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)", fill: "both" }
      // Up off the pile first, then across and down onto its place in the fan.
      fly.animate(
        [
          { transform: "translate(0, 0) scale(1) rotate(0deg)" },
          { transform: `translate(${dx * 0.35}px, ${Math.min(0, dy * 0.35) - from.height * 0.18}px) scale(${1 + (scale - 1) * 0.35}) rotate(0deg)`, offset: 0.3 },
          { transform: `translate(${dx}px, ${dy}px) scale(${scale}) rotate(${to.angle}deg)` },
        ],
        timing,
      )
      turn.animate([{ transform: "rotateY(180deg)" }, { transform: "rotateY(0deg)" }], timing).finished.then(() => fly.remove(), () => fly.remove())
    })
    return () => {
      window.clearTimeout(done)
      for (const el of made) el.remove()
    }
  }, [drew])
  return null
}
