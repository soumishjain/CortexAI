export interface Source {
  title?: string;
  url?: string;
  page?: number;
  [key: string]: string | number | null | undefined;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sequence?: number;
  created_at?: string;
  sources?: Source[];
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  document_id?: string;
  image_id?: string;
}

export interface ChatResponse {
  conversation_id: string;
  reply: string;
  sources: Source[];

  workflow_id?: string | null;
  status?: WorkflowStatus;
  plan?: ExecutionPlan | null;
}

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
}

export interface PlanStep {
  title: string;
  instruction: string;
}

export interface ExecutionPlan {
  mode: "direct" | "planned";
  steps: PlanStep[];
}

export type WorkflowStatus =
  | "awaiting_approval"
  | "interrupted"
  | "completed"
  | "incomplete"
  | "rejected";