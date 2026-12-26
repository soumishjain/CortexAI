"use client";

import { useAuth } from "@/context/AuthContext";
import LoadingScreen from "@/components/ui/LoadingScreen";
import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

export default function ChatLayout({
  children,
}: {
  children: ReactNode;
}) {
  const { user, loading, error, fetchUser } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user && !error) {
      router.replace("/login");
    }
  }, [user, loading, error, router]);

  if (error) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center gap-4">
        <p className="text-red-400">{error}</p>

        <button
          onClick={fetchUser}
          className="rounded-lg bg-surface px-5 py-2"
        >
          Retry
        </button>
      </div>
    );
  }

  if (loading || !user) {
    return <LoadingScreen />;
  }

  return <>{children}</>;
}