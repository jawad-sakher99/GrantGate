import { Search } from "lucide-react";
import { useState } from "react";

import { api } from "../api.js";
import { Badge, Banner, Button, ProgressBar, Skeleton, Table, useToast } from "../components";
import { friendlyDate } from "../format.js";
import { useLoad } from "../useLoad.js";

// Screen 3. Greying out is only a hint; the server rejects ineligible reviewers.
export default function Reviewers({ proposal }) {
  const [data, loadError, reload] = useLoad(`proposals/${proposal.id}/candidates`);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const toast = useToast();

  async function act(path, body, done) {
    try {
      await api(path, body);
      setError("");
      toast(done);
      reload();
    } catch (failure) {
      setError(failure.message);
    }
  }

  if (!data) return loadError ? <Banner tone="danger">{loadError}</Banner> : <Skeleton lines={4} />;
  const active = data.assignments.filter((a) => a.status !== "cancelled");
  const needle = search.trim().toLowerCase();
  const shown = data.candidates
    .filter((c) => `${c.full_name} ${c.department}`.toLowerCase().includes(needle))
    .sort((a, b) => Number(b.eligible) - Number(a.eligible));

  return (
    <div className="stack">
      <div className="stack stack--tight">
        <span className="field__label">
          Reviewers: {active.length} of {data.reviewers_per_proposal} assigned
        </span>
        <ProgressBar
          value={active.length}
          max={data.reviewers_per_proposal}
          label={`Reviewers assigned to ${proposal.title}`}
        />
      </div>
      {error && <Banner tone="danger">{error}</Banner>}
      {data.assignments.length > 0 && (
        <ul className="list">
          {data.assignments.map((a) => (
            <li className="list-item" key={a.id}>
              <span>
                {a.reviewer} <span className="muted">· due {friendlyDate(a.due_date)}</span>
              </span>
              <span className="row">
                <Badge
                  tone={
                    a.status === "overdue" ? "warn" : a.status === "submitted" ? "success" : "info"
                  }
                >
                  {a.status}
                </Badge>
                {a.status === "overdue" && (
                  <Button
                    size="small"
                    onClick={() => act(`assignments/${a.id}/cancel`, {}, "Reviewer removed.")}
                  >
                    Remove {a.reviewer} so another can be assigned
                  </Button>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
      <div className="search">
        <Search size={16} aria-hidden="true" />
        <input
          className="input"
          type="search"
          aria-label="Search reviewers"
          placeholder="Search by name or department"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>
      <Table scroll caption={`Candidate reviewers for ${proposal.title}`}>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Department</th>
            <th scope="col">Load</th>
            <th scope="col">Action</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((c) => (
            <tr key={c.id} className={c.eligible ? undefined : "row--excluded"}>
              <td>{c.full_name}</td>
              <td>{c.department}</td>
              <td>
                <div className="meter">
                  <ProgressBar
                    value={c.load}
                    max={data.load_limit}
                    label={`${c.full_name} holds ${c.load} of ${data.load_limit}`}
                  />
                  <span className="small num">
                    {c.load} of {data.load_limit}
                  </span>
                </div>
              </td>
              <td>
                {c.eligible ? (
                  <Button
                    size="small"
                    variant="primary"
                    onClick={() =>
                      act(
                        `proposals/${proposal.id}/assignments`,
                        { reviewer: c.id },
                        `${c.full_name} assigned.`,
                      )
                    }
                  >
                    Assign {c.full_name}
                  </Button>
                ) : (
                  <Badge tone="danger">{c.reason}</Badge>
                )}
              </td>
            </tr>
          ))}
          {shown.length === 0 && (
            <tr>
              <td colSpan={4} className="muted">
                Nobody matches your search.
              </td>
            </tr>
          )}
        </tbody>
      </Table>
    </div>
  );
}
