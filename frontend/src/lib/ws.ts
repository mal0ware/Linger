const WS_BASE = process.env.NEXT_PUBLIC_WS_BASE ?? "ws://localhost:8000";

export interface WsHandle {
  close: () => void;
}

export function connectChannel(
  channelId: string,
  token: string,
  onMessage: (envelope: unknown) => void,
): WsHandle {
  let closed = false;
  let attempt = 0;
  let ws: WebSocket | null = null;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  function open() {
    if (closed) return;
    const url = `${WS_BASE}/ws/${channelId}?token=${encodeURIComponent(token)}`;
    ws = new WebSocket(url);

    ws.onopen = () => {
      attempt = 0;
    };
    ws.onmessage = (e) => {
      try {
        onMessage(JSON.parse(e.data));
      } catch {
        /* malformed frame */
      }
    };
    ws.onclose = (e) => {
      if (closed) return;
      // 4401 is our app-defined "auth required/failed" — never retry that.
      if (e.code === 4401) return;
      const delay = Math.min(1000 * 2 ** attempt, 10000);
      attempt += 1;
      reconnectTimer = setTimeout(open, delay);
    };
    ws.onerror = () => {
      // onclose runs after; let it handle reconnect.
    };
  }

  open();

  return {
    close: () => {
      closed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (ws && ws.readyState <= WebSocket.OPEN) ws.close();
    },
  };
}
