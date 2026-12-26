"use client";

import { useState } from "react";

import Link from "next/link";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import {
  ArrowLeft,
  Layers,
  Play,
  RefreshCw,
  Loader2,
  CheckCircle2,
  XCircle,
  Clock,
  Activity,
} from "lucide-react";

import { useJobs } from "@/hooks/useJobs";

import {
  JobStatus,
  isActiveJob,
} from "@/types/job";

function StatusBadge({
  status,
}: {
  status: JobStatus;
}) {
  const colors: Record<JobStatus, string> = {
    queued: "bg-zinc-100 text-zinc-600",
    resume_queued: "bg-zinc-100 text-zinc-600",
    running: "bg-blue-100 text-blue-700",
    completed: "bg-green-100 text-green-700",
    awaiting_approval: "bg-amber-100 text-amber-700",
    interrupted: "bg-amber-100 text-amber-700",
    incomplete: "bg-amber-100 text-amber-700",
    failed: "bg-red-100 text-red-700",
    rejected: "bg-red-100 text-red-700",
  };

  return (
    <span
      className={`rounded-full px-2.5 py-1 text-xs font-medium ${
        colors[status] || colors.queued
      }`}
    >
      {status.replaceAll("_", " ")}
    </span>
  );
}

export default function JobsPage() {
  const [message, setMessage] =
    useState("");

  const {
    jobs,
    selectedJob,
    selectedId,
    setSelectedId,
    events,
    loading,
    busy,
    error,
    connected,
    submitJob,
    resumeJob,
    refreshJobs,
  } = useJobs();

  async function handleSubmit(
    e: React.FormEvent
  ) {
    e.preventDefault();

    const query = message.trim();

    if (!query || busy) return;

    const job = await submitJob({
      message: query,
    });

    if (job) {
      setMessage("");
    }
  }

  const plan =
    selectedJob?.result?.plan;

  const running =
    selectedJob &&
    isActiveJob(selectedJob.status);

  const streamingAnswer = events
    .filter(
      (event) =>
        event.event === "answer_delta"
    )
    .map(
      (event) =>
        String(event.data.text ?? "")
    )
    .join("");

  const timeline = events.filter(
    (event) =>
      event.event !== "answer_delta"
  );

  return (
    <main className="min-h-screen bg-zinc-50 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100">

      {/* Header */}
      <header className="border-b border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-900">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">

          <div className="flex items-center gap-4">
            <Link
              href="/chat"
              className="rounded-lg p-2 hover:bg-zinc-100 dark:hover:bg-zinc-800"
            >
              <ArrowLeft size={20} />
            </Link>

            <Layers size={24} />

            <div>
              <h1 className="text-lg font-semibold">
                Background Tasks
              </h1>

              <p className="text-xs text-zinc-500">
                CortexAI Agent Workspace
              </p>
            </div>
          </div>

          <button
            onClick={() => void refreshJobs()}
            className="rounded-lg border border-zinc-200 p-2 dark:border-zinc-700"
            aria-label="Refresh jobs"
          >
            <RefreshCw size={18} />
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-6 p-6">

        {/* Submit job */}
        <form
          onSubmit={handleSubmit}
          className="space-y-3 rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900"
        >
          <h2 className="font-semibold">
            Create background task
          </h2>

          <textarea
            value={message}
            onChange={(e) =>
              setMessage(e.target.value)
            }
            maxLength={5000}
            rows={4}
            placeholder="Describe a research or analysis task..."
            className="w-full resize-none rounded-lg border border-zinc-200 bg-transparent p-3 outline-none focus:border-blue-500 dark:border-zinc-700"
          />

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={
                busy || !message.trim()
              }
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              {busy ? (
                <Loader2
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <Play size={16} />
              )}

              Run in background
            </button>
          </div>
        </form>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-[320px_1fr]">

          {/* Job history */}
          <aside className="rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">

            <h2 className="mb-4 font-semibold">
              Your tasks ({jobs.length})
            </h2>

            {loading && (
              <Loader2
                className="animate-spin"
                size={20}
              />
            )}

            {!loading && jobs.length === 0 && (
              <p className="text-sm text-zinc-500">
                No background tasks yet.
              </p>
            )}

            <div className="max-h-[650px] space-y-2 overflow-y-auto">
              {jobs.map((job) => (
                <button
                  key={job.id}
                  onClick={() =>
                    setSelectedId(job.id)
                  }
                  className={`w-full space-y-2 rounded-lg border p-3 text-left transition ${
                    selectedId === job.id
                      ? "border-blue-500 bg-blue-50 dark:bg-blue-950/30"
                      : "border-zinc-200 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800"
                  }`}
                >
                  <p className="line-clamp-2 text-sm font-medium">
                    {job.message}
                  </p>

                  <StatusBadge
                    status={job.status}
                  />

                  <p className="text-xs text-zinc-500">
                    {new Date(
                      job.created_at
                    ).toLocaleString()}
                  </p>
                </button>
              ))}
            </div>
          </aside>

          {/* Job details */}
          <section className="min-w-0 space-y-5 rounded-xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">

            {!selectedJob ? (
              <div className="flex min-h-80 flex-col items-center justify-center gap-3 text-zinc-500">
                <Layers size={36} />

                <p className="text-sm">
                  Select a task to view its execution.
                </p>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold">
                    Execution details
                  </h2>

                  <StatusBadge
                    status={selectedJob.status}
                  />
                </div>

                <p className="whitespace-pre-wrap rounded-lg bg-zinc-100 p-3 text-sm dark:bg-zinc-800">
                  {selectedJob.message}
                </p>

                {running && (
                  <div className="flex items-center gap-2 text-sm text-blue-600">
                    <Loader2
                      size={16}
                      className="animate-spin"
                    />

                    {connected
                      ? "Live execution connected"
                      : "Waiting for progress events..."}
                  </div>
                )}

                {/* Human approval */}
                {selectedJob.status ===
                  "awaiting_approval" && (
                  <div className="space-y-4 rounded-xl border border-amber-300 p-4">

                    <div className="flex items-center gap-2 text-amber-600">
                      <Clock size={18} />

                      <h3 className="font-semibold">
                        Approval required
                      </h3>
                    </div>

                    <div className="space-y-3">
                      {plan?.steps?.map(
                        (step, index) => (
                          <div
                            key={index}
                            className="rounded-lg bg-zinc-100 p-3 dark:bg-zinc-800"
                          >
                            <p className="text-sm font-medium">
                              {index + 1}. {step.title}
                            </p>

                            <p className="mt-1 text-xs text-zinc-500">
                              {step.instruction}
                            </p>
                          </div>
                        )
                      )}
                    </div>

                    <div className="flex gap-2">
                      <button
                        disabled={busy}
                        onClick={() =>
                          resumeJob(
                            selectedJob.id,
                            true
                          )
                        }
                        className="rounded-lg bg-green-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                      >
                        Approve & Execute
                      </button>

                      <button
                        disabled={busy}
                        onClick={() =>
                          resumeJob(
                            selectedJob.id,
                            false
                          )
                        }
                        className="rounded-lg border border-red-300 px-4 py-2 text-sm text-red-600 disabled:opacity-50"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                )}

                {/* Interrupted workflow */}
                {selectedJob.status ===
                  "interrupted" && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      resumeJob(selectedJob.id)
                    }
                    className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                  >
                    Resume workflow
                  </button>
                )}

                {/* Live timeline */}
                {timeline.length > 0 && (
                  <div className="space-y-3">

                    <h3 className="flex items-center gap-2 text-sm font-semibold">
                      <Activity size={17} />
                      Execution timeline
                    </h3>

                    <div className="max-h-80 space-y-2 overflow-y-auto">
                      {timeline.map(
                        (event, index) => (
                          <div
                            key={
                              event.id || index
                            }
                            className="flex items-start gap-3 rounded-lg bg-zinc-50 p-3 dark:bg-zinc-800"
                          >
                            {event.event.includes(
                              "failed"
                            ) ? (
                              <XCircle
                                size={16}
                                className="mt-0.5 shrink-0 text-red-500"
                              />
                            ) : (
                              <Activity
                                size={16}
                                className="mt-0.5 shrink-0 text-blue-500"
                              />
                            )}

                            <div className="min-w-0">
                              <p className="text-sm capitalize">
                                {event.event.replaceAll(
                                  "_",
                                  " "
                                )}
                              </p>

                              <p className="break-words text-xs text-zinc-500">
                                {String(
                                  event.data.title ??
                                  event.data.tool ??
                                  event.data.message ??
                                  ""
                                )}
                              </p>
                            </div>
                          </div>
                        )
                      )}
                    </div>
                  </div>
                )}

                {/* Live answer */}
                {running && streamingAnswer && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold">
                      Generating response...
                    </h3>

                    <div className="prose max-w-none break-words dark:prose-invert">
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                      >
                        {streamingAnswer}
                      </ReactMarkdown>
                    </div>
                  </div>
                )}

                {/* Persistent result */}
                {!running &&
                  selectedJob.result?.reply && (
                  <div className="space-y-4 border-t border-zinc-200 pt-4 dark:border-zinc-800">

                    <h3 className="flex items-center gap-2 font-semibold">
                      {selectedJob.status ===
                        "completed" && (
                        <CheckCircle2
                          size={18}
                          className="text-green-500"
                        />
                      )}

                      Result
                    </h3>

                    <div className="prose max-w-none break-words dark:prose-invert">
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                      >
                        {selectedJob.result.reply}
                      </ReactMarkdown>
                    </div>

                    {selectedJob.result.sources
                      ?.length > 0 && (
                      <div className="space-y-2">
                        <h4 className="text-sm font-semibold">
                          Sources
                        </h4>

                        {selectedJob.result.sources.map(
                          (source, index) => {
                            const url = source.url;

                            return (
                              <div
                                key={index}
                                className="rounded-lg border border-zinc-200 p-3 text-xs dark:border-zinc-800"
                              >
                                {typeof url ===
                                  "string" &&
                                /^https?:\/\//i.test(
                                  url
                                ) ? (
                                  <a
                                    href={url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="break-all text-blue-600 hover:underline"
                                  >
                                    {source.title ||
                                      url}
                                  </a>
                                ) : (
                                  String(
                                    source.title ||
                                    source.source ||
                                    `Source ${index + 1}`
                                  )
                                )}
                              </div>
                            );
                          }
                        )}
                      </div>
                    )}
                  </div>
                )}

                {selectedJob.error && (
                  <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                    {selectedJob.error}
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}