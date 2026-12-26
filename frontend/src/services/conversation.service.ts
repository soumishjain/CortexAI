import api from "@/lib/api";

import type {
  Conversation,
  ConversationDetail,
} from "@/types/chat";

export const conversationService = {
  async getAll(): Promise<Conversation[]> {
    const response = await api.get<Conversation[]>(
      "/conversations"
    );

    return response.data;
  },

  async getById(id: string): Promise<ConversationDetail> {
    const response = await api.get<ConversationDetail>(
      `/conversations/${id}`
    );

    return response.data;
  },

  async rename(
    id: string,
    title: string
  ): Promise<Conversation> {
    const response = await api.patch<Conversation>(
      `/conversations/${id}`,
      { title }
    );

    return response.data;
  },

  async delete(id: string): Promise<void> {
    await api.delete(`/conversations/${id}`);
  },
};