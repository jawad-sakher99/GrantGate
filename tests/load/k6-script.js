// NFR-01: 95% of requests under 2 seconds with 150 concurrent users.
// Run against the production stack; see tests/load/run.sh.
import http from "k6/http";
import exec from "k6/execution";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL || "https://localhost:18443";
const PASSWORD = __ENV.SEED_PASSWORD;
const APP = { tags: { kind: "app" } };

export const options = {
  insecureSkipTLSVerify: true, // the local certificate
  hosts: JSON.parse(__ENV.HOSTS || "{}"),
  noCookiesReset: true, // each user signs in once and keeps the session
  scenarios: {
    users: {
      executor: "ramping-vus",
      stages: [
        { duration: "90s", target: 150 },
        { duration: "3m", target: 150 },
        { duration: "10s", target: 0 },
      ],
    },
  },
  thresholds: {
    "http_req_duration{kind:app}": ["p(95)<2000"],
    "http_req_failed{kind:app}": ["rate<0.01"],
    checks: ["rate>0.99"],
  },
};

// Users 1 to 3 are research officers (the heaviest screens), the rest researchers.
function username() {
  const id = exec.vu.idInTest;
  return id <= 3 ? `officer${id}` : `researcher${String(id - 3).padStart(3, "0")}`;
}

let signedIn = false;

function signIn() {
  const page = http.get(`${BASE}/oidc/authenticate/`);
  const action = page.html().find("#kc-form-login").attr("action");
  if (!action) return false;
  // Keycloak marks its cookies Secure on a plain-http localhost, as a browser would accept them.
  const cookies = Object.entries(page.cookies)
    .map(([name, list]) => `${name}=${list[0].value}`)
    .join("; ");
  http.post(
    action,
    { username: username(), password: PASSWORD },
    { headers: { Cookie: cookies } },
  );
  return http.get(`${BASE}/api/me`, APP).status === 200;
}

function get(path) {
  const response = http.get(`${BASE}${path}`, { tags: { kind: "app", name: path.replace(/\d+/g, "N") } });
  check(response, { "status 200": (r) => r.status === 200 });
  return response;
}

export default function () {
  if (!signedIn) {
    signedIn = signIn();
    if (!check(signedIn, { "signed in": (ok) => ok })) {
      sleep(5);
      return;
    }
  }
  get("/");
  get("/api/me");
  const calls = get("/api/calls").json();
  if (exec.vu.idInTest <= 3) {
    const call = calls[exec.vu.iterationInScenario % calls.length];
    get(`/api/calls/${call.id}/report`);
    get(`/api/calls/${call.id}/proposals`);
  } else {
    get("/api/proposals?mine=1");
    get("/api/assignments?mine=1");
    get("/api/researchers");
  }
  sleep(2 + Math.random() * 3);
}
