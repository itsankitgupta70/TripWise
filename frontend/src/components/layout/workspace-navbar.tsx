"use client";

import { useState } from "react";
import Link from "next/link";
import { Menu, Plus, Settings, User, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { toast } from "sonner";
import { BrandLogo } from "@/components/layout/logo";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { appConfig, editorialEasing } from "@/constants/site";

/**
 * Authenticated workspace navigation shell.
 * Feature routes (/dashboard, /trips, /trips/new, /settings) arrive in subsequent phases.
 */
export function WorkspaceNavbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  const notifyPending = (label: string) => {
    toast.message(`${label} is scheduled for a future phase`, {
      description: "Phase 03 delivers the verified structural shell only.",
    });
    setMobileOpen(false);
  };

  return (
    <header className="sticky top-0 z-40 w-full border-b border-warm-gray-200 bg-ivory/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-12">
        <BrandLogo />

        <nav
          aria-label="Workspace navigation"
          className="hidden items-center gap-7 md:flex"
        >
          {appConfig.workspaceNav.map((item) => (
            <button
              key={item.href}
              type="button"
              onClick={() => notifyPending(item.label)}
              className="font-heading text-[14px] font-medium text-warm-gray-700 transition-colors hover:text-forest focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest rounded-sm cursor-pointer"
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          <Button size="sm" onClick={() => notifyPending("New Trip Wizard")}>
            <Plus className="h-4 w-4" />
            New Trip
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="icon" aria-label="Account menu">
                <User className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>Workspace Shell</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => notifyPending("Profile & Settings")}>
                <Settings className="h-4 w-4 text-warm-gray-700" />
                Settings
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href="/">Back to Public Shell</Link>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        <Button
          variant="ghost"
          size="icon"
          aria-label={mobileOpen ? "Close workspace menu" : "Open workspace menu"}
          aria-expanded={mobileOpen}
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
            transition={{ duration: 0.24, ease: editorialEasing }}
            className="overflow-hidden border-t border-warm-gray-200 bg-ivory-elevated md:hidden"
          >
            <div className="flex flex-col gap-1 px-4 py-4">
              {appConfig.workspaceNav.map((item) => (
                <button
                  key={item.href}
                  type="button"
                  onClick={() => notifyPending(item.label)}
                  className="min-h-11 rounded-lg px-3 py-2 text-left font-heading text-[15px] font-medium text-charcoal transition-colors hover:bg-ivory-muted cursor-pointer"
                >
                  {item.label}
                </button>
              ))}
              <div className="mt-2 border-t border-warm-gray-200 pt-3">
                <Button
                  className="w-full"
                  onClick={() => notifyPending("New Trip Wizard")}
                >
                  <Plus className="h-4 w-4" />
                  New Trip
                </Button>
              </div>
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </header>
  );
}
