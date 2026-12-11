import { isAuthenticated, isPasswordProtected } from "@/lib/auth";
import { DashboardClient } from "@/components/DashboardClient";

export const dynamic = "force-dynamic";

export default async function Page() {
  const [protectedMode, authenticated] = await Promise.all([
    Promise.resolve(isPasswordProtected()),
    isAuthenticated(),
  ]);

  return (
    <DashboardClient
      initialProtected={protectedMode}
      initialAuthenticated={authenticated}
    />
  );
}
