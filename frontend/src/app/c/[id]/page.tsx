"use client";

import {
  use,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ApiError,
  blocksApi,
  channelsApi,
  exportChannel,
  getAccessToken,
  messagesApi,
  type Channel,
  type ChatBlock,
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
  return <ChannelView key={id} channelId={id} />;
}

type Mode = "view" | "selecting";

function ChannelView({ channelId }: { channelId: string }) {
  const router = useRouter();
  const [channel, setChannel] = useState<Channel | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [blocks, setBlocks] = useState<ChatBlock[]>([]);
  const [body, setBody] = useState("");
  const [sendError, setSendError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  const [mode, setMode] = useState<Mode>("view");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [blockName, setBlockName] = useState("");
  const [savingBlock, setSavingBlock] = useState(false);
  const [blockError, setBlockError] = useState<string | null>(null);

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
    blocksApi.list(channelId).then((bs) => {
      if (cancelled) return;
      setBlocks(bs);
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
    if (mode !== "view") return;
    listRef.current?.scrollTo({
      top: listRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages.length, mode]);

  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const text = body.trim();
    if (!text) return;
    setBody("");
    setSendError(null);
    try {
      await messagesApi.send(channelId, text);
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

  function startSelecting() {
    setMode("selecting");
    setSelected(new Set());
    setBlockName("");
    setBlockError(null);
  }

  function cancelSelecting() {
    setMode("view");
    setSelected(new Set());
    setBlockName("");
    setBlockError(null);
  }

  function toggleMessage(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function saveBlock(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (selected.size < 1 || savingBlock) return;
    setSavingBlock(true);
    setBlockError(null);
    try {
      // Pick min and max selected message ids by their position in the list
      const selectedMsgs = messages.filter((m) => selected.has(m.id));
      const start = selectedMsgs[0];
      const end = selectedMsgs[selectedMsgs.length - 1];
      const block = await blocksApi.create(channelId, blockName.trim(), start.id, end.id);
      router.push(`/c/${channelId}/b/${block.id}`);
    } catch (err) {
      setBlockError(err instanceof ApiError ? err.detail : "save failed");
    } finally {
      setSavingBlock(false);
    }
  }

  return (
    <>
      <header className="border-b border-zinc-200 dark:border-zinc-800 px-4 py-3 flex items-center justify-between gap-4">
        <h2 className="font-semibold truncate">
          # {channel ? channel.name : <span className="text-zinc-400">…</span>}
        </h2>
        {mode === "view" ? (
          <div className="flex items-center gap-2">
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
            <button
              onClick={startSelecting}
              className="text-sm rounded border border-zinc-300 dark:border-zinc-700 px-3 py-1"
            >
              + Block
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2 text-sm">
            <span className="text-zinc-500">{selected.size} selected</span>
            <button
              onClick={cancelSelecting}
              className="rounded border border-zinc-300 dark:border-zinc-700 px-3 py-1"
            >
              Cancel
            </button>
          </div>
        )}
      </header>

      {mode === "view" && blocks.length > 0 && (
        <details className="border-b border-zinc-200 dark:border-zinc-800 px-4 py-2 text-sm">
          <summary className="cursor-pointer text-zinc-600 dark:text-zinc-400">
            Saved blocks ({blocks.length})
          </summary>
          <ul className="mt-2 space-y-1">
            {blocks.map((b) => (
              <li key={b.id}>
                <Link
                  href={`/c/${channelId}/b/${b.id}`}
                  className="underline text-zinc-700 dark:text-zinc-300"
                >
                  {b.name}
                </Link>
                <span className="text-xs text-zinc-500 ml-2">
                  {new Date(b.created_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}

      <div ref={listRef} className="flex-1 overflow-y-auto px-4 py-3 space-y-1.5">
        {messages.length === 0 ? (
          <p className="text-sm text-zinc-500">No messages yet. Say something.</p>
        ) : (
          messages.map((m) => {
            const isSelected = selected.has(m.id);
            return (
              <div
                key={m.id}
                onClick={mode === "selecting" ? () => toggleMessage(m.id) : undefined}
                className={[
                  "text-sm px-2 py-1 rounded",
                  mode === "selecting" ? "cursor-pointer" : "",
                  isSelected
                    ? "bg-blue-100 dark:bg-blue-950"
                    : mode === "selecting"
                      ? "hover:bg-zinc-100 dark:hover:bg-zinc-900"
                      : "",
                ].join(" ")}
              >
                <span className="text-xs text-zinc-500 mr-2">
                  {new Date(m.created_at).toLocaleTimeString()}
                </span>
                <span className="whitespace-pre-wrap break-words">{m.body}</span>
              </div>
            );
          })
        )}
      </div>

      {mode === "view" ? (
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
      ) : (
        <form
          onSubmit={saveBlock}
          className="border-t border-zinc-200 dark:border-zinc-800 p-3 flex gap-2"
        >
          <input
            autoFocus
            value={blockName}
            onChange={(e) => setBlockName(e.target.value)}
            placeholder="Block name (e.g. q4-research-thread)"
            maxLength={100}
            className="flex-1 rounded border border-zinc-300 dark:border-zinc-700 px-3 py-2 bg-transparent"
          />
          <button
            type="submit"
            disabled={selected.size < 1 || !blockName.trim() || savingBlock}
            className="rounded bg-zinc-900 dark:bg-zinc-100 text-zinc-50 dark:text-zinc-900 px-4 disabled:opacity-50"
          >
            {savingBlock ? "Saving…" : `Save block (${selected.size})`}
          </button>
        </form>
      )}
      {sendError && mode === "view" && (
        <p className="text-xs text-red-600 px-3 pb-2">{sendError}</p>
      )}
      {blockError && mode === "selecting" && (
        <p className="text-xs text-red-600 px-3 pb-2">{blockError}</p>
      )}
    </>
  );
}
