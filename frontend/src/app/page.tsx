"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    router.replace(user ? "/c" : "/login");
  }, [user, loading, router]);

  return (
    <div className="flex-1 flex items-center justify-center text-zinc-500">
      Loading…
    </div>
  );
}
