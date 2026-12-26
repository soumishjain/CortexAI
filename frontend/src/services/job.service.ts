import api from "@/lib/api";

import type {
  BackgroundJob,
  JobRequest,
} from "@/types/job";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

export const jobService = {
  async submit(
    payload: JobRequest
  ): Promise<BackgroundJob> {
    const response = await api.post(
      "/jobs",
      payload
    );

    return response.data;
  },

  async getAll(): Promise<BackgroundJob[]> {
    const response = await api.get("/jobs");

    return response.data;
  },

  async getById(
    jobId: string
  ): Promise<BackgroundJob> {
    const response = await api.get(
      `/jobs/${jobId}`
    );

    return response.data;
  },

  async resume(
    jobId: string,
    approved?: boolean
  ): Promise<BackgroundJob> {
    const response = await api.post(
      `/jobs/${jobId}/resume`,
      { approved }
    );

    return response.data;
  },

  connectEvents(jobId: string): EventSource {
    return new EventSource(
      `${API_URL}/jobs/${jobId}/events`,
      {
        withCredentials: true,
      }
    );
  },
};