import { Check, Search, Undo2, Users } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { api } from "../api.js";
import {
  Banner,
  Button,
  ButtonLink,
  Card,
  EmptyState,
  FormField,
  PageHeader,
  Skeleton,
  StateBadge,
  useToast,
} from "../components";
import { STATES, money } from "../format.js";
import { useLoad } from "../useLoad.js";
import { DownloadLink } from "./Attachment.jsx";
import Report from "./Report.jsx";
import Reviewers from "./Reviewers.jsx";

function Screening({ proposal, onDone }) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const toast = useToast();

  async function act(action, body, done) {
    try {
      await api(`proposals/${proposal.id}/${action}`, body);
      toast(done);
      onDone();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <div className="stack">
      <Button
        variant="primary"
        icon={Check}
        onClick={() => act("accept", {}, "Proposal accepted for review.")}
      >
        Accept
      </Button>
      <FormField label="Reason for returning" hint="The PI reads this and can resubmit.">
        <textarea
          className="textarea"
          value={reason}
          maxLength={2000}
          onChange={(e) => setReason(e.target.value)}
        />
      </FormField>
      <div>
        <Button
          icon={Undo2}
          onClick={() => act("return", { reason }, "Proposal returned to the PI.")}
        >
          Return to the PI
        </Button>
      </div>
      {error && <Banner tone="danger">{error}</Banner>}
    </div>
  );
}

function ProposalCard({ proposal: p, me, onChange }) {
  const [open, setOpen] = useState(false);

  return (
    <article className="proposal stack">
      <div className="split">
        <div className="stack">
          <div className="row">
            <h2>{p.title}</h2>
            <StateBadge state={p.state} />
          </div>
          <dl className="facts">
            <dt>PI</dt>
            <dd>
              {p.pi.full_name} <span className="muted">({p.pi.department})</span>
            </dd>
            <dt>Requested</dt>
            <dd className="num">{money(p.requested_budget)}</dd>
            {p.coinvestigators.length > 0 && (
              <>
                <dt>Co-investigators</dt>
                <dd>{p.coinvestigators.map((c) => c.full_name).join(", ")}</dd>
              </>
            )}
          </dl>
          <p>{p.abstract}</p>
          {p.has_attachment && <DownloadLink proposalId={p.id} />}
        </div>
        <div className="proposal__actions stack">
          {me.role === "officer" && p.state === "submitted" && (
            <Screening proposal={p} onDone={onChange} />
          )}
          {me.role === "officer" && p.state === "under_review" && (
            <div>
              <Button aria-expanded={open} icon={Users} onClick={() => setOpen(!open)}>
                Reviewers
              </Button>
            </div>
          )}
          {!(me.role === "officer" && (p.state === "submitted" || p.state === "under_review")) && (
            <p className="muted">No action needed at this stage.</p>
          )}
        </div>
      </div>
      {open && <Reviewers proposal={p} />}
    </article>
  );
}

export default function CallProposals({ me }) {
  const { callId } = useParams();
  const [call, callError] = useLoad(`calls/${callId}`);
  const [proposals, listError, reload] = useLoad(`calls/${callId}/proposals`);
  const [search, setSearch] = useState("");
  const [state, setState] = useState("");
  const error = callError || listError;
  const needle = search.trim().toLowerCase();
  const shown = proposals?.filter(
    (p) =>
      (!state || p.state === state) &&
      `${p.title} ${p.pi.full_name} ${p.pi.department}`.toLowerCase().includes(needle),
  );

  return (
    <>
      <PageHeader
        title={call?.title ?? "Proposals"}
        crumbs={[{ label: "Calls", to: "/" }, { label: call?.title ?? "Call" }]}
        actions={
          me.role === "dean" && (
            <ButtonLink variant="primary" to={`/calls/${callId}/decision`}>
              Decide this call
            </ButtonLink>
          )
        }
      />
      {error && <Banner tone="danger">{error}</Banner>}
      <Report callId={callId} />
      {!proposals && !error && <Skeleton lines={6} />}
      {proposals?.length === 0 && (
        <Card>
          <EmptyState title="No proposals yet">
            Proposals appear here as soon as researchers submit them.
          </EmptyState>
        </Card>
      )}
      {proposals?.length > 0 && (
        <div className="row">
          <div className="search">
            <Search size={16} aria-hidden="true" />
            <input
              className="input"
              type="search"
              aria-label="Search proposals"
              placeholder="Search by title, PI or department"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="select amount-input"
            aria-label="Show proposals"
            value={state}
            onChange={(e) => setState(e.target.value)}
          >
            <option value="">All states</option>
            {Object.entries(STATES).map(([key, { label }]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </div>
      )}
      {shown?.length === 0 && proposals.length > 0 && (
        <Card>
          <EmptyState title="Nothing matches">Try another search or choose all states.</EmptyState>
        </Card>
      )}
      {shown?.map((p) => (
        <ProposalCard key={p.id} proposal={p} me={me} onChange={reload} />
      ))}
    </>
  );
}
