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

// GET `calls/<id>/<suffix>` for each call; returns { [id]: data } and never fails (a missing entry means "no data").
export function useEach(calls, suffix) {
  const [state, setState] = useState({});
  useEffect(() => {
    if (!calls) return;
    let live = true;
    Promise.all(
      calls.map((call) =>
        api(`calls/${call.id}/${suffix}`).then(
          (data) => [call.id, data],
          () => [call.id, null],
        ),
      ),
    ).then((pairs) => live && setState(Object.fromEntries(pairs)));
    return () => {
      live = false;
    };
  }, [calls, suffix]);
  return state;
}
