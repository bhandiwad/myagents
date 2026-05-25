import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Sify Agentic Blueprint — KYC Analyst Console",
  description:
    "Regulated-sector agentic AI platform. KYC vertical: 17-checkpoint onboarding with HITL.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-full antialiased font-sans">
        <div className="flex min-h-screen">
          <aside className="w-64 bg-sify-ink text-white px-5 py-6 flex flex-col">
            <div>
              <div className="text-xs uppercase tracking-widest text-white/60">
                Sify Agentic Blueprint
              </div>
              <div className="text-lg font-semibold mt-1">KYC Analyst</div>
            </div>
            <nav className="mt-8 flex flex-col gap-1 text-sm">
              <NavItem href="/" label="Dashboard" />
              <NavItem href="/cases" label="Cases" />
              <NavItem href="/cases/new" label="New onboarding" />
              <NavItem href="/queue" label="My checkpoint queue" />
              <NavItem href="/blueprint" label="Platform" />
            </nav>
            <div className="mt-auto text-xs text-white/40">
              v0.1.0 · demo build
            </div>
          </aside>
          <main className="flex-1 px-10 py-8 overflow-x-hidden">{children}</main>
        </div>
      </body>
    </html>
  );
}

function NavItem({ href, label }: { href: string; label: string }) {
  return (
    <Link
      href={href}
      className="rounded px-3 py-2 hover:bg-white/10 transition-colors"
    >
      {label}
    </Link>
  );
}
