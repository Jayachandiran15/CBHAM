"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  Database,
  FileText,
  FlaskConical,
  GitFork,
  Layers,
  LogOut,
  Menu,
  Scale,
  Settings,
  User,
  X,
} from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: Activity },
  { href: "/experiments", label: "Experiment Lab", icon: FlaskConical },
  { href: "/compare", label: "Model Compare", icon: Layers },
  { href: "/hallucinations", label: "Hallucinations", icon: AlertTriangle },
  { href: "/bias", label: "Cognitive Bias", icon: Scale },
  { href: "/graph", label: "Knowledge Graph", icon: GitFork },
  { href: "/evidence", label: "Evidence Explorer", icon: Database },
  { href: "/reports", label: "Research Reports", icon: FileText },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/profile", label: "Profile", icon: User },
];

export function BrandMark() {
  return (
    <Link href="/" className="flex items-center gap-3 group">
      <svg
        width="26"
        height="26"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="text-white transition-transform duration-300 group-hover:scale-105"
      >
        <rect x="1" y="1" width="26" height="26" stroke="#292929" strokeWidth="1.5" />
        <path d="M7 20L14 7L21 20" stroke="white" strokeWidth="1.5" />
        <circle cx="14" cy="16" r="2.2" fill="#3B82F6" />
      </svg>
      <div>
        <span className="block font-mono text-xs font-semibold tracking-[0.26em] text-white">
          CBHAM
        </span>
        <span className="block font-mono text-[9px] tracking-[0.18em] text-neutral-500">
          RELIABILITY AUDIT
        </span>
      </div>
    </Link>
  );
}

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    router.push("/auth/login");
  };

  return (
    <div className="min-h-screen bg-obsidian text-white">
      {/* Desktop Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-hairline bg-carbon lg:flex">
        <div className="flex h-16 items-center border-b border-hairline px-5">
          <BrandMark />
        </div>
        <nav className="flex-1 overflow-y-auto px-3 py-5">
          <p className="cbham-label px-3 pb-3">Modules</p>
          <ul className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active =
                pathname === item.href ||
                (item.href !== "/dashboard" && pathname.startsWith(`${item.href}/`));
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={`flex items-center gap-3 border px-3 py-2.5 text-xs font-medium uppercase tracking-[0.12em] transition-colors ${
                      active
                        ? "border-signal-blue/60 bg-surface text-white"
                        : "border-transparent text-neutral-400 hover:border-hairline hover:bg-surface/60 hover:text-white"
                    }`}
                  >
                    <Icon
                      className={`h-4 w-4 ${
                        active ? "text-signal-blue" : "text-neutral-500"
                      }`}
                    />
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        <div className="border-t border-hairline p-4">
          {loading ? (
            <p className="font-mono text-[11px] text-neutral-500">SESSION CHECK...</p>
          ) : user ? (
            <div className="space-y-3">
              <div>
                <p className="truncate text-xs font-medium text-white">
                  {user.full_name}
                </p>
                <p className="truncate font-mono text-[10px] text-neutral-500">
                  {user.role.toUpperCase()} // {user.email}
                </p>
              </div>
              <button
                onClick={handleLogout}
                className="flex w-full items-center justify-center gap-2 border border-hairline bg-surface px-3 py-2 font-mono text-[11px] uppercase tracking-[0.14em] text-neutral-300 transition-colors hover:border-neutral-500 hover:text-white"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out
              </button>
            </div>
          ) : (
            <Link
              href="/auth/login"
              className="flex w-full items-center justify-center border border-white bg-white px-3 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-black transition-colors hover:bg-neutral-200"
            >
              Sign In
            </Link>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-black/80"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="fixed inset-y-0 left-0 flex w-72 flex-col border-r border-hairline bg-carbon">
            <div className="flex h-16 items-center justify-between border-b border-hairline px-5">
              <BrandMark />
              <button
                onClick={() => setMobileOpen(false)}
                className="border border-hairline p-1.5 text-neutral-400 hover:text-white"
                aria-label="Close navigation"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <nav className="flex-1 overflow-y-auto px-3 py-4">
              <ul className="space-y-1">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href;
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        className={`flex items-center gap-3 border px-3 py-2.5 text-xs uppercase tracking-[0.12em] ${
                          active
                            ? "border-signal-blue/60 bg-surface text-white"
                            : "border-transparent text-neutral-400 hover:text-white"
                        }`}
                      >
                        <Icon className="h-4 w-4" />
                        {item.label}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </nav>
          </aside>
        </div>
      ) : null}

      {/* Main Content */}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-hairline bg-obsidian/90 px-4 backdrop-blur sm:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="border border-hairline p-2 text-neutral-300 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <h1 className="text-sm font-semibold uppercase tracking-[0.14em] text-white sm:text-base">
                {title}
              </h1>
              {subtitle ? (
                <p className="hidden font-mono text-[10px] uppercase tracking-[0.16em] text-neutral-500 sm:block">
                  {subtitle}
                </p>
              ) : null}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/experiments"
              className="border border-white bg-white px-3.5 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-black transition-colors hover:bg-neutral-200"
            >
              New Audit
            </Link>
          </div>
        </header>

        <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-8 sm:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
