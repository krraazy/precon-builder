import { useCallback, useEffect, useRef, useState } from "react"

import { AppHeader } from "@/components/app-header"
import { AppSidebar } from "@/components/app-sidebar"
import { Notices } from "@/components/notices"
import { TabContext } from "@/components/tab-context"
import { DECK_TABS, SECTIONS } from "@/components/nav"
import { ThemeProvider } from "@/components/theme-provider"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { AccountProvider } from "@/screens/account/account-context"
import { AccountDialog } from "@/screens/account/account-dialog"
import { AuditProvider, useAudit } from "@/screens/audit/audit-context"
import { AuditDialog } from "@/screens/audit/audit-dialog"
import { AuditScreen } from "@/screens/audit/audit-overview"
import { DeckBuilder } from "@/screens/deck-builder/deck-builder"
import { DeckStats } from "@/screens/deck-builder/deck-stats"
import { DeckProvider, useDeck } from "@/screens/deck-builder/deck-context"
import { DecksDialog } from "@/screens/deck-builder/decks-dialog"
import { ByDeck } from "@/screens/game-logs/by-deck"
import { GameLogs } from "@/screens/game-logs/game-logs"
import { startLogSync } from "@/screens/game-logs/sync"
import { MyDecks } from "@/screens/my-decks/my-decks"
import { Playtest } from "@/screens/playtest/playtest"

/** The open deck lives at #deck, inside My Decks: it has the deck tabs, My Decks itself has none. */
const DECK = "deck"

const firstTab = (place: string) => {
  if (place === DECK) return "Decklist"
  const section = SECTIONS.find((s) => s.id === place) ?? SECTIONS[0]
  return section.start ?? section.tabs[0] ?? ""
}

/** A section's id, or "deck" for the open deck. Anything else is My Decks. */
const fromHash = () => {
  const id = window.location.hash.slice(1)
  return id === DECK || SECTIONS.some((s) => s.id === id) ? id : "decks"
}

function Shell() {
  const { audit } = useAudit()
  const { deck } = useDeck()
  const [place, setPlace] = useState(fromHash)
  const [tab, setTab] = useState(() => firstTab(fromHash()))
  // Where Close on the playtest table goes back to: the last place that was open before it.
  const before = useRef("decks")
  useEffect(() => {
    if (place !== "playtest") before.current = place
  }, [place])
  const active = place === DECK ? "decks" : place
  const section = SECTIONS.find((s) => s.id === active) ?? SECTIONS[0]
  // The header names the open deck or audit.
  const title = place === DECK ? deck.name : active === "audit" ? audit.deck : section.title
  const tabs = place === DECK ? DECK_TABS : section.tabs

  const open = (id: string) => {
    setPlace(id)
    setTab(firstTab(id))
    window.location.hash = id
  }

  // A link inside a screen opens another tab of it, from the top.
  const goTab = useCallback((next: string) => {
    setTab(next)
    window.scrollTo({ top: 0 })
  }, [])

  // The playtest table's game logs are saved by themselves, whatever screen is open.
  useEffect(() => startLogSync(), [])

  // A link such as #audit opens that section, and Back moves between sections.
  useEffect(() => {
    const onHash = () => {
      const id = fromHash()
      setPlace(id)
      setTab(firstTab(id))
    }
    window.addEventListener("hashchange", onHash)
    return () => window.removeEventListener("hashchange", onHash)
  }, [])

  return (
    <SidebarProvider>
      <AppSidebar active={active} onSelect={open} />
      <SidebarInset>
        <AppHeader section={{ ...section, title, tabs }} tab={tab} onTab={setTab} />
        <TabContext.Provider value={goTab}>
        <div className="flex flex-1 p-4 md:p-6">
          {place === "decks" ? (
            <MyDecks />
          ) : place === DECK && tab === "Decklist" ? (
            <DeckBuilder />
          ) : active === "playtest" ? (
            // The table takes the whole window; Close goes back to where the player came from.
            <Playtest onClose={() => open(before.current)} />
          ) : place === DECK && tab === "Curve & Stats" ? (
            <DeckStats />
          ) : active === "audit" ? (
            <AuditScreen tab={tab} />
          ) : active === "games" && tab === "All games" ? (
            <GameLogs />
          ) : active === "games" && tab === "By deck" ? (
            <ByDeck />
          ) : (
            // Screens arrive one at a time in Phase 3: everything else is still the empty frame.
            <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed text-sm text-muted-foreground">
              {place === DECK ? deck.name : section.label} · {tab}
            </div>
          )}
        </div>
        </TabContext.Provider>
        <Notices />
      </SidebarInset>
      <AccountDialog />
      <AuditDialog />
      <DecksDialog />
    </SidebarProvider>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <TooltipProvider>
        <AccountProvider>
          <AuditProvider>
            <DeckProvider>
              <Shell />
            </DeckProvider>
          </AuditProvider>
        </AccountProvider>
      </TooltipProvider>
    </ThemeProvider>
  )
}
