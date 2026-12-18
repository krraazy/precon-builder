/** The Python app serves /api (python3 app.py on port 8000; Vite proxies it in development). */
export class ApiError extends Error {}

/** GET without a body, POST with one. The app answers every failure with `{ error }` in plain words. */
export async function api<T>(path: string, body?: unknown): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, body === undefined ? undefined : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
  } catch {
    throw new ApiError("Can't reach the One Shot app. Start it with python3 app.py and try again.")
  }
  let data: unknown = null
  try {
    data = await res.json()
  } catch {
    // Not JSON: the proxy answered for an app that isn't running.
  }
  if (!res.ok || data === null) {
    const said = (data as { error?: string } | null)?.error
    throw new ApiError(said || (res.status >= 500 || data === null ? "Can't reach the One Shot app. Start it with python3 app.py and try again." : `The app said no (${res.status}).`))
  }
  return data as T
}

/** Card art through the app's own cache (/img), which is faster than Scryfall cold. */
export const proxied = (url: string) => (url ? `/img?u=${encodeURIComponent(url)}` : "")
