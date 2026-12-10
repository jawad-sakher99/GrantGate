import { useState } from "react";

import { upload } from "../api.js";

export function DownloadLink({ proposalId }) {
  // A normal link: the session cookie goes with it and the server checks who is asking.
  return (
    <a href={`/api/proposals/${proposalId}/attachment`} download>
      Download the attached PDF
    </a>
  );
}

export function AttachForm({ proposal, onDone }) {
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await upload(`proposals/${proposal.id}/attachment`, new FormData(form));
      form.reset();
      setError("");
      onDone();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <label>
        {proposal.has_attachment ? "Replace the PDF" : "Attach a PDF (optional, up to 5 MB)"}
        <input name="file" type="file" accept="application/pdf,.pdf" required />
      </label>
      {error && <p role="alert">{error}</p>}
      <button type="submit">Upload</button>
    </form>
  );
}
