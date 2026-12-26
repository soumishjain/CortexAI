import api from "@/lib/api";

import type {
  DocumentUploadResponse,
  ImageResponse,
} from "@/types/attachment";

export const attachmentService = {
  async uploadDocument(
    file: File
  ): Promise<DocumentUploadResponse> {
    const formData = new FormData();

    formData.append("file", file);

    const response = await api.post<DocumentUploadResponse>(
      "/documents/upload",
      formData
    );

    return response.data;
  },

  async askImage(
    file: File,
    question: string,
    conversationId?: string
  ): Promise<ImageResponse> {
    const formData = new FormData();

    formData.append("file", file);
    formData.append("question", question);

    if (conversationId) {
      formData.append("conversation_id", conversationId);
    }

    const response = await api.post<ImageResponse>(
      "/images/ask",
      formData
    );

    return response.data;
  },
};