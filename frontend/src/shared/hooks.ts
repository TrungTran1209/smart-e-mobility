import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorMessage } from "./api";
export function useResource<T>(path: string | null, revision = 0) {
  const [state, setState] = useState<{ data: T | null; loading: boolean; error: string }>({
    data: null,
    loading: true,
    error: "",
  });
  const [nonce, setNonce] = useState(0);
  const previousPath = useRef<string | null>(null);
  useEffect(() => {
    let live = true;
    if (!path) {
      setState({ data: null, loading: false, error: "" });
      return;
    }
    const changed = previousPath.current !== path;
    previousPath.current = path;
    setState((old) =>
      changed
        ? { data: null, loading: true, error: "" }
        : { ...old, loading: old.data === null, error: "" },
    );
    api<T>(path)
      .then((data) => {
        if (live) setState({ data, loading: false, error: "" });
      })
      .catch((error) => {
        if (live) setState({ data: null, loading: false, error: errorMessage(error) });
      });
    return () => {
      live = false;
    };
  }, [path, revision, nonce]);
  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, reload };
}
export type Notify = (message: string, tone?: "success" | "error") => void;
export type Action = <T>(work: () => Promise<T>, success?: string) => Promise<T | undefined>;
export function useAction(notify: Notify, refresh: () => void) {
  const [busy, setBusy] = useState(false);
  const run: Action = async (work, success) => {
    setBusy(true);
    try {
      const value = await work();
      refresh();
      if (success) notify(success);
      return value;
    } catch (error) {
      notify(errorMessage(error), "error");
      return undefined;
    } finally {
      setBusy(false);
    }
  };
  return { busy, run };
}
