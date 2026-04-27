"use client";

import { use, useEffect, useState } from "react";
import { ApiError, viewSharedBlock, type BlockWithMessages } from "@/lib/api";

export default function SharePage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = use(params);
  return <SharedView key={token} token={token} />;
}

function SharedView({ token }: { token: string }) {
  const [block, setBlock] = useState<BlockWithMessages | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    viewSharedBlock(token)
      .then(setBlock)
      .catch((err) =>
        setError(err instanceof ApiError ? err.detail : "failed to load"),
      );
  }, [token]);

  if (error) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-2 p-6 text-center">
        <p className="text-red-600 font-medium">Couldn&apos;t load this share.</p>
        <p className="text-sm text-zinc-500">{error}</p>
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
    <main className="flex-1 max-w-3xl w-full mx-auto px-4 py-8">
      <header className="border-b border-zinc-200 dark:border-zinc-800 pb-4 mb-4">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          Linger · shared block
        </p>
        <h1 className="text-2xl font-semibold mt-1">{block.name}</h1>
        <p className="text-sm text-zinc-500 mt-1">
          {block.messages.length} message{block.messages.length === 1 ? "" : "s"}
        </p>
      </header>

      <div className="space-y-2">
        {block.messages.length === 0 ? (
          <p className="text-sm text-zinc-500">No messages in this block.</p>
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
    </main>
  );
}
