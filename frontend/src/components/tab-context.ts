import { createContext, useContext } from "react"

/** Opens a view tab of the section on screen ("Curve", "Checks"...), for a link inside a screen. */
export const TabContext = createContext<(tab: string) => void>(() => {})
export const useGoTab = () => useContext(TabContext)
