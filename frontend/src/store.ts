import { create } from "zustand";
import { api, getToken, setToken } from "./api";
import type { UserOut } from "./types";

interface AuthState {
  token: string | null;
  user: UserOut | null;
  ready: boolean;
  bootstrap: () => Promise<void>;
  setSession: (token: string, user: UserOut) => void;
  refresh: () => Promise<UserOut | null>;
  logout: () => void;
}

export const useAuth = create<AuthState>((set, get) => ({
  token: getToken(),
  user: null,
  ready: false,
  bootstrap: async () => {
    const token = getToken();
    if (!token) {
      set({ token: null, user: null, ready: true });
      return;
    }
    try {
      const data = await api.get<{ user: UserOut }>("/auth/me", { token });
      set({ token, user: data.user, ready: true });
    } catch {
      setToken(null);
      set({ token: null, user: null, ready: true });
    }
  },
  setSession: (token, user) => {
    setToken(token);
    set({ token, user, ready: true });
  },
  refresh: async () => {
    if (!get().token) return null;
    try {
      const data = await api.get<{ user: UserOut }>("/auth/me");
      set({ user: data.user });
      return data.user;
    } catch {
      return null;
    }
  },
  logout: () => {
    setToken(null);
    set({ token: null, user: null, ready: true });
  },
}));

export interface ToastItem {
  id: number;
  message: string;
  kind: "success" | "error" | "info";
}

interface ToastState {
  toasts: ToastItem[];
  push: (message: string, kind?: ToastItem["kind"]) => void;
  remove: (id: number) => void;
}

let toastId = 0;
export const useToast = create<ToastState>((set, get) => ({
  toasts: [],
  push: (message, kind = "info") => {
    const id = ++toastId;
    set({ toasts: [...get().toasts, { id, message, kind }] });
    setTimeout(() => get().remove(id), 5200);
  },
  remove: (id) => set({ toasts: get().toasts.filter((t) => t.id !== id) }),
}));

const RECENT_KEY = "sf3d_recent_models";

export interface RecentModel {
  id: number;
  name: string;
  manufacturer: string;
  category_slug: string;
  version: string;
  preview_url: string;
  viewed_at: number;
}

export function getRecentModels(): RecentModel[] {
  try {
    const raw = localStorage.getItem(RECENT_KEY);
    const list = raw ? (JSON.parse(raw) as RecentModel[]) : [];
    return Array.isArray(list) ? list : [];
  } catch { return []; }
}

export function pushRecentModel(item: Omit<RecentModel, "viewed_at">): void {
  try {
    const list = getRecentModels().filter((m) => m.id !== item.id);
    list.unshift({ ...item, viewed_at: Date.now() });
    localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, 8)));
  } catch { /* ignore */ }
}
