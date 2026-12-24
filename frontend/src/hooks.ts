import { useCallback, useEffect, useState } from "react";
import { api, errorMessage } from "./api";

export function useLoad<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState<boolean>(Boolean(path));
  const [error, setError] = useState<string>("");
  const reload = useCallback(async (silent = false) => {
    if (!path) { setLoading(false); return; }
    if (!silent) setLoading(true);
    setError("");
    try {
      const res = await api.get<T>(path);
      setData(res);
    } catch (e) { setError(errorMessage(e).message); }
    finally { setLoading(false); }
  }, [path]);
  useEffect(() => { reload(); }, [reload]);
  return { data, loading, error, reload };
}
