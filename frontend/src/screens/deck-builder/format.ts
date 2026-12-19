/** "{2}{U}{B}" -> "2UB". Mana symbols stay plain text: the app is monochrome. */
export const manaText = (cost: string) => cost.replace(/[{}]/g, "").replace(/\//g, "")

export const price = (usd: number | null) => (usd == null ? "–" : `$${usd.toFixed(2)}`)

export const range = (low: number, high: number) => (low === high ? `${low}` : `${low}–${high}`)
