import { useEffect, useState } from "react"

import { AppHeader } from "@/components/app-header"
import { AppSidebar } from "@/components/app-sidebar"
import { SECTIONS } from "@/components/nav"
import { ThemeProvider } from "@/components/theme-provider"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { AuditProvider, useAudit } from "@/screens/audit/audit-context"
import { AuditDialog } from "@/screens/audit/audit-dialog"
import { AuditOverview } from "@/screens/audit/audit-overview"
import { BuildDialog } from "@/screens/deck-builder/build-dialog"
import { DeckBuilder } from "@/screens/deck-builder/deck-builder"
import { DeckProvider, useDeck } from "@/screens/deck-builder/deck-context"
import { Playtest } from "@/screens/playtest/playtest"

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
  const section = SECTIONS.find((s) => s.id === active) ?? SECTIONS[0]
  // The header names the open deck or audit.
  const title = active === "audit" ? audit.deck : active === "decks" ? deck.name : section.title

  const table = active === "decks" && tab === "Playtest"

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
      {/* The playtest table fills the window and scrolls inside its own panels, never as a page. */}
      <SidebarInset className={table ? "h-svh min-w-0 overflow-hidden" : undefined}>
        <AppHeader section={{ ...section, title }} tab={tab} onTab={setTab} />
        <main className={table ? "flex min-h-0 min-w-0 flex-1 p-4 md:p-6" : "flex flex-1 p-4 md:p-6"}>
          {active === "decks" && tab === "Decklist" ? (
            <DeckBuilder />
          ) : active === "decks" && tab === "Playtest" ? (
            <Playtest />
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
      <BuildDialog />
    </SidebarProvider>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <TooltipProvider>
        <AuditProvider>
          <DeckProvider>
            <Shell />
          </DeckProvider>
        </AuditProvider>
      </TooltipProvider>
    </ThemeProvider>
  )
}
