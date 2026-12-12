import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api } from "../api.js";
import {
  Badge,
  Banner,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  FormField,
  PageHeader,
  ScoreInput,
  Skeleton,
  useToast,
} from "../components";
import { daysLeft, friendlyDate, money, plainDate, relativeDays } from "../format.js";
import { useLoad } from "../useLoad.js";
import { DownloadLink } from "./Attachment.jsx";

const MIN_COMMENT = 50; // the server enforces it; this only guides the writer

function TaskItem({ task }) {
  const days = daysLeft(task.due_date);
  return (
    <li className="list-item">
      <Link to={`/reviews/${task.id}`}>{task.proposal_title}</Link>
      <span className="row">
        <span className="muted">Due {friendlyDate(task.due_date)}</span>
        {task.status === "assigned" && days < 0 && <Badge tone="warn">Overdue</Badge>}
        {task.status === "overdue" && <Badge tone="warn">Overdue</Badge>}
        {task.status === "submitted" && <Badge tone="success">Submitted</Badge>}
        {task.status === "assigned" && days >= 0 && <Badge tone="info">To do</Badge>}
        {!["assigned", "overdue", "submitted"].includes(task.status) && (
          <Badge>{task.status}</Badge>
        )}
      </span>
    </li>
  );
}

export function MyReviews() {
  const [tasks, error] = useLoad("assignments?mine=1");
  const todo = tasks?.filter((t) => t.status === "assigned" || t.status === "overdue") ?? [];
  const done = tasks?.filter((t) => t.status !== "assigned" && t.status !== "overdue") ?? [];

  return (
    <>
      <PageHeader
        title="My reviews"
        crumbs={[{ label: "Home", to: "/" }, { label: "My reviews" }]}
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!tasks && !error && <Skeleton lines={4} />}
      {tasks?.length === 0 && (
        <Card>
          <EmptyState title="No reviews assigned to you">
            When the Deanship asks you to review a proposal, it will appear here with its due date.
          </EmptyState>
        </Card>
      )}
      {todo.length > 0 && (
        <Card title="To do">
          <ul className="list">
            {todo.map((t) => (
              <TaskItem key={t.id} task={t} />
            ))}
          </ul>
        </Card>
      )}
      {done.length > 0 && (
        <Card title="Finished">
          <ul className="list">
            {done.map((t) => (
              <TaskItem key={t.id} task={t} />
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}

const SCORES = [
  ["merit", "Merit"],
  ["feasibility", "Feasibility"],
  ["impact", "Impact"],
];

// Screen 4.
function Fields({ task }) {
  const navigate = useNavigate();
  const toast = useToast();
  const [comment, setComment] = useState(task.comment);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [pending, setPending] = useState(null); // the values waiting for confirmation
  // The server refuses a late review (AC-07.4); the screen only says so early.
  const late =
    task.status === "overdue" || (task.status === "assigned" && daysLeft(task.due_date) < 0);
  const open = task.status === "assigned" && !late;
  const length = comment.trim().length;

  function review(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    const found = {};
    for (const [name, label] of SCORES)
      if (!values[name]) found[name] = `Choose a ${label.toLowerCase()} score from 1 to 10.`;
    if (length < MIN_COMMENT)
      found.comment = `Write at least ${MIN_COMMENT} characters; you have ${length}.`;
    setErrors(found);
    if (Object.keys(found).length === 0) setPending(values);
  }

  async function send() {
    try {
      await api(`assignments/${task.id}/review`, pending, "PUT");
      toast("Review submitted. Thank you.");
      navigate("/reviews");
    } catch (failure) {
      setError(failure.message);
      setPending(null);
    }
  }

  return (
    <form className="form" onSubmit={review} noValidate>
      {error && <Banner tone="danger">{error}</Banner>}
      {SCORES.map(([name, label]) => (
        <ScoreInput
          key={name}
          name={name}
          label={`${label} (1 to 10)`}
          value={task[name]}
          disabled={!open}
          error={errors[name]}
        />
      ))}
      <FormField
        label="Comment"
        error={errors.comment}
        hint={
          <span
            className={length >= MIN_COMMENT ? "counter counter--ok" : "counter"}
            id="comment-count"
          >
            {length} / {MIN_COMMENT} characters minimum
          </span>
        }
      >
        <textarea
          className="textarea"
          name="comment"
          rows="6"
          maxLength={5000}
          disabled={!open}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
        />
      </FormField>
      {late && (
        <Banner tone="warn" title="The due date has passed">
          <span>
            This review was due on {plainDate(task.due_date)}, so it can no longer be submitted.
            Contact the Deanship if you still need to send it.
          </span>
        </Banner>
      )}
      {!late && !open && <Banner>This review is {task.status}.</Banner>}
      {(open || late) && (
        <div className="form__actions">
          <Button variant="primary" type="submit" disabled={late}>
            Submit review
          </Button>
        </div>
      )}
      <ConfirmDialog
        open={Boolean(pending)}
        title="Submit this review?"
        confirmLabel="Confirm review"
        onConfirm={send}
        onCancel={() => setPending(null)}
      >
        <p>
          A submitted review cannot be changed. The Deanship will see it, and the PI will read it
          without your name.
        </p>
        {pending && (
          <p className="muted">
            Merit {pending.merit}, feasibility {pending.feasibility}, impact {pending.impact}.
          </p>
        )}
      </ConfirmDialog>
    </form>
  );
}

export function ReviewForm() {
  const { id } = useParams();
  const [task, error] = useLoad(`assignments/${id}/review`);

  if (error) return <Banner tone="danger">{error}</Banner>;
  if (!task) return <Skeleton lines={6} />;
  const days = daysLeft(task.due_date);
  return (
    <>
      <PageHeader
        title={`Review: ${task.proposal_title}`}
        crumbs={[{ label: "My reviews", to: "/reviews" }, { label: "Review" }]}
        subtitle={`Due ${friendlyDate(task.due_date)}`}
      />
      <div className="split">
        <Card title="The proposal">
          <div className="stack">
            <dl className="facts">
              <dt>Requested</dt>
              <dd className="num">{money(task.requested_budget)}</dd>
              <dt>Due</dt>
              <dd>{friendlyDate(task.due_date)}</dd>
            </dl>
            {task.status === "assigned" && days <= 3 && (
              <Banner tone="warn">This review is {relativeDays(days)}.</Banner>
            )}
            <p>{task.abstract}</p>
            {task.has_attachment && <DownloadLink proposalId={task.proposal} />}
          </div>
        </Card>
        <Card title="Your review">
          <Fields task={task} />
        </Card>
      </div>
    </>
  );
}
