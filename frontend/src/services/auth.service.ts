import api from "@/lib/api";
import type { User } from "@/types/auth";

export const authService = {
  async getCurrentUser(): Promise<User> {
    const response = await api.get<User>("/auth/me");
    return response.data;
  },

  login(): void {
    window.location.assign(
      `${process.env.NEXT_PUBLIC_API_URL}/auth/google/login`
    );
  },

  async logout(): Promise<void> {
    await api.post("/auth/logout");
  },
};