import { api } from "@/lib/api";
import type { CurrentUser } from "@/lib/types";

/** Typed wrappers over the PR-A identity endpoints (/api/v1/auth/*). */
export interface RegisterInput { email: string; password: string; full_name: string; invitation_token?: string }
export interface LoginInput { email: string; password: string }

export const authService = {
  csrf: () => api.get<void>("/auth/csrf"),
  register: (input: RegisterInput) => api.post<CurrentUser & { invitation_pending?: boolean }>("/auth/register", input),
  login: (input: LoginInput) => api.post<CurrentUser>("/auth/login", input),
  logout: () => api.post<void>("/auth/logout"),
  me: () => api.get<CurrentUser>("/auth/me"),
  updateProfile: (fullName: string) => api.patch<CurrentUser>("/auth/me", { full_name: fullName }),
  verifyEmail: (token: string) => api.post<{ detail: string }>("/auth/verify-email", { token }),
  resendVerification: () => api.post<void>("/auth/resend-verification"),
  requestPasswordReset: (email: string) => api.post<{ detail: string }>("/auth/password-reset", { email }),
  confirmPasswordReset: (token: string, newPassword: string) =>
    api.post<{ detail: string }>("/auth/password-reset/confirm", { token, new_password: newPassword }),
  changePassword: (currentPassword: string, newPassword: string) =>
    api.post<{ detail: string }>("/auth/change-password", { current_password: currentPassword, new_password: newPassword }),
};
