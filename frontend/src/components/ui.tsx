import clsx from "clsx";
import type { ButtonHTMLAttributes, ReactNode } from "react";

import type { Issue } from "../lib/api";
import { useI18n } from "../lib/i18n";

export function Button({
  variant = "primary",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost" }) {
  return (
    <button
      type="button"
      className={clsx(
        "inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition",
        "disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-accent",
        variant === "primary" && "bg-accent text-on-accent hover:opacity-90",
        variant === "ghost" && "border border-line bg-card hover:bg-paper",
        className,
      )}
      {...props}
    />
  );
}

const TONES = {
  green: "bg-ok-soft text-ok ring-ok/30",
  amber: "bg-warn-soft text-warn ring-warn/30",
  red: "bg-bad-soft text-bad ring-bad/30",
  slate: "bg-paper text-muted ring-line",
};

export function Badge({ tone = "slate", children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return (
    <span className={clsx("inline-flex self-start rounded-full px-2 py-0.5 text-xs ring-1", TONES[tone])}>
      {children}
    </span>
  );
}

export function Page({
  title,
  subtitle,
  actions,
  error,
  children,
}: {
  title: string;
  subtitle: string;
  actions?: ReactNode;
  error?: string;
  children: ReactNode;
}) {
  const { server } = useI18n();
  return (
    <>
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-line px-8 py-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold">{title}</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">{subtitle}</p>
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </header>
      <div className="flex-1 space-y-6 overflow-y-auto px-8 py-6">
        {error && (
          <p role="alert" className="rounded-md border border-bad/30 bg-bad-soft px-4 py-3 text-sm text-bad">
            {server(error)}
          </p>
        )}
        {children}
      </div>
    </>
  );
}

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-card p-5">
      {title && <h2 className="mb-3 font-serif text-lg font-semibold">{title}</h2>}
      {children}
    </section>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="text-muted">{label}</span>
      {children}
    </label>
  );
}

export function Issues({ issues }: { issues: Issue[] }) {
  const { t, server } = useI18n();
  if (!issues.length) return <p className="text-sm text-ok">{t("Every check passed.")}</p>;
  return (
    <ul aria-label={t("Checks")} className="space-y-2 text-sm">
      {issues.map((issue) => (
        <li key={issue.code + issue.message} className="flex gap-2">
          <Badge tone={issue.level === "error" ? "red" : "amber"}>{t(issue.level)}</Badge>
          <span>{server(issue.message)}</span>
        </li>
      ))}
    </ul>
  );
}
