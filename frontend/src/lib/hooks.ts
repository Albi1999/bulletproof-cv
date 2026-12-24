import { useCallback, useEffect, useRef, useState } from "react";

const message = (err: unknown) => (err instanceof Error ? err.message : String(err));

/** Load data once, again whenever `key` changes, and on demand. */
export function useResource<T>(load: () => Promise<T>, key = "") {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<string>();
  const loadRef = useRef(load);
  loadRef.current = load;

  const refresh = useCallback(async () => {
    try {
      setData(await loadRef.current());
      setError(undefined);
    } catch (err) {
      setError(message(err));
    }
  }, []);

  useEffect(() => {
    setData(undefined);
    void refresh();
  }, [refresh, key]);

  return { data, error, refresh, setData };
}

/** Run one user action at a time, keeping track of progress and errors. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true);
    setError(undefined);
    try {
      await action();
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, error, run };
}
