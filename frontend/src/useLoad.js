import { useCallback, useEffect, useState } from "react";

import { api } from "./api.js";

// GET an API path; returns [data, errorMessage, reload].
export function useLoad(path) {
  const [state, setState] = useState({});
  const reload = useCallback(
    () =>
      api(path).then(
        (data) => setState({ path, data }),
        (error) => setState({ path, error: error.message }),
      ),
    [path],
  );
  useEffect(() => {
    reload();
  }, [reload]);
  const current = state.path === path ? state : {};
  return [current.data, current.error, reload];
}
