import { WorkspaceNavbar } from "@/components/layout/workspace-navbar";

export default function WorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-ivory">
      <WorkspaceNavbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-12">
        {children}
      </main>
    </div>
  );
}
