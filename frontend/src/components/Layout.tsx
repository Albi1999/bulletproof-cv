import clsx from "clsx";
import { Archive, BriefcaseBusiness, FileText, FolderOpen, LayoutTemplate, Settings2, UserRound, type LucideIcon } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { useI18n, type Key } from "../lib/i18n";

const NAV: { to: string; label: Key; icon: LucideIcon }[] = [
  { to: "/profile", label: "Profile", icon: UserRound },
  { to: "/context", label: "Documents", icon: FolderOpen },
  { to: "/facts", label: "Facts", icon: Archive },
  { to: "/bases", label: "Base CVs", icon: FileText },
  { to: "/applications", label: "Applications", icon: BriefcaseBusiness },
  { to: "/templates", label: "Templates", icon: LayoutTemplate },
  { to: "/settings", label: "Settings", icon: Settings2 },
];

export function Layout() {
  const { t } = useI18n();
  return (
    <div className="flex h-full max-md:flex-col">
      <aside className="flex shrink-0 flex-col border-line bg-card max-md:border-b md:w-56 md:border-r">
        <div className="flex items-center gap-2.5 px-5 py-4">
          <img src="/favicon.svg" alt="" className="size-7" />
          <span className="font-serif text-lg font-semibold">Bulletproof CV</span>
        </div>
        <nav aria-label={t("Main")} className="flex gap-1 px-3 max-md:overflow-x-auto max-md:pb-3 md:flex-col">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                clsx(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm whitespace-nowrap",
                  isActive ? "bg-paper font-medium text-accent" : "text-muted hover:text-ink",
                )
              }
            >
              <Icon className="size-4" aria-hidden />
              {t(label)}
            </NavLink>
          ))}
        </nav>
        <p className="mt-auto px-5 py-4 text-xs text-muted max-md:hidden">
          {t("Your files stay in your workspace. Only the text you send to a model leaves it.")}
        </p>
      </aside>
      <main className="flex min-h-0 min-w-0 flex-1 flex-col">
        <Outlet />
      </main>
    </div>
  );
}
