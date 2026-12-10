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
