import { GraduationCap } from "lucide-react";
import { useEffect, useState } from "react";
import { Route, Routes } from "react-router";

import { getMe } from "./api.js";
import { AppShell, Banner, ButtonLink, EmptyState, Skeleton } from "./components";
import CallProposals from "./pages/CallProposals.jsx";
import Departments from "./pages/Departments.jsx";
import Calls from "./pages/Calls.jsx";
import Decision from "./pages/Decision.jsx";
import Home from "./pages/Home.jsx";
import MyProposals from "./pages/MyProposals.jsx";
import PiReviews from "./pages/PiReviews.jsx";
import { EditProposal, NewProposal } from "./pages/ProposalForm.jsx";
import { MyReviews, ReviewForm } from "./pages/Reviews.jsx";

function SignIn() {
  return (
    <main className="login">
      <div className="login__card">
        <span className="sidebar__mark">
          <GraduationCap size={20} aria-hidden="true" />
        </span>
        <h1>GrantGate</h1>
        <p className="muted">
          Internal research grants, from proposal to award. Sign in with your university account.
        </p>
        {window.location.search.includes("login=failed") && (
          <Banner tone="danger">
            Sign-in failed. Your account may not be registered in GrantGate.
          </Banner>
        )}
        <a className="btn btn--primary" href="/oidc/authenticate/">
          Sign in
        </a>
      </div>
    </main>
  );
}

export default function App() {
  const [me, setMe] = useState(undefined); // undefined while loading
  const [error, setError] = useState(false);

  useEffect(() => {
    getMe().then(setMe, () => setError(true));
  }, []);

  if (error) {
    return (
      <main className="login">
        <div className="login__card">
          <Banner tone="danger">The server could not be reached. Reload to try again.</Banner>
        </div>
      </main>
    );
  }
  if (me === undefined) {
    return (
      <main className="login">
        <div className="login__card">
          <Skeleton lines={3} />
        </div>
      </main>
    );
  }
  if (me === null) return <SignIn />;

  return (
    <AppShell me={me}>
      <Routes>
        <Route path="/" element={me.role === "researcher" ? <Home me={me} /> : <Calls me={me} />} />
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
        <Route
          path="*"
          element={
            <EmptyState
              title="Page not found"
              action={
                <ButtonLink variant="primary" to="/">
                  Back to the start
                </ButtonLink>
              }
            >
              This page does not exist, or your role cannot open it.
            </EmptyState>
          }
        />
      </Routes>
    </AppShell>
  );
}
