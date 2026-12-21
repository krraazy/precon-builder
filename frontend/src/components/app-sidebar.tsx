import { CircleUser, Crosshair, Moon, Plus, Settings, Sun } from "lucide-react"

import { SECTIONS } from "@/components/nav"
import { useTheme } from "@/components/theme-provider"
import { Button } from "@/components/ui/button"
import { useAccount } from "@/screens/account/account-context"
import { useAudit } from "@/screens/audit/audit-context"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar"

export function AppSidebar({ active, onSelect }: { active: string; onSelect: (id: string) => void }) {
  const { theme, toggle } = useTheme()
  const { ask } = useAudit()
  const { me, show } = useAccount()
  const account = me?.account ? me.account.email : "Sign in"

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader className="gap-4 p-3 pt-4">
        <div className="flex h-10 items-center gap-3 px-1.5 group-data-[collapsible=icon]:px-1.5">
          <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-foreground text-background">
            <Crosshair className="size-4" />
          </span>
          <span className="truncate text-base font-semibold tracking-tight group-data-[collapsible=icon]:hidden">
            One Shot
          </span>
        </div>
        <Button className="w-full group-data-[collapsible=icon]:size-10 group-data-[collapsible=icon]:px-0" onClick={() => ask(true)}>
          <Plus />
          <span className="group-data-[collapsible=icon]:hidden">Audit a Deck</span>
        </Button>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup className="p-3">
          <SidebarGroupContent>
            <SidebarMenu className="gap-1">
              {SECTIONS.map((s) => (
                <SidebarMenuItem key={s.id}>
                  <SidebarMenuButton isActive={s.id === active} tooltip={s.label} onClick={() => onSelect(s.id)}>
                    <s.icon />
                    <span>{s.label}</span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="border-t p-3">
        <SidebarMenu className="gap-1">
          {/* Nobody needs an account; without the app (the hosted preview) there is nothing to sign in to. */}
          {me && (
            <SidebarMenuItem>
              <SidebarMenuButton tooltip={account} className="text-muted-foreground" onClick={() => show(true)}>
                <CircleUser />
                <span>{account}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          )}
          <SidebarMenuItem>
            <SidebarMenuButton tooltip="Settings" className="text-muted-foreground">
              <Settings />
              <span>Settings</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip={theme === "dark" ? "Light mode" : "Dark mode"}
              className="text-muted-foreground"
              onClick={toggle}
            >
              {theme === "dark" ? <Sun /> : <Moon />}
              <span>{theme === "dark" ? "Light mode" : "Dark mode"}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
