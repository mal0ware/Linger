const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api/v1";
const REFRESH_KEY = "linger_refresh";

export class ApiError extends Error {
  constructor(public status: number, public detail: string) {
    super(detail);
  }
}

let accessToken: string | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function setTokens(access: string, refresh?: string): void {
  accessToken = access;
  if (refresh && typeof window !== "undefined") {
    window.localStorage.setItem(REFRESH_KEY, refresh);
  }
}

export function clearTokens(): void {
  accessToken = null;
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(REFRESH_KEY);
  }
}

function getStoredRefresh(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(REFRESH_KEY);
}

async function tryRefresh(): Promise<boolean> {
  const refresh = getStoredRefresh();
  if (!refresh) return false;
  try {
    const r = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!r.ok) {
      clearTokens();
      return false;
    }
    const body = await r.json();
    accessToken = body.access_token;
    return true;
  } catch {
    return false;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

  let r = await fetch(`${API_BASE}${path}`, { ...init, headers });

  if (r.status === 401 && (await tryRefresh())) {
    headers.set("Authorization", `Bearer ${accessToken}`);
    r = await fetch(`${API_BASE}${path}`, { ...init, headers });
  }

  if (!r.ok) {
    let detail = r.statusText;
    try {
      const body = await r.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join(", ");
    } catch {
      /* swallow JSON parse errors; fall back to statusText */
    }
    throw new ApiError(r.status, detail);
  }

  if (r.status === 204) return undefined as T;
  return (await r.json()) as T;
}

export interface User {
  id: string;
  email: string;
  display_name: string;
  created_at: string;
}

export interface Channel {
  id: string;
  name: string;
  created_by: string;
  created_at: string;
}

export interface Message {
  id: string;
  channel_id: string;
  author_id: string;
  body: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  user: User;
}

export const auth = {
  register: (email: string, password: string, display_name: string) =>
    request<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, display_name }),
    }),
  login: (email: string, password: string) =>
    request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/users/me"),
};

export const channelsApi = {
  list: () => request<Channel[]>("/channels"),
  create: (name: string) =>
    request<Channel>("/channels", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
};

export const messagesApi = {
  list: (channelId: string, opts?: { before?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (opts?.before) qs.set("before", opts.before);
    if (opts?.limit) qs.set("limit", String(opts.limit));
    const query = qs.toString();
    return request<Message[]>(`/channels/${channelId}/messages${query ? `?${query}` : ""}`);
  },
  send: (channelId: string, body: string) =>
    request<Message>(`/channels/${channelId}/messages`, {
      method: "POST",
      body: JSON.stringify({ body }),
    }),
};

export interface ChatBlock {
  id: string;
  channel_id: string;
  name: string;
  start_message_id: string;
  end_message_id: string;
  created_by: string;
  created_at: string;
}

export interface BlockWithMessages extends ChatBlock {
  messages: Message[];
}

export interface ShareCreated {
  token: string;
  expires_at: string;
}

export const blocksApi = {
  list: (channelId: string) =>
    request<ChatBlock[]>(`/channels/${channelId}/blocks`),
  create: (
    channelId: string,
    name: string,
    startMessageId: string,
    endMessageId: string,
  ) =>
    request<ChatBlock>(`/channels/${channelId}/blocks`, {
      method: "POST",
      body: JSON.stringify({
        name,
        start_message_id: startMessageId,
        end_message_id: endMessageId,
      }),
    }),
  get: (blockId: string) => request<BlockWithMessages>(`/blocks/${blockId}`),
  createShare: (blockId: string, expiresInDays = 30) =>
    request<ShareCreated>(`/blocks/${blockId}/share`, {
      method: "POST",
      body: JSON.stringify({ expires_in_days: expiresInDays }),
    }),
};

export async function viewSharedBlock(token: string): Promise<BlockWithMessages> {
  const r = await fetch(`${API_BASE}/share/${token}`);
  if (!r.ok) {
    let detail = r.statusText;
    try {
      const body = await r.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* fall through */
    }
    throw new ApiError(r.status, detail);
  }
  return (await r.json()) as BlockWithMessages;
}

export type ExportFormat = "json" | "text" | "markdown";

export async function exportChannel(
  channelId: string,
  format: ExportFormat,
): Promise<{ blob: Blob; filename: string }> {
  const url = `${API_BASE}/channels/${channelId}/export?format=${format}`;
  const buildHeaders = () => {
    const h = new Headers();
    if (accessToken) h.set("Authorization", `Bearer ${accessToken}`);
    return h;
  };

  let r = await fetch(url, { headers: buildHeaders() });
  if (r.status === 401 && (await tryRefresh())) {
    r = await fetch(url, { headers: buildHeaders() });
  }
  if (!r.ok) throw new ApiError(r.status, r.statusText);

  const blob = await r.blob();
  const cd = r.headers.get("Content-Disposition") ?? "";
  const m = cd.match(/filename="?([^";]+)"?/);
  const ext = format === "markdown" ? "md" : format === "text" ? "txt" : "json";
  const filename = m?.[1] ?? `channel.${ext}`;
  return { blob, filename };
}

export async function bootstrapAuth(): Promise<User | null> {
  const refresh = getStoredRefresh();
  if (!refresh) return null;
  const ok = await tryRefresh();
  if (!ok) return null;
  try {
    return await auth.me();
  } catch {
    clearTokens();
    return null;
  }
}
