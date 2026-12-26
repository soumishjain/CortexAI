"use client";

export default function LoadingScreen() {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-background">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-neutral-600 border-t-white" />
    </div>
  );
}