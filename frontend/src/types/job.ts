import type { ChatResponse } from "@/types/chat";

export type JobStatus =
  | "queued"
  | "running"
  | "awaiting_approval"
  | "resume_queued"
  | "interrupted"
  | "completed"
  | "incomplete"
  | "rejected"
  | "failed";

export interface BackgroundJob {
  id: string;
  conversation_id: string | null;
  workflow_id: string | null;
  message: string;
  status: JobStatus;
  result: ChatResponse | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobRequest {
  message: string;
  conversation_id?: string;
  document_id?: string;
}

export const ACTIVE_JOB_STATUSES: JobStatus[] = [
  "queued",
  "running",
  "resume_queued",
];

export function isActiveJob(status: JobStatus) {
  return ACTIVE_JOB_STATUSES.includes(status);
}