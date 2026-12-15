"use client";
import { useCallback, useEffect, useState } from "react";
import { ApiError, get } from "./api";
import { useLocale } from "./i18n";

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(!!path);
  const locale = useLocale(); // fetch again when the language changes, so server-written text follows it
  const load = useCallback(async (): Promise<T | null> => {
    if (!path) return null;
    setLoading(true);
    try {
      const d = await get<T>(path);
      setData(d);
      setError(null);
      return d;
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, "Network error"));
      return null;
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, locale]);
  useEffect(() => {
    load();
  }, [load]);
  return { data, error, loading, reload: load, setData };
}
