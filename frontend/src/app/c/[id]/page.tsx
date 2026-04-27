"use client";

import { use, useEffect, useRef, useState, type FormEvent } from "react";
import {
  ApiError,
  channelsApi,
  exportChannel,
  getAccessToken,
  messagesApi,
  type Channel,
  type ExportFormat,
  type Message,
} from "@/lib/api";
import { connectChannel } from "@/lib/ws";

export default function ChannelPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  // Re-mounting on id change resets local state cleanly without setState-in-effect.
  return <ChannelView key={id} channelId={id} />;
}

function ChannelView({ channelId }: { channelId: string }) {
  const [channel, setChannel] = useState<Channel | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [body, setBody] = useState("");
  const [sendError, setSendError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;

    channelsApi.list().then((list) => {
      if (cancelled) return;
      setChannel(list.find((c) => c.id === channelId) ?? null);
    });
    messagesApi.list(channelId, { limit: 50 }).then((newest_first) => {
      if (cancelled) return;
      setMessages([...newest_first].reverse());
    });

    const token = getAccessToken();
    if (!token) {
      return () => {
        cancelled = true;
      };
    }

    const conn = connectChannel(channelId, token, (envelope) => {
      const m = envelope as Message;
      setMessages((prev) =>
        prev.some((existing) => existing.id === m.id) ? prev : [...prev, m],
      );
    });

    return () => {
      cancelled = true;
      conn.close();
    };
  }, [channelId]);

  useEffect(() => {
    listRef.current?.scrollTo({
      top: listRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages.length]);

  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const text = body.trim();
    if (!text) return;
    setBody("");
    setSendError(null);
    try {
      await messagesApi.send(channelId, text);
      // The WS will echo the saved message back; no optimistic insert needed.
    } catch (err) {
      setBody(text);
      setSendError(err instanceof ApiError ? err.detail : "send failed");
    }
  }

  async function downloadExport(format: ExportFormat) {
    setExporting(true);
    try {
      const { blob, filename } = await exportChannel(channelId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  }

  return (
    <>
      <header className="border-b border-zinc-200 dark:border-zinc-800 px-4 py-3 flex items-center justify-between gap-4">
        <h2 className="font-semibold truncate">
          # {channel ? channel.name : <span className="text-zinc-400">…</span>}
        </h2>
        <select
          disabled={exporting}
          aria-label="Export channel"
          onChange={(e) => {
            const v = e.target.value as ExportFormat | "";
            if (v) downloadExport(v);
            e.target.value = "";
          }}
          className="text-sm rounded border border-zinc-300 dark:border-zinc-700 px-2 py-1 bg-transparent disabled:opacity-50"
        >
          <option value="">{exporting ? "Exporting…" : "Export…"}</option>
          <option value="markdown">Markdown (.md)</option>
          <option value="json">JSON (.json)</option>
          <option value="text">Plain text (.txt)</option>
        </select>
      </header>

      <div ref={listRef} className="flex-1 overflow-y-auto px-4 py-3 space-y-1.5">
        {messages.length === 0 ? (
          <p className="text-sm text-zinc-500">No messages yet. Say something.</p>
        ) : (
          messages.map((m) => (
            <div key={m.id} className="text-sm">
              <span className="text-xs text-zinc-500 mr-2">
                {new Date(m.created_at).toLocaleTimeString()}
              </span>
              <span className="whitespace-pre-wrap break-words">{m.body}</span>
            </div>
          ))
        )}
      </div>

      <form
        onSubmit={send}
        className="border-t border-zinc-200 dark:border-zinc-800 p-3 flex gap-2"
      >
        <input
          value={body}
          onChange={(e) => setBody(e.target.value)}
          maxLength={2000}
          placeholder="Message…"
          className="flex-1 rounded border border-zinc-300 dark:border-zinc-700 px-3 py-2 bg-transparent"
        />
        <button
          type="submit"
          disabled={!body.trim()}
          className="rounded bg-zinc-900 dark:bg-zinc-100 text-zinc-50 dark:text-zinc-900 px-4 disabled:opacity-50"
        >
          Send
        </button>
      </form>
      {sendError && (
        <p className="text-xs text-red-600 px-3 pb-2">{sendError}</p>
      )}
    </>
  );
}
