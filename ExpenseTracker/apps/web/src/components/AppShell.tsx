import Link from "next/link";
import { Camera, LayoutDashboard, ScanLine, Wallet } from "lucide-react";

const links = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/analyze", label: "Analyze", icon: ScanLine },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-full bg-[#070b14] text-slate-100">
      <div className="mx-auto flex min-h-full max-w-7xl">
        <aside className="hidden w-60 shrink-0 border-r border-slate-800 p-6 md:block">
          <div className="mb-8 flex items-center gap-2">
            <Wallet className="h-6 w-6 text-teal-400" />
            <div>
              <p className="font-semibold tracking-tight">Expense Tracker</p>
              <p className="text-xs text-slate-500">Receipt scanner</p>
            </div>
          </div>
          <nav className="space-y-1">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-300 transition hover:bg-slate-800 hover:text-white"
              >
                <link.icon className="h-4 w-4" />
                {link.label}
              </Link>
            ))}
          </nav>
          <p className="mt-10 text-xs leading-5 text-slate-500">
            Phone app stores expenses in SQLite. Sync them here when you are online.
          </p>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-slate-800 px-4 py-4 md:px-8">
            <div className="flex items-center gap-4 md:hidden">
              {links.map((link) => (
                <Link key={link.href} href={link.href} className="text-sm text-slate-300">
                  {link.label}
                </Link>
              ))}
            </div>
            <div className="ml-auto flex items-center gap-2 text-xs text-slate-500">
              <Camera className="h-4 w-4 text-teal-400" />
              FastAPI · SqueezeNet · RapidOCR
            </div>
          </header>
          <main className="flex-1 px-4 py-6 md:px-8">{children}</main>
        </div>
      </div>
    </div>
  );
}
