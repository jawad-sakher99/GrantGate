import { useState } from "react";

import { api } from "../api.js";

export default function Departments() {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get("file");
    try {
      setResult(await api("admin/departments/import", { csv: await file.text() }));
      setError("");
    } catch (failure) {
      setResult(null);
      setError(failure.message);
    }
  }

  return (
    <>
      <h1>Departments</h1>
      <form className="stack" onSubmit={submit}>
        <label>
          HR directory CSV (email, department_code, department_name)
          <input name="file" type="file" accept=".csv,text/csv" required />
        </label>
        <button type="submit">Import</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div role="status">
          <p>
            Users updated: {result.updated_users}. Departments changed: {result.changed_departments}
            . Rows skipped: {result.skipped.length}.
          </p>
          <ul>
            {result.skipped.map((row) => (
              <li key={row.line}>
                Line {row.line}: {row.reason}
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}
