import { useEffect, useState } from "react";
import { Link, Route, Routes } from "react-router";

import { csrfToken, getMe } from "./api.js";
import CallProposals from "./pages/CallProposals.jsx";
import Departments from "./pages/Departments.jsx";
import Calls from "./pages/Calls.jsx";
import Decision from "./pages/Decision.jsx";
import MyProposals from "./pages/MyProposals.jsx";
import PiReviews from "./pages/PiReviews.jsx";
import { EditProposal, NewProposal } from "./pages/ProposalForm.jsx";
import { MyReviews, ReviewForm } from "./pages/Reviews.jsx";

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
        <nav>
          <Link to="/">Calls</Link>
          {me.role === "researcher" && (
            <>
              <Link to="/proposals">My proposals</Link>
              <Link to="/reviews">My reviews</Link>
            </>
          )}
          {me.role === "admin" && <Link to="/departments">Departments</Link>}
        </nav>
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
          {me.role === "admin" && <Route path="/departments" element={<Departments />} />}
          {me.role === "dean" && <Route path="/calls/:callId/decision" element={<Decision />} />}
          {(me.role === "officer" || me.role === "dean") && (
            <Route path="/calls/:callId" element={<CallProposals me={me} />} />
          )}
          {me.role === "researcher" && (
            <>
              <Route path="/proposals" element={<MyProposals />} />
              <Route path="/calls/:callId/submit" element={<NewProposal />} />
              <Route path="/proposals/:id/edit" element={<EditProposal />} />
              <Route path="/proposals/:id/reviews" element={<PiReviews />} />
              <Route path="/reviews" element={<MyReviews />} />
              <Route path="/reviews/:id" element={<ReviewForm />} />
            </>
          )}
          <Route path="*" element={<h1>Page not found</h1>} />
        </Routes>
      </main>
    </>
  );
}
