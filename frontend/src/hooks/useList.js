import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";

/**
 * Loads a paginated DRF list endpoint. `params` drives the query string; when it
 * changes the list reloads. Returns the rows, total count and reload helper.
 */
export function useList(path, params = {}) {
  const [rows, setRows] = useState([]);
  const [count, setCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);

  const key = JSON.stringify(params);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .list(path, JSON.parse(key))
      .then((data) => {
        if (!active) return;
        setRows(data.results ?? data);
        setCount(data.count ?? (data.results ?? data).length);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [path, key, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { rows, count, loading, error, reload };
}
