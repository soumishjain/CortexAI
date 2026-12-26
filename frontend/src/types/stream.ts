export interface StreamEvent {
  event: string;
  data: {
    timestamp?: string;
    message?: string;
    conversation_id?: string;
    workflow_id?: string;
    title?: string;
    tool?: string;
    call_id?: string;
    tools?: string[];
    step?: number;
    total_steps?: number;
    attempt?: number;
    max_attempts?: number;
    score?: number;
    verdict?: string;
    status?: string;
    text?: string;
    [key: string]: unknown;
  };
}

export interface ExecutionEvent {
  id: string;
  title: string;
  status: "running" | "completed" | "failed";
  description?: string;
}