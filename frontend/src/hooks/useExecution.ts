"use client";

import { useState, useRef } from "react";

import {
  StreamEvent,
  ExecutionEvent,
} from "@/types/stream";

export function useExecution() {
  const [events, setEvents] = useState<ExecutionEvent[]>([]);

  const [streamingAnswer, setStreamingAnswer] =
    useState("");

  const [isStreaming, setIsStreaming] =
    useState(false);

  const controllerRef =
    useRef<AbortController | null>(null);

  function updateEvent(
    id: string,
    title: string,
    status: ExecutionEvent["status"],
    description?: string
  ) {
    setEvents((previous) => {
      const exists = previous.some(
        (item) => item.id === id
      );

      if (exists) {
        return previous.map((item) =>
          item.id === id
            ? {
                ...item,
                title,
                status,
                description,
              }
            : item
        );
      }

      return [
        ...previous,
        {
          id,
          title,
          status,
          description,
        },
      ];
    });
  }

  function startExecution() {
    controllerRef.current?.abort();

    const controller = new AbortController();

    controllerRef.current = controller;

    setEvents([]);
    setStreamingAnswer("");
    setIsStreaming(true);

    return controller.signal;
  }

function finishExecution() {

  setIsStreaming(false);

  setStreamingAnswer("");

  controllerRef.current = null;
}

  function stopExecution() {
    controllerRef.current?.abort();
  }

  function clearExecution() {
    setEvents([]);
    setStreamingAnswer("");
  }

  function handleEvent({ event, data }: StreamEvent) {
    switch (event) {
      case "memory_loading":
        updateEvent(
          "memory",
          "Loading conversation memory",
          "running"
        );
        break;

      case "context_building":
        updateEvent(
          "memory",
          "Conversation memory loaded",
          "completed"
        );

        updateEvent(
          "context",
          "Preparing context",
          "running"
        );
        break;

      case "planning_started":
        updateEvent(
          "context",
          "Context prepared",
          "completed"
        );

        updateEvent(
          "planner",
          "Generating execution plan",
          "running"
        );
        break;

      case "plan_created":
        updateEvent(
          "planner",
          "Execution plan generated",
          "completed",
          `${data.total_steps ?? 0} planned steps`
        );
        break;

      case "tools_loading":
        updateEvent(
          "discovery",
          "Discovering available tools",
          "running"
        );
        break;

      case "tools_loaded":
        updateEvent(
          "discovery",
          "Tools discovered",
          "completed",
          `${data.tools?.length ?? 0} tools available`
        );
        break;

      case "tool_started":
        updateEvent(
          `tool-${data.call_id}`,
          data.tool || "Executing tool",
          "running"
        );
        break;

      case "tool_completed":
        updateEvent(
          `tool-${data.call_id}`,
          data.tool || "Tool executed",
          "completed"
        );
        break;

      case "tool_failed":
        updateEvent(
          `tool-${data.call_id}`,
          data.tool || "Tool failed",
          "failed",
          data.message
        );
        break;

      case "step_started":
        updateEvent(
          `step-${data.step}`,
          data.title || "Executing step",
          "running",
          `Step ${data.step} of ${data.total_steps}`
        );
        break;

      case "step_completed":
        updateEvent(
          `step-${data.step}`,
          data.title || "Step finished",
          data.status === "completed"
            ? "completed"
            : "failed"
        );
        break;

      case "attempt_started":
        updateEvent(
          `attempt-${data.title}-${data.attempt}`,
          `Attempt ${data.attempt}: ${data.title}`,
          "running"
        );
        break;

      case "evaluation_started":
        updateEvent(
          `evaluation-${data.title}`,
          `Evaluating: ${data.title}`,
          "running"
        );
        break;

      case "evaluation_completed":
        updateEvent(
          `evaluation-${data.title}`,
          `Evaluation: ${data.title}`,
          data.verdict === "accepted"
            ? "completed"
            : "failed",
          `Score: ${data.score}/100 | ${data.verdict}`
        );

        setEvents((previous) =>
          previous.map((item) =>
            item.id.startsWith(
              `attempt-${data.title}-`
            ) && item.status === "running"
              ? {
                  ...item,
                  status:
                    data.verdict === "accepted"
                      ? "completed"
                      : "failed",
                }
              : item
          )
        );
        break;

      case "approval_required":
        updateEvent(
          "approval",
          "Waiting for plan approval",
          "running"
        );
        break;

      case "workflow_resumed":
        updateEvent(
          "approval",
          data.approved === false
            ? "Plan rejected"
            : "Workflow resumed",
          "completed"
        );
        break;

      case "image_processing":
        updateEvent(
          "image",
          "Analyzing image",
          "running"
        );
        break;

      case "answer_started":
        setStreamingAnswer("");

        updateEvent(
          "answer",
          "Generating final response",
          "running"
        );
        break;

      case "answer_delta":
        setStreamingAnswer(
          (previous) => previous + (data.text || "")
        );
        break;

      case "answer_completed":
        updateEvent(
          "answer",
          "Response generated",
          "completed"
        );
        break;

      case "execution_error":
        setStreamingAnswer("");

        setEvents((previous) =>
        previous.map((item) =>
            item.status === "running"
            ? { ...item, status: "failed" }
            : item
        )
        );
        updateEvent(
          "error",
          data.message || "Execution failed",
          "failed"
        );
        break;

      case "result":
        setStreamingAnswer("");
        setIsStreaming(false);
        setEvents((previous) =>
          previous.map((item) =>
            item.status === "running" &&
            item.id !== "approval"
              ? {
                  ...item,
                  status:
                    data.status === "incomplete"
                      ? "failed"
                      : "completed",
                }
              : item
          )
        );
        break;
    }
  }

  return {
    events,
    streamingAnswer,
    isStreaming,
    startExecution,
    finishExecution,
    stopExecution,
    clearExecution,
    handleEvent,
  };
}