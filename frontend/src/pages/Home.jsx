import { Link } from "react-router";

import {
  Badge,
  Banner,
  ButtonLink,
  Card,
  EmptyState,
  PageHeader,
  Skeleton,
  StateBadge,
  Table,
} from "../components";
import { daysLeft, friendlyDate, money, plainDate } from "../format.js";
import { useLoad } from "../useLoad.js";

// The researcher's start page: reviews to do, own proposals and the calls open for submission.
export default function Home({ me }) {
  const [calls, callsError] = useLoad("calls");
  const [proposals, proposalsError] = useLoad("proposals");
  const [tasks, tasksError] = useLoad("assignments?mine=1");
  const error = callsError || proposalsError || tasksError;

  const todo = tasks?.filter((t) => t.status === "assigned" || t.status === "overdue");
  todo?.sort((a, b) => a.due_date.localeCompare(b.due_date));
  const team = proposals?.filter((p) => p.is_mine || p.is_coinvestigator);

  return (
    <>
      <PageHeader
        title={`Welcome, ${me.full_name}`}
        subtitle="Your reviews, your proposals and the calls open for submission."
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!(calls && proposals && tasks) && !error && <Skeleton lines={6} />}
      {todo && (
        <Card title="Reviews to do" actions={<Link to="/reviews">All reviews</Link>}>
          {todo.length === 0 ? (
            <p className="muted">You have no reviews waiting.</p>
          ) : (
            <ul className="list">
              {todo.map((t) => (
                <li className="list-item" key={t.id}>
                  <Link to={`/reviews/${t.id}`}>{t.proposal_title}</Link>
                  <span className="row">
                    <span className="muted">Due {friendlyDate(t.due_date)}</span>
                    {daysLeft(t.due_date) < 0 && <Badge tone="warn">Overdue</Badge>}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
      {team && (
        <Card title="Your proposals" actions={<Link to="/proposals">All proposals</Link>}>
          {team.length === 0 ? (
            <p className="muted">
              You have not submitted a proposal yet. Choose an open call below.
            </p>
          ) : (
            <ul className="list">
              {team.map((p) => (
                <li className="list-item" key={p.id}>
                  <span>
                    {p.title}
                    <span className="muted small"> · {p.call_title}</span>
                  </span>
                  <span className="row">
                    {p.awarded_amount && <span className="num">{money(p.awarded_amount)}</span>}
                    <StateBadge state={p.state} />
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
      {calls && (
        <Card flush title="Calls">
          {calls.length === 0 ? (
            <EmptyState title="No calls yet">
              A call will appear here as soon as the Deanship opens one.
            </EmptyState>
          ) : (
            <Table caption="Calls" hideCaption>
              <thead>
                <tr>
                  <th scope="col">Title</th>
                  <th scope="col">Deadline</th>
                  <th scope="col" className="right">
                    Cap
                  </th>
                  <th scope="col">Status</th>
                  <th scope="col">Action</th>
                </tr>
              </thead>
              <tbody>
                {calls.map((call) => (
                  <tr key={call.id}>
                    <td>{call.title}</td>
                    <td>{call.is_open ? friendlyDate(call.deadline) : plainDate(call.deadline)}</td>
                    <td className="right">{money(call.budget_cap)}</td>
                    <td>
                      {call.decided ? (
                        <Badge tone="navy">Decided</Badge>
                      ) : call.is_open ? (
                        <Badge tone="success">Open</Badge>
                      ) : (
                        <Badge>Closed</Badge>
                      )}
                    </td>
                    <td>
                      {call.is_open && (
                        <ButtonLink size="small" variant="primary" to={`/calls/${call.id}/submit`}>
                          Submit a proposal
                        </ButtonLink>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card>
      )}
    </>
  );
}
