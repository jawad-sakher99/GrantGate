export function csrfToken() {
  return document.cookie.match(/(?:^|; )grantgate_csrftoken=([^;]*)/)?.[1] ?? "";
}

// Resolves to null when nobody is signed in.
export async function getMe() {
  const response = await fetch("/api/me");
  if (response.status === 401) return null;
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

// Throws an Error carrying the server's message, which the page shows as it is.
export async function api(path, body, method = "POST") {
  const options = body && {
    method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: JSON.stringify(body),
  };
  return send(path, options);
}

export function upload(path, formData) {
  return send(path, { method: "POST", headers: { "X-CSRFToken": csrfToken() }, body: formData });
}

async function send(path, options) {
  const response = await fetch(`/api/${path}`, options);
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.message ?? `Request failed (HTTP ${response.status}).`);
  return data;
}
