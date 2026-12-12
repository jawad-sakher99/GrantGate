import { Upload } from "lucide-react";
import { useState } from "react";

import { api } from "../api.js";
import { Banner, Button, Card, FormField, PageHeader, useToast } from "../components";

export default function Departments() {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const toast = useToast();

  async function submit(event) {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get("file");
    try {
      setResult(await api("admin/departments/import", { csv: await file.text() }));
      setError("");
      toast("Import finished.");
    } catch (failure) {
      setResult(null);
      setError(failure.message);
    }
  }

  return (
    <>
      <PageHeader
        title="Departments"
        crumbs={[{ label: "Calls", to: "/" }, { label: "Departments" }]}
        subtitle="Import the HR directory to keep every person's department up to date."
      />
      <Card title="Import the HR directory">
        <form className="form" onSubmit={submit}>
          <FormField label="HR directory CSV (email, department_code, department_name)">
            <input className="input" name="file" type="file" accept=".csv,text/csv" required />
          </FormField>
          <div>
            <Button variant="primary" type="submit" icon={Upload}>
              Import
            </Button>
          </div>
        </form>
      </Card>
      {error && <Banner tone="danger">{error}</Banner>}
      {result && (
        <div role="status">
          <Banner tone={result.skipped.length > 0 ? "warn" : "success"} title="Import finished">
            <span>
              Users updated: {result.updated_users}. Departments changed:{" "}
              {result.changed_departments}. Rows skipped: {result.skipped.length}.
            </span>
            {result.skipped.length > 0 && (
              <ul className="list">
                {result.skipped.map((row) => (
                  <li key={row.line}>
                    Line {row.line}: {row.reason}
                  </li>
                ))}
              </ul>
            )}
          </Banner>
        </div>
      )}
    </>
  );
}
