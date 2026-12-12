import { CheckCircle2, Search, X } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { api } from "../api.js";
import {
  Badge,
  Banner,
  Button,
  ButtonLink,
  Card,
  FormField,
  PageHeader,
  Skeleton,
} from "../components";
import { friendlyDate, money } from "../format.js";
import { useLoad } from "../useLoad.js";

const ABSTRACT_MAX = 5000;

// Screen 2. The limit on the picker is a convenience; the server enforces it.
function Fields({ call, researchers, proposal, path, onDone }) {
  const [chosen, setChosen] = useState(proposal?.coinvestigators.map((c) => c.id) ?? []);
  const [abstract, setAbstract] = useState(proposal?.abstract ?? "");
  const [budget, setBudget] = useState(proposal?.requested_budget ?? "");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const full = chosen.length >= call.max_coinvestigators;
  const cap = Number(call.budget_cap);
  const budgetError =
    budget !== "" && Number(budget) > cap
      ? `This is more than the cap of ${money(cap)} for this call.`
      : budget !== "" && Number(budget) <= 0
        ? "Enter an amount above zero."
        : "";
  const byId = Object.fromEntries(researchers.map((r) => [r.id, r]));
  const shown = researchers.filter((r) =>
    `${r.full_name} ${r.department}`.toLowerCase().includes(search.trim().toLowerCase()),
  );

  async function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    try {
      await api(path, { ...values, coinvestigators: chosen });
      onDone(values.title);
    } catch (failure) {
      setError(failure.message);
    }
  }

  const toggle = (id, on) => setChosen(on ? [...chosen, id] : chosen.filter((x) => x !== id));

  return (
    <form className="form" onSubmit={submit}>
      {error && <Banner tone="danger">{error}</Banner>}
      <Card title="The proposal">
        <div className="form__section">
          <FormField label="Title">
            <input
              className="input"
              name="title"
              required
              maxLength={300}
              defaultValue={proposal?.title}
            />
          </FormField>
          <FormField label="Abstract" hint={`${abstract.length} / ${ABSTRACT_MAX} characters`}>
            <textarea
              className="textarea"
              name="abstract"
              required
              maxLength={ABSTRACT_MAX}
              value={abstract}
              onChange={(e) => setAbstract(e.target.value)}
            />
          </FormField>
        </div>
      </Card>
      <Card title="The budget">
        <FormField
          label="Requested budget"
          hint={`In JOD. The cap for this call is ${money(cap)} per proposal.`}
          error={budgetError}
        >
          <input
            className="input amount-input"
            name="requested_budget"
            type="number"
            step="0.01"
            required
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
          />
        </FormField>
      </Card>
      <Card
        title="Co-investigators"
        actions={
          <Badge
            tone={full ? "warn" : "neutral"}
          >{`${chosen.length} of ${call.max_coinvestigators} chosen`}</Badge>
        }
      >
        <div className="stack">
          {chosen.length > 0 && (
            <div className="chips">
              {chosen.map((id) => (
                <Button key={id} size="small" icon={X} onClick={() => toggle(id, false)}>
                  {`Remove ${byId[id]?.full_name ?? id}`}
                </Button>
              ))}
            </div>
          )}
          <div className="search">
            <Search size={16} aria-hidden="true" />
            <input
              className="input"
              type="search"
              aria-label="Search researchers"
              placeholder="Search by name or department"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
            />
          </div>
          <div className="picker" role="group" aria-label="Researchers">
            {shown.length === 0 && (
              <p className="picker__item muted">Nobody matches your search.</p>
            )}
            {shown.map((person) => {
              const blocked = full && !chosen.includes(person.id);
              return (
                <label
                  key={person.id}
                  className={`picker__item${blocked ? " picker__item--disabled" : ""}`}
                >
                  <input
                    type="checkbox"
                    checked={chosen.includes(person.id)}
                    disabled={blocked}
                    onChange={(event) => toggle(person.id, event.target.checked)}
                  />
                  <span>
                    {person.full_name} <span className="muted">({person.department})</span>
                  </span>
                </label>
              );
            })}
          </div>
          {full && (
            <span className="field__hint">
              You have reached the limit of {call.max_coinvestigators}.
            </span>
          )}
        </div>
      </Card>
      <div className="form__actions">
        <Button variant="primary" type="submit">
          {proposal ? "Resubmit" : "Submit proposal"}
        </Button>
        <ButtonLink to="/">Cancel</ButtonLink>
      </div>
    </form>
  );
}

function Done({ title, verb }) {
  return (
    <Card>
      <div className="stack">
        <div className="row">
          <CheckCircle2 size={28} aria-hidden="true" />
          <h2>{title}</h2>
        </div>
        <p>
          Your proposal was {verb}. The Deanship will screen it, and you will receive an e-mail when
          something changes.
        </p>
        <div className="form__actions">
          <ButtonLink variant="primary" to="/proposals">
            Go to my proposals
          </ButtonLink>
          <ButtonLink to="/">Back to the start</ButtonLink>
        </div>
      </div>
    </Card>
  );
}

function Page({ heading, call, researchers, error, proposal, path, verb }) {
  const [done, setDone] = useState(null);
  const crumbs = [{ label: "Home", to: "/" }, { label: heading }];
  return (
    <>
      <PageHeader
        title={done ? `Proposal ${verb}` : heading}
        crumbs={crumbs}
        subtitle={
          call && !done ? `${call.title}, deadline ${friendlyDate(call.deadline)}` : undefined
        }
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!error && !(call && researchers) && <Skeleton lines={6} />}
      {proposal?.return_reason && !done && (
        <Banner tone="warn" title="Returned by the Deanship">
          <span>{proposal.return_reason}</span>
        </Banner>
      )}
      {done && <Done title={done} verb={verb} />}
      {!done && call && researchers && (
        <Fields
          call={call}
          researchers={researchers}
          proposal={proposal}
          path={path}
          onDone={setDone}
        />
      )}
    </>
  );
}

export function NewProposal() {
  const { callId } = useParams();
  const [call, callError] = useLoad(`calls/${callId}`);
  const [researchers, listError] = useLoad("researchers");
  return (
    <Page
      heading="Submit a proposal"
      verb="submitted"
      call={call}
      researchers={researchers}
      error={callError || listError}
      path={`calls/${callId}/proposals`}
    />
  );
}

function Resubmit({ proposal }) {
  const [call, callError] = useLoad(`calls/${proposal.call}`);
  const [researchers, listError] = useLoad("researchers");
  return (
    <Page
      heading="Resubmit a proposal"
      verb="resubmitted"
      call={call}
      researchers={researchers}
      error={callError || listError}
      proposal={proposal}
      path={`proposals/${proposal.id}/resubmit`}
    />
  );
}

export function EditProposal() {
  const { id } = useParams();
  const [proposal, error] = useLoad(`proposals/${id}`);

  if (error) return <Banner tone="danger">{error}</Banner>;
  return proposal ? <Resubmit proposal={proposal} /> : <Skeleton lines={6} />;
}
