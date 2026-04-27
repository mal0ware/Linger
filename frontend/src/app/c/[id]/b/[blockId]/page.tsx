"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  ApiError,
  blocksApi,
  type BlockWithMessages,
  type ShareCreated,
} from "@/lib/api";

export default function BlockPage({
  params,
}: {
  params: Promise<{ id: string; blockId: string }>;
}) {
  const { id, blockId } = use(params);
  return <BlockView key={blockId} channelId={id} blockId={blockId} />;
}

function BlockView({
  channelId,
  blockId,
}: {
  channelId: string;
  blockId: string;
}) {
  const [block, setBlock] = useState<BlockWithMessages | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [share, setShare] = useState<ShareCreated | null>(null);
  const [shareError, setShareError] = useState<string | null>(null);
  const [creatingShare, setCreatingShare] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    blocksApi
      .get(blockId)
      .then(setBlock)
      .catch((err) =>
        setError(err instanceof ApiError ? err.detail : "failed to load block"),
      );
  }, [blockId]);

  async function createShare() {
    setCreatingShare(true);
    setShareError(null);
    try {
      const s = await blocksApi.createShare(blockId, 30);
      setShare(s);
    } catch (err) {
      setShareError(err instanceof ApiError ? err.detail : "share failed");
    } finally {
      setCreatingShare(false);
    }
  }

  function shareUrl(token: string): string {
    if (typeof window === "undefined") return `/share/${token}`;
    return `${window.location.origin}/share/${token}`;
  }

  async function copyLink(url: string) {
    await navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  if (error) {
    return (
      <div className="flex-1 flex items-center justify-center text-red-600">
        {error}
      </div>
    );
  }
  if (!block) {
    return (
      <div className="flex-1 flex items-center justify-center text-zinc-500">
        Loading…
      </div>
    );
  }

  return (
    <>
      <header className="border-b border-zinc-200 dark:border-zinc-800 px-4 py-3 flex items-center justify-between gap-4">
        <div className="min-w-0">
          <Link
            href={`/c/${channelId}`}
            className="text-xs text-zinc-500 underline"
          >
            ← back to channel
          </Link>
          <h2 className="font-semibold truncate">{block.name}</h2>
          <p className="text-xs text-zinc-500">
            {block.messages.length} message{block.messages.length === 1 ? "" : "s"}
          </p>
        </div>
        <button
          onClick={createShare}
          disabled={creatingShare}
          className="text-sm rounded border border-zinc-300 dark:border-zinc-700 px-3 py-1 disabled:opacity-50"
        >
          {creatingShare ? "Creating link…" : "Share"}
        </button>
      </header>

      {share && (
        <div className="border-b border-zinc-200 dark:border-zinc-800 px-4 py-3 text-sm space-y-2 bg-zinc-50 dark:bg-zinc-900">
          <p className="text-xs text-zinc-600 dark:text-zinc-400">
            Anyone with this link can view this block. Expires{" "}
            {new Date(share.expires_at).toLocaleString()}.
          </p>
          <div className="flex gap-2">
            <input
              readOnly
              value={shareUrl(share.token)}
              onClick={(e) => e.currentTarget.select()}
              className="flex-1 font-mono text-xs rounded border border-zinc-300 dark:border-zinc-700 px-2 py-1 bg-transparent"
            />
            <button
              onClick={() => copyLink(shareUrl(share.token))}
              className="text-sm rounded bg-zinc-900 dark:bg-zinc-100 text-zinc-50 dark:text-zinc-900 px-3"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>
      )}
      {shareError && (
        <p className="text-xs text-red-600 px-4 pt-2">{shareError}</p>
      )}

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-1.5">
        {block.messages.length === 0 ? (
          <p className="text-sm text-zinc-500">
            This block contains no messages (boundary messages may have been removed).
          </p>
        ) : (
          block.messages.map((m) => (
            <div key={m.id} className="text-sm">
              <span className="text-xs text-zinc-500 mr-2">
                {new Date(m.created_at).toLocaleString()}
              </span>
              <span className="whitespace-pre-wrap break-words">{m.body}</span>
            </div>
          ))
        )}
      </div>
    </>
  );
}
