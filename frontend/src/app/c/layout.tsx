"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ApiError, channelsApi, type Channel } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function ChannelsLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const params = useParams<{ id?: string }>();
  const { user, loading, logout } = useAuth();
  const [channels, setChannels] = useState<Channel[]>([]);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace("/login");
      return;
    }
    channelsApi.list().then(setChannels).catch(() => setChannels([]));
  }, [user, loading, router]);

  async function createChannel(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    try {
      const ch = await channelsApi.create(newName);
      setChannels((prev) => [...prev, ch]);
      setNewName("");
      setCreating(false);
      router.push(`/c/${ch.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "create failed");
    }
  }

  if (loading || !user) {
    return (
      <div className="flex-1 flex items-center justify-center text-zinc-500">
        Loading…
      </div>
    );
  }

  return (
    <div className="flex-1 grid grid-cols-[260px_1fr] min-h-0">
      <aside className="border-r border-zinc-200 dark:border-zinc-800 flex flex-col min-h-0">
        <div className="p-3 border-b border-zinc-200 dark:border-zinc-800 text-sm">
          <div className="font-medium">{user.display_name}</div>
          <div className="text-xs text-zinc-500 truncate">{user.email}</div>
          <button
            onClick={() => {
              logout();
              router.replace("/login");
            }}
            className="mt-2 text-xs underline text-zinc-600 dark:text-zinc-400"
          >
            Sign out
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
          {channels.map((ch) => (
            <Link
              key={ch.id}
              href={`/c/${ch.id}`}
              className={`block rounded px-2 py-1.5 text-sm ${
                params?.id === ch.id
                  ? "bg-zinc-200 dark:bg-zinc-800"
                  : "hover:bg-zinc-100 dark:hover:bg-zinc-900"
              }`}
            >
              # {ch.name}
            </Link>
          ))}
          {channels.length === 0 && (
            <p className="text-xs text-zinc-500 px-2 py-2">
              No channels yet. Create the first one.
            </p>
          )}
        </nav>

        <div className="p-2 border-t border-zinc-200 dark:border-zinc-800">
          {creating ? (
            <form onSubmit={createChannel} className="space-y-2">
              <input
                autoFocus
                placeholder="channel-name"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                className="w-full rounded border border-zinc-300 dark:border-zinc-700 px-2 py-1 text-sm bg-transparent"
              />
              {error && <p className="text-xs text-red-600">{error}</p>}
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 rounded bg-zinc-900 dark:bg-zinc-100 text-zinc-50 dark:text-zinc-900 text-sm py-1"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCreating(false);
                    setError(null);
                    setNewName("");
                  }}
                  className="flex-1 rounded border border-zinc-300 dark:border-zinc-700 text-sm py-1"
                >
                  Cancel
                </button>
              </div>
            </form>
          ) : (
            <button
              onClick={() => setCreating(true)}
              className="w-full text-sm rounded border border-zinc-300 dark:border-zinc-700 py-1.5 hover:bg-zinc-100 dark:hover:bg-zinc-900"
            >
              + New channel
            </button>
          )}
        </div>
      </aside>

      <section className="min-h-0 flex flex-col">{children}</section>
    </div>
  );
}
