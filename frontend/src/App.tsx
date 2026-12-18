import { useState } from "react"

import { AppHeader } from "@/components/app-header"
import { AppSidebar } from "@/components/app-sidebar"
import { SECTIONS } from "@/components/nav"
import { ThemeProvider } from "@/components/theme-provider"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { AuditOverview } from "@/screens/audit/audit-overview"
import { DeckBuilder } from "@/screens/deck-builder/deck-builder"

const firstTab = (id: string) => {
  const section = SECTIONS.find((s) => s.id === id) ?? SECTIONS[0]
  return section.start ?? section.tabs[0]
}

export default function App() {
  const [active, setActive] = useState("decks")
  const [tab, setTab] = useState(firstTab("decks"))
  const section = SECTIONS.find((s) => s.id === active) ?? SECTIONS[0]

  const open = (id: string) => {
    setActive(id)
    setTab(firstTab(id))
  }

  return (
    <ThemeProvider>
      <TooltipProvider>
        <SidebarProvider>
          <AppSidebar active={active} onSelect={open} />
          <SidebarInset>
            <AppHeader section={section} tab={tab} onTab={setTab} />
            <main className="flex flex-1 p-4 md:p-6">
              {active === "decks" && tab === "Decklist" ? (
                <DeckBuilder />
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
        </SidebarProvider>
      </TooltipProvider>
    </ThemeProvider>
  )
}
