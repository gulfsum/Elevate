"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Loading } from "@/components/ui";

// Sessions now live in the Program tab. Old links land there.
export default function OldToday() {
  const router = useRouter();
  useEffect(() => { router.replace("/programmes"); }, [router]);
  return <Loading />;
}
