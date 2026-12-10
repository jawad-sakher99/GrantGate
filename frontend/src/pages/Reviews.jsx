import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api } from "../api.js";
import { useLoad } from "../useLoad.js";
import { DownloadLink } from "./Attachment.jsx";

export function MyReviews() {
  const [tasks, error] = useLoad("assignments?mine=1");

  return (
    <>
      <h1>My reviews</h1>
      {error && <p role="alert">{error}</p>}
      {tasks?.length === 0 && <p>No reviews assigned to you.</p>}
      <ul>
        {tasks?.map((t) => (
          <li key={t.id}>
            <Link to={`/reviews/${t.id}`}>{t.proposal_title}</Link> · due {t.due_date} · {t.status}
          </li>
        ))}
      </ul>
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
  const [comment, setComment] = useState(task.comment);
  const [error, setError] = useState("");
  const open = task.status === "assigned";

  async function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    try {
      await api(`assignments/${task.id}/review`, values, "PUT");
      navigate("/reviews");
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      {SCORES.map(([name, label]) => (
        <label key={name}>
          {label} (1 to 10)
          <input
            name={name}
            type="number"
            min="1"
            max="10"
            required
            disabled={!open}
            defaultValue={task[name] ?? ""}
          />
        </label>
      ))}
      <label>
        Comment
        <textarea
          name="comment"
          rows="6"
          required
          maxLength={5000}
          disabled={!open}
          value={comment}
          aria-describedby="comment-count"
          onChange={(e) => setComment(e.target.value)}
        />
      </label>
      <p id="comment-count">{comment.trim().length} characters (at least 50)</p>
      {error && <p role="alert">{error}</p>}
      {open ? <button type="submit">Submit review</button> : <p>This review is {task.status}.</p>}
    </form>
  );
}

export function ReviewForm() {
  const { id } = useParams();
  const [task, error] = useLoad(`assignments/${id}/review`);

  if (error) return <p role="alert">{error}</p>;
  if (!task) return <p>Loading…</p>;
  return (
    <>
      <h1>Review: {task.proposal_title}</h1>
      <p>
        Due {task.due_date} · requested {task.requested_budget}
      </p>
      <p>{task.abstract}</p>
      {task.has_attachment && (
        <p>
          <DownloadLink proposalId={task.proposal} />
        </p>
      )}
      <Fields task={task} />
    </>
  );
}
