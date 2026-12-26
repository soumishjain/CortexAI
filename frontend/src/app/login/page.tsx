"use client";

import { useAuth } from "@/context/AuthContext";
import LoadingScreen from "@/components/ui/LoadingScreen";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { BrainCircuit, ArrowRight } from "lucide-react";

export default function LoginPage() {
  const { user, loading, login, error } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.replace("/chat");
    }
  }, [user, loading, router]);

  if (loading || user) {
    return <LoadingScreen />;
  }

  return (
    <main className="flex min-h-dvh items-center justify-center bg-sidebar px-6">
      <div className="w-full max-w-sm text-center">
        <div className="mx-auto mb-8 flex h-20 w-20 items-center justify-center rounded-3xl border border-border bg-surface">
          <BrainCircuit size={40} />
        </div>

        <h1 className="text-4xl font-semibold tracking-tight">
          CortexAI
        </h1>

        <p className="mt-3 text-sm text-muted">
          Your intelligent AI workspace.
        </p>

        <button
          onClick={login}
          className="mt-10 flex w-full items-center justify-between rounded-xl bg-white px-5 py-4 font-medium text-black transition hover:bg-neutral-200"
        >
          <span>Continue with Google</span>
          <ArrowRight size={18} />
        </button>

        {error && (
          <p className="mt-4 text-sm text-red-400">
            {error}
          </p>
        )}

        <p className="mt-8 text-xs text-muted">
          Think. Research. Create.
        </p>
      </div>
    </main>
  );
}