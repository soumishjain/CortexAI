"use client";

import {
  useState,
  useEffect,
  useCallback,
  useRef,
} from "react";

import { jobService } from "@/services/job.service";

import {
  BackgroundJob,
  JobRequest,
  isActiveJob,
} from "@/types/job";

export interface JobEvent {
  id: string;
  event: string;
  data: Record<string, unknown>;
}

const EVENT_TYPES = [
  "job_started",
  "job_finished",
  "job_failed",
  "conversation_ready",
  "workflow_started",
  "memory_loading",
  "context_building",
  "planning_started",
  "plan_created",
  "tools_loading",
  "tools_loaded",
  "direct_execution_started",
  "direct_execution_completed",
  "tool_started",
  "tool_completed",
  "tool_failed",
  "step_started",
  "step_completed",
  "attempt_started",
  "evaluation_started",
  "evaluation_completed",
  "approval_required",
  "workflow_resumed",
  "answer_started",
  "answer_delta",
  "answer_completed",
];

export function useJobs() {
  const [jobs, setJobs] = useState<
    BackgroundJob[]
  >([]);

  const [selectedId, setSelectedId] =
    useState<string | null>(null);

  const [events, setEvents] = useState<
    JobEvent[]
  >([]);

  const [loading, setLoading] =
    useState(true);

  const [busy, setBusy] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const [connected, setConnected] =
    useState(false);

  const seenEvents = useRef(
    new Set<string>()
  );

  const selectedJob =
    jobs.find(
      (job) => job.id === selectedId
    ) ?? null;

  const active = selectedJob
    ? isActiveJob(selectedJob.status)
    : false;

  const refreshJobs = useCallback(async () => {
    try {
      const result =
        await jobService.getAll();

      setJobs(result);
    } catch {
      setError("Unable to load background jobs.");
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshJob = useCallback(
    async (jobId: string) => {
      try {
        const job =
          await jobService.getById(jobId);

        setJobs((previous) => {
          const exists = previous.some(
            (item) => item.id === job.id
          );

          if (!exists) {
            return [job, ...previous];
          }

          return previous.map((item) =>
            item.id === job.id
              ? job
              : item
          );
        });
      } catch {
        setError("Unable to refresh job status.");
      }
    },
    []
  );

  // Load previous jobs and periodically
  // synchronize their persistent status.
  useEffect(() => {
    void refreshJobs();

    const timer = window.setInterval(
      refreshJobs,
      5000
    );

    return () => {
      window.clearInterval(timer);
    };
  }, [refreshJobs]);

  // Reset timeline when switching jobs.
  useEffect(() => {
    setEvents([]);
    seenEvents.current.clear();
  }, [selectedId]);

  // Connect to Redis-backed SSE stream.
  useEffect(() => {
    if (!selectedId || !active) {
      setConnected(false);
      return;
    }

    const source =
      jobService.connectEvents(selectedId);

    source.onopen = () => {
      setConnected(true);
    };

    source.onerror = () => {
      setConnected(false);
    };

    const handleEvent = (
      event: MessageEvent
    ) => {
      try {
        const data = JSON.parse(event.data);

        const eventId =
          event.lastEventId;

        if (
          eventId &&
          seenEvents.current.has(eventId)
        ) {
          return;
        }

        if (eventId) {
          seenEvents.current.add(eventId);
        }

        setEvents((previous) => [
          ...previous,
          {
            id: eventId,
            event: event.type,
            data,
          },
        ]);

        if (
          event.type === "job_finished" ||
          event.type === "job_failed" ||
          event.type === "approval_required"
        ) {
          void refreshJob(selectedId);
        }
      } catch {
        console.error(
          "Invalid background job event"
        );
      }
    };

    EVENT_TYPES.forEach((type) => {
      source.addEventListener(
        type,
        handleEvent as EventListener
      );
    });

    return () => {
      source.close();
      setConnected(false);
    };
  }, [selectedId, active, refreshJob]);

  async function submitJob(
    payload: JobRequest
  ) {
    setBusy(true);
    setError(null);

    try {
      const job =
        await jobService.submit(payload);

      setJobs((previous) => [
        job,
        ...previous,
      ]);

      setSelectedId(job.id);

      return job;
    } catch {
      setError(
        "Job submission could not be confirmed. Check your task list before retrying."
      );

      await refreshJobs();

      return null;
    } finally {
      setBusy(false);
    }
  }

  async function resumeJob(
    jobId: string,
    approved?: boolean
  ) {
    setBusy(true);
    setError(null);

    try {
      const job = await jobService.resume(
        jobId,
        approved
      );

      setJobs((previous) =>
        previous.map((item) =>
          item.id === job.id
            ? job
            : item
        )
      );

      await refreshJob(jobId);
    } catch {
      setError(
        "Resume request could not be confirmed."
      );

      await refreshJob(jobId);
    } finally {
      setBusy(false);
    }
  }

  return {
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
  };
}