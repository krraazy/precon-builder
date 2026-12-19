import { Search } from "lucide-react"
import { useEffect, useState } from "react"

import type { FoundCard } from "@/api/deck"
import { Button } from "@/components/ui/button"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import { cn } from "@/lib/utils"

import { manaText } from "./format"

/** Type a name, pick a card. Enter takes the highlighted one; the arrow keys move the highlight. */
export function CardSearch({
  find,
  onPick,
  placeholder,
  disabled,
  keepOpen,
  className,
}: {
  find: (q: string) => Promise<{ results: FoundCard[] }>
  onPick: (card: FoundCard) => void
  placeholder: string
  disabled?: boolean
  /** Keep the typed text after a pick, to add several cards in a row. */
  keepOpen?: boolean
  className?: string
}) {
  const [query, setQuery] = useState("")
  const [found, setFound] = useState<{ q: string; results: FoundCard[] }>({ q: "", results: [] })
  const [at, setAt] = useState(0)
  const [open, setOpen] = useState(false)
  const q = query.trim()

  useEffect(() => {
    if (q.length < 3) return
    let on = true
    const timer = window.setTimeout(() => {
      find(q)
        .then((got) => on && setFound({ q, results: got.results.slice(0, 8) }))
        .catch(() => on && setFound({ q, results: [] }))
    }, 150)
    return () => {
      on = false
      window.clearTimeout(timer)
    }
  }, [q, find])

  const results = q.length >= 3 && open ? found.results : []
  const nothing = open && q.length >= 3 && found.q === q && found.results.length === 0
  const pick = (card: FoundCard) => {
    onPick(card)
    if (!keepOpen) {
      setQuery("")
      setOpen(false)
    }
    setAt(0)
  }

  return (
    <div className={cn("relative", className)} onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}>
      <InputGroup>
        <InputGroupAddon>
          <Search />
        </InputGroupAddon>
        <InputGroupInput
          placeholder={placeholder}
          aria-label={placeholder}
          value={query}
          disabled={disabled}
          autoComplete="off"
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setQuery(e.target.value)
            setOpen(true)
            setAt(0)
          }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") setAt((n) => Math.min(n + 1, results.length - 1))
            else if (e.key === "ArrowUp") setAt((n) => Math.max(n - 1, 0))
            else if (e.key === "Escape") setOpen(false)
            else if (e.key === "Enter" && results[at]) pick(results[at])
            else return
            e.preventDefault()
          }}
        />
      </InputGroup>
      {(results.length > 0 || nothing) && (
        <ul className="absolute top-full right-0 left-0 z-30 mt-1 flex min-w-72 flex-col gap-1 rounded-md border bg-popover p-1">
          {nothing && <li className="px-3 py-2 text-sm text-muted-foreground">No card by that name.</li>}
          {results.map((card, i) => (
            <li key={card.name}>
              <Button
                type="button"
                variant="ghost"
                disabled={disabled}
                className={cn("w-full justify-between gap-3 font-normal", i === at && "bg-elevated")}
                onMouseEnter={() => setAt(i)}
                onClick={() => pick(card)}
              >
                <span className="min-w-0 text-left">
                  <span className="block truncate">{card.name}</span>
                </span>
                <span className="shrink-0 text-xs text-muted-foreground">
                  {card.type_line.split("—")[0].trim()} · {manaText(card.mana_cost) || "–"}
                </span>
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
