import { useState } from "react"

import { AppHeader } from "@/components/app-header"
import { AppSidebar } from "@/components/app-sidebar"
import { SECTIONS } from "@/components/nav"
import { ThemeProvider } from "@/components/theme-provider"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"

export default function App() {
  const [active, setActive] = useState("audit")
  const section = SECTIONS.find((s) => s.id === active) ?? SECTIONS[0]

  return (
    <ThemeProvider>
      <TooltipProvider>
        <SidebarProvider>
          <AppSidebar active={active} onSelect={setActive} />
          <SidebarInset>
            <AppHeader section={section} />
            <main className="flex flex-1 p-4 md:p-6">
              {/* Phase 2: the shell only. Screens arrive one at a time in Phase 3. */}
              <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed text-sm text-muted-foreground">
                Main content area
              </div>
            </main>
          </SidebarInset>
        </SidebarProvider>
      </TooltipProvider>
    </ThemeProvider>
  )
}
