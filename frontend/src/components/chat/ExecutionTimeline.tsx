"use client";

import { useState } from "react";

import {
  CheckCircle2,
  XCircle,
  Loader2,
  ChevronDown,
  ChevronRight,
  Activity,
} from "lucide-react";

import { ExecutionEvent } from "@/types/stream";

interface Props {
  events: ExecutionEvent[];
  isStreaming: boolean;
}

export default function ExecutionTimeline({
  events,
  isStreaming,
}: Props) {
  const [expanded, setExpanded] = useState(true);

  if (!events.length) return null;

  const completed = events.filter(
    (event) => event.status === "completed"
  ).length;

  return (
    <div className="my-4 rounded-xl border border-neutral-700/40 bg-neutral-500/5">

      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center gap-3 px-4 py-3 text-left"
      >
        <Activity className="h-4 w-4 text-blue-500" />

        <span className="text-sm font-medium">
          Agent execution
        </span>

        <span className="ml-auto text-xs text-neutral-500">
          {completed}/{events.length} completed
        </span>

        {expanded ? (
          <ChevronDown className="h-4 w-4" />
        ) : (
          <ChevronRight className="h-4 w-4" />
        )}
      </button>

      {expanded && (
        <div className="space-y-4 border-t border-neutral-700/30 px-4 py-4">

          {events.map((event) => (
            <div
              key={event.id}
              className="flex items-start gap-3"
            >
              {event.status === "completed" ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-green-500" />
              ) : event.status === "failed" ? (
                <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-500" />
              ) : (
                <Loader2
                  className={`mt-0.5 h-4 w-4 shrink-0 text-blue-500 ${
                    isStreaming ? "animate-spin" : ""
                  }`}
                />
              )}

              <div>
                <p className="text-sm">
                  {event.title.replaceAll("_", " ")}
                </p>

                {event.description && (
                  <p className="mt-1 text-xs text-neutral-500">
                    {event.description}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}