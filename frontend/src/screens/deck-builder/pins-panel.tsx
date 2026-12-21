import { X } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

/** Notes the player pinned from Game Logs > By deck: what their games showed, to act on by hand. The builder never
 *  adds one by itself, a note changes no card, and the player takes it off when it's done. Nothing shows without one. */
export function PinsPanel({ pins, disabled, onRemove }: { pins: { id: string; text: string; source: string }[]; disabled: boolean; onRemove: (id: string) => void }) {
  if (!pins.length) return null
  return (
    <Card className="mb-4 gap-0 py-0">
      <CardHeader className="px-4 pt-4 pb-2">
        <CardTitle className="text-sm font-medium">Pinned from your games</CardTitle>
        <CardDescription>Notes you sent here from Game Logs. What to change is your call.</CardDescription>
      </CardHeader>
      <CardContent className="px-4 pb-3">
        <ul className="divide-y">
          {pins.map((pin) => (
            <li key={pin.id} className="flex items-start gap-1 py-2">
              <p className="min-w-0 flex-1 pt-2.5 text-sm">{pin.text}</p>
              <Button variant="ghost" size="icon" className="size-10 shrink-0" aria-label="Take this note off" disabled={disabled} onClick={() => onRemove(pin.id)}>
                <X />
              </Button>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
