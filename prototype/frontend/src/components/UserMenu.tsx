import { CircleUser, LogOut } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";

import type { SignInState } from "@/app/RequireAuth";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useCurrentUser, useSignOut } from "@/lib/auth";

/** Who is signed in, and sign-out (AS-1.5). */
export function UserMenu() {
  const { t } = useTranslation();
  const { user } = useCurrentUser();
  const signOut = useSignOut();
  const navigate = useNavigate();

  const leave = () =>
    signOut.mutate(undefined, {
      onSettled: () => void navigate("/login", { replace: true, state: { reason: "signed_out" } satisfies SignInState }),
    });

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={t("user.menu")}>
          <CircleUser aria-hidden="true" />
          <span className="hidden sm:inline" translate="no">{user.display_name}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel className="flex flex-col">
          <span translate="no">{user.display_name}</span>
          <span className="text-xs font-normal text-muted-foreground">{t(`auth.roles.${user.role}`)}</span>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={leave}>
          <LogOut aria-hidden="true" />
          {t("user.signOut")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
