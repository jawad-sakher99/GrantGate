import { useEffect, useState } from "react";
import { Route, Routes } from "react-router";

import { csrfToken, getMe } from "./api.js";
import Calls from "./pages/Calls.jsx";

export default function App() {
  const [me, setMe] = useState(undefined); // undefined while loading
  const [error, setError] = useState(false);

  useEffect(() => {
    getMe().then(setMe, () => setError(true));
  }, []);

  if (error) return <p role="alert">The server could not be reached. Reload to try again.</p>;
  if (me === undefined) return <p>Loading…</p>;
  if (me === null) {
    return (
      <main>
        <h1>GrantGate</h1>
        {window.location.search.includes("login=failed") && (
          <p role="alert">Sign-in failed. Your account may not be registered in GrantGate.</p>
        )}
        <a href="/oidc/authenticate/">Sign in</a>
      </main>
    );
  }
  return (
    <>
      <header>
        <strong>GrantGate</strong>
        <span>
          {me.full_name} · {me.role}
          {me.department && ` · ${me.department.name}`}
        </span>
        <form method="post" action="/oidc/logout/">
          <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken()} />
          <button type="submit">Sign out</button>
        </form>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Calls me={me} />} />
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </>
  );
}
