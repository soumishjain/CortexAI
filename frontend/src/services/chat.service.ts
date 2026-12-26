import api from "@/lib/api";

import type {
  ChatRequest,
  ChatResponse,
} from "@/types/chat";
import { streamRequest } from "@/lib/stream";
import { StreamEvent } from "@/types/stream";

export const chatService = {
  async sendMessage(
    payload: ChatRequest
  ): Promise<ChatResponse> {
    const response = await api.post<ChatResponse>(
      "/chat",
      payload
    );

    return response.data;
  },

  async getWorkflow(
    conversationId: string,
    workflowId: string
  ): Promise<ChatResponse> {
    const response = await api.get<ChatResponse>(
      `/workflows/${conversationId}/${workflowId}`
    );

    return response.data;
  },

  async resumeWorkflow(
    conversationId: string,
    workflowId: string,
    approved?: boolean
  ): Promise<ChatResponse> {
    const response = await api.post<ChatResponse>(
      `/workflows/${conversationId}/${workflowId}/resume`,
      { approved }
    );

    return response.data;
  },

  sendMessageStream(
  payload: ChatRequest,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal
) {
  return streamRequest<ChatResponse>(
    "/chat/stream",
    payload,
    onEvent,
    signal
  );
},

resumeWorkflowStream(
  conversationId: string,
  workflowId: string,
  approved: boolean | undefined,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal
) {
  return streamRequest<ChatResponse>(
    `/workflows/${conversationId}/${workflowId}/resume/stream`,
    { approved },
    onEvent,
    signal
  );
},

};

