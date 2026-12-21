import { Download, Search } from "lucide-react"

import type { Section } from "@/components/nav"
import { Button } from "@/components/ui/button"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { Kbd } from "@/components/ui/kbd"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { useDeck } from "@/screens/deck-builder/deck-context"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"

/** Title, search and Import on the first row; one layer of rectangular view tabs on the second, when the page has
 *  tabs (My Decks has none: its decks have them once one is open). */
export function AppHeader({ section, tab, onTab }: { section: Section; tab: string; onTab: (tab: string) => void }) {
  // Import brings a list in as a new deck in My Decks (an audit starts from Audit a Deck in the sidebar).
  const { ask } = useDeck()
  return (
    <header className="sticky top-0 z-10 border-b bg-background">
      <div className="flex h-16 items-center gap-3 px-4 md:px-6">
        <SidebarTrigger size="icon" className="-ml-2 text-muted-foreground" />
        <h1 className="truncate text-lg font-semibold tracking-tight">{section.title}</h1>
        <div className="ml-auto flex items-center gap-2">
          <InputGroup className="hidden w-80 md:flex">
            <InputGroupAddon>
              <Search />
            </InputGroupAddon>
            <InputGroupInput placeholder="Search cards or decks..." aria-label="Search cards or decks" />
            <InputGroupAddon align="inline-end">
              <Kbd>⌘K</Kbd>
            </InputGroupAddon>
          </InputGroup>
          <Button variant="outline" onClick={() => ask("import")}>
            <Download />
            Import
          </Button>
        </div>
      </div>
      {section.tabs.length > 0 && (
        <Tabs value={tab} onValueChange={onTab} className="px-4 pb-2 md:px-6">
          <TabsList className="h-10 w-full justify-start gap-1 overflow-x-auto rounded-none bg-transparent p-0 group-data-horizontal/tabs:h-10">
            {section.tabs.map((tab) => (
              <TabsTrigger
                key={tab}
                value={tab}
                className="h-10 flex-none rounded-md border-transparent px-3.5 text-muted-foreground hover:bg-elevated/60 data-active:border-transparent data-active:bg-elevated data-active:text-foreground dark:data-active:border-transparent dark:data-active:bg-elevated"
              >
                {tab}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      )}
    </header>
  )
}
