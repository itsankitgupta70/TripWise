"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { LogOut, Menu, Plus, UserCheck, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { BrandLogo } from "@/components/layout/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { editorialEasing } from "@/constants/site";
import { useAuth } from "@/features/auth/auth-context";
import { cn } from "@/lib/utils";

const links = [
  { label: "Dashboard", href: "/dashboard" },
  { label: "Saved Trips", href: "/trips" },
  { label: "Settings", href: "/settings" },
  { label: "Public Home", href: "/" },
];

export function WorkspaceNavbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, isAuthenticated, isGuest, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const visibleLinks = links.filter(
    (item) => item.href !== "/settings" || (isAuthenticated && user?.role === "admin")
  );

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  return (
    <header className="sticky top-0 z-40 w-full border-b border-warm-gray-200 bg-ivory/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6 lg:px-12">
        <BrandLogo variant="B" />

        <nav aria-label="Workspace navigation" className="hidden items-center gap-7 md:flex">
          {visibleLinks.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-sm font-heading text-[14px] font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest",
                  active
                    ? "font-semibold text-forest"
                    : "text-warm-gray-700 hover:text-forest"
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          {isAuthenticated && user ? (
            <>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-forest-soft px-3 py-1 font-sans text-[12px] font-medium text-forest">
                <UserCheck className="h-3.5 w-3.5" />
                {user.email}
              </span>
              <Button size="sm" variant="ghost" onClick={() => void handleLogout()}>
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </Button>
            </>
          ) : isGuest ? (
            <>
              <Badge variant="terracotta">Guest Mode</Badge>
              <Button size="sm" variant="outline" asChild>
                <Link href="/register">Create Account</Link>
              </Button>
            </>
          ) : (
            <Button size="sm" variant="outline" asChild>
              <Link href="/login">Sign In</Link>
            </Button>
          )}
          <Button size="sm" asChild>
            <Link href="/trips/new">
              <Plus className="h-4 w-4" />
              New Trip
            </Link>
          </Button>
        </div>

        <Button
          variant="ghost"
          size="icon"
          aria-label={mobileOpen ? "Close menu" : "Open menu"}
          className="md:hidden"
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </Button>
      </div>

      <AnimatePresence>
        {mobileOpen ? (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.22, ease: editorialEasing }}
            className="overflow-hidden border-t border-warm-gray-200 bg-ivory-elevated md:hidden"
          >
            <div className="flex flex-col gap-1 px-6 py-4">
              {visibleLinks.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="min-h-11 rounded-lg px-3 py-2.5 font-heading text-[15px] font-medium text-charcoal hover:bg-ivory-muted"
                >
                  {item.label}
                </Link>
              ))}
              <Button asChild className="mt-2" onClick={() => setMobileOpen(false)}>
                <Link href="/trips/new">
                  <Plus className="h-4 w-4" />
                  New Trip
                </Link>
              </Button>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </header>
  );
}
