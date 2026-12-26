"use client";

import {
  Check,
  X,
  ListChecks,
  Loader2,
} from "lucide-react";

import type { ChatResponse } from "@/types/chat";

interface Props {
  workflow: ChatResponse;
  loading: boolean;
  onDecision: (approved?: boolean) => Promise<void>;
}

export default function WorkflowApproval({
  workflow,
  loading,
  onDecision,
}: Props) {
  const awaitingApproval =
    workflow.status === "awaiting_approval";

  return (
    <div className="rounded-2xl border border-border bg-surface p-5">

      <div className="mb-4 flex items-center gap-3">
        <ListChecks
          size={22}
          className="text-accent"
        />

        <div>
          <h3 className="font-semibold">
            Execution Plan
          </h3>

          <p className="text-xs text-muted">
            {awaitingApproval
              ? "Waiting for your approval"
              : "Workflow interrupted"}
          </p>
        </div>
      </div>

      <div className="space-y-3">
        {workflow.plan?.steps.map((step, index) => (
          <div
            key={index}
            className="flex gap-3 rounded-xl border border-border p-3"
          >
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-background text-xs">
              {index + 1}
            </div>

            <div>
              <p className="text-sm font-medium">
                {step.title}
              </p>

              <p className="mt-1 text-xs leading-5 text-muted">
                {step.instruction}
              </p>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-5 flex gap-3">

        <button
          disabled={loading}
          onClick={() =>
            onDecision(
              awaitingApproval ? true : undefined
            )
          }
          className="flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm text-white disabled:opacity-50"
        >
          {loading ? (
            <Loader2
              size={16}
              className="animate-spin"
            />
          ) : (
            <Check size={16} />
          )}

          {awaitingApproval
            ? "Approve & Execute"
            : "Resume Workflow"}
        </button>

        {awaitingApproval && (
          <button
            disabled={loading}
            onClick={() => onDecision(false)}
            className="flex items-center gap-2 rounded-lg border border-border px-4 py-2 text-sm hover:bg-background disabled:opacity-50"
          >
            <X size={16} />
            Reject
          </button>
        )}
      </div>
    </div>
  );
}