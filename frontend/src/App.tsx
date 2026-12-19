import { useEffect, useRef, useState } from "react"

import { AppHeader } from "@/components/app-header"
import { AppSidebar } from "@/components/app-sidebar"
import { SECTIONS } from "@/components/nav"
import { ThemeProvider } from "@/components/theme-provider"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { AuditProvider, useAudit } from "@/screens/audit/audit-context"
import { AuditDialog } from "@/screens/audit/audit-dialog"
import { AuditOverview } from "@/screens/audit/audit-overview"
import { DeckBuilder } from "@/screens/deck-builder/deck-builder"
import { DeckProvider, useDeck } from "@/screens/deck-builder/deck-context"
import { DecksDialog } from "@/screens/deck-builder/decks-dialog"
import { Playtest } from "@/screens/playtest/playtest"
import { PlaytestProvider } from "@/screens/playtest/playtest-context"

const firstTab = (id: string) => {
  const section = SECTIONS.find((s) => s.id === id) ?? SECTIONS[0]
  return section.start ?? section.tabs[0]
}

const fromHash = () => {
  const id = window.location.hash.slice(1)
  return SECTIONS.some((s) => s.id === id) ? id : "decks"
}

function Shell() {
  const { audit } = useAudit()
  const { deck } = useDeck()
  const [active, setActive] = useState(fromHash)
  const [tab, setTab] = useState(() => firstTab(fromHash()))
  // Where Close on the playtest table goes back to: the last section that was open before it.
  const before = useRef("decks")
  useEffect(() => {
    if (active !== "playtest") before.current = active
  }, [active])
  const section = SECTIONS.find((s) => s.id === active) ?? SECTIONS[0]
  // The header names the open deck or audit.
  const title = active === "audit" ? audit.deck : active === "decks" ? deck.name : section.title

  const open = (id: string) => {
    setActive(id)
    setTab(firstTab(id))
    window.location.hash = id
  }

  // A link such as #audit opens that section, and Back moves between sections.
  useEffect(() => {
    const onHash = () => {
      const id = fromHash()
      setActive(id)
      setTab(firstTab(id))
    }
    window.addEventListener("hashchange", onHash)
    return () => window.removeEventListener("hashchange", onHash)
  }, [])

  return (
    <SidebarProvider>
      <AppSidebar active={active} onSelect={open} />
      <SidebarInset>
        <AppHeader section={{ ...section, title }} tab={tab} onTab={setTab} />
        <main className="flex flex-1 p-4 md:p-6">
          {active === "decks" && tab === "Decklist" ? (
            <DeckBuilder />
          ) : active === "playtest" ? (
            // The table takes the whole window; Close goes back to where the player came from.
            <Playtest onClose={() => open(before.current)} />
          ) : active === "audit" && tab === "Overview" ? (
            <AuditOverview />
          ) : (
            // Screens arrive one at a time in Phase 3: everything else is still the empty frame.
            <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed text-sm text-muted-foreground">
              {section.label} · {tab}
            </div>
          )}
        </main>
      </SidebarInset>
      <AuditDialog />
      <DecksDialog />
    </SidebarProvider>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <TooltipProvider>
        <AuditProvider>
          <DeckProvider>
            <PlaytestProvider>
              <Shell />
            </PlaytestProvider>
          </DeckProvider>
        </AuditProvider>
      </TooltipProvider>
    </ThemeProvider>
  )
}
