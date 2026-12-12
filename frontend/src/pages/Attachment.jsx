import { Download, Upload } from "lucide-react";
import { useState } from "react";

import { upload } from "../api.js";
import { Banner, Button, FormField, useToast } from "../components";

export function DownloadLink({ proposalId }) {
  // A normal link: the session cookie goes with it and the server checks who is asking.
  return (
    <a className="row" href={`/api/proposals/${proposalId}/attachment`} download>
      <Download size={16} aria-hidden="true" />
      Download the attached PDF
    </a>
  );
}

export function AttachForm({ proposal, onDone }) {
  const [error, setError] = useState("");
  const toast = useToast();

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await upload(`proposals/${proposal.id}/attachment`, new FormData(form));
      form.reset();
      setError("");
      toast("PDF uploaded.");
      onDone();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="form" onSubmit={submit}>
      <FormField
        label={proposal.has_attachment ? "Replace the PDF" : "Attach a PDF (optional, up to 5 MB)"}
      >
        <input className="input" name="file" type="file" accept="application/pdf,.pdf" required />
      </FormField>
      {error && <Banner tone="danger">{error}</Banner>}
      <div>
        <Button type="submit" icon={Upload}>
          Upload
        </Button>
      </div>
    </form>
  );
}
