# GrantGate project guide

For a teammate or instructor who has never seen the project.

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Tech stack](#3-tech-stack)
4. [Project structure](#4-project-structure)
5. [Data model](#5-data-model)
6. [API](#6-api)
7. [Run it on your machine](#7-run-it-on-your-machine)
8. [Tests and evidence](#8-tests-and-evidence)
9. [Production](#9-production)
10. [Development workflow](#10-development-workflow)
11. [Troubleshooting](#11-troubleshooting)
12. [Requirements traceability](#12-requirements-traceability)

## 1. Overview

GrantGate runs one internal research-grant call of a university online: a call is opened,
researchers submit proposals, the research office screens them and assigns reviewers, reviewers
score them, and the dean decides who is funded.

### The four rules

These were broken when the work was done by hand. The server enforces all four; the screens only
help the user avoid hitting them.

| Rule | Meaning |
|---|---|
| Conflict of interest | A reviewer is never the PI, a co-investigator, or from the PI's department |
| Load limit | A reviewer holds at most 5 proposals in one call |
| Fund limit | An award never exceeds the requested budget; all awards together never exceed the fund |
| Anonymity | A PI never sees a reviewer's name, id or e-mail |

### Roles

| Role | Does |
|---|---|
| Researcher | Submits proposals as PI, can be a co-investigator, reviews other people's proposals |
| Officer | Opens calls, accepts or returns proposals, assigns reviewers, reads the call report |
| Dean | Decides each call once, reads the call report |
| Admin | Imports departments from the HR file |

PI means principal investigator: the researcher who submits the proposal.

### Proposal states

```mermaid
stateDiagram-v2
    [*] --> submitted : PI submits
    submitted --> under_review : officer accepts
    submitted --> returned : officer returns with a reason
    returned --> submitted : PI resubmits before the deadline
    under_review --> reviewed : third review submitted
    reviewed --> awarded : dean decides
    reviewed --> declined : dean decides
    state withdrawn
```

`withdrawn` is the seventh state. Withdrawal (FR-13) was cut, so nothing in the application
leads to it; only seed data contains such rows.

## 2. Architecture

Three tiers in one deployable Django application: a React front end, a REST API, and
PostgreSQL. Only the API talks to the database, the file volume, the identity provider and the
mail server.

```mermaid
flowchart LR
    B[Browser]
    subgraph dev[Development]
        W["web: Vite<br/>host 15173"]
    end
    subgraph prod[Production]
        P["proxy: Caddy<br/>host 18443, HTTPS"]
        BK[backup]
        MO["media-owner<br/>runs once"]
    end
    A["api: Django<br/>host 18000 in dev"]
    S[scheduler]
    D[("db: PostgreSQL<br/>host 15432 in dev")]
    K["oidc: Keycloak<br/>host 18080"]
    M["mailpit<br/>UI 18025, SMTP 11025"]
    F[("media volume")]

    B --> W --> A
    B --> P --> A
    B -- sign in --> K
    A --> D
    A --> K
    A --> M
    A --> F
    S --> D
    S --> M
    BK --> D
    BK --> F
    MO --> F
```

| Container | What it does | Host port |
|---|---|---|
| `grantgate-web` | Vite dev server; forwards `/api` and `/oidc` to the API (dev only) | 15173 |
| `grantgate-api` | Django REST API; applies migrations at start; gunicorn in production | 18000 (dev only) |
| `grantgate-scheduler` | Runs the reminder and overdue job every hour | none |
| `grantgate-db` | PostgreSQL 16 | 15432 (dev only) |
| `grantgate-oidc` | Keycloak, a stand-in for the university sign-in service | 18080 |
| `grantgate-mailpit` | Catches every e-mail; nothing is really sent | 18025, 11025 |
| `grantgate-proxy` | Caddy: HTTPS, security headers, built front end (production only) | 18443 |
| `grantgate-backup` | Database and file backup at start and daily (production only) | none |
| `grantgate-media-owner-1` | One-shot: gives the upload folder to the production user | none |

All host ports bind to `127.0.0.1` and can be changed in `.env`.

### Where each rule is enforced

| Rule | In the code | In the database | Why twice |
|---|---|---|---|
| Conflict of interest | `rules.reviewer_problem`, called by `services/assignment.py` | CHECK `assignment_reviewer_not_pi`, CHECK `assignment_other_department`, trigger `grants_assignment_guard` | A script or a future bug that skips the service still cannot store a conflict |
| Load limit | `rules.reviewer_problem`, with the reviewer row locked | none (it counts rows) | The lock stops two officers both seeing room for one more |
| Fund limit | `rules.check_awards` inside one decision transaction that locks the call | CHECK `proposal_award_within_budget` | Either the whole decision is stored or nothing is |
| Anonymity | `reviews.reviews_for_pi` returns only the PI view model | view `pi_review_view` has no reviewer column | The query cannot return what the view does not select |

The rule values (minimum average 6, load limit 5, review period 14 days, reminder 3 days
before, 5 co-investigators, 3 reviewers) are in `config/call_rules.json`. Each call stores its
own copy when it is opened, so changing the file does not change calls already running.

## 3. Tech stack

| Tool | What it does here | Why, over the main alternative |
|---|---|---|
| Python 3.12 | Back-end language | Fixed with Django in ADR-09; the first Node/Express skeleton was replaced |
| Django 5.2 | Models, migrations, sessions, commands | Migrations, transactions and row locks are built in; Express would need several libraries |
| Django REST framework | API views, serializers, permissions | One permission class guards each endpoint; plain Django views would repeat that |
| PostgreSQL 16 | Database | CHECK constraints, triggers, views and row locks carry the rules; SQLite locks differently |
| psycopg 3 | PostgreSQL driver | The current driver, over psycopg2 |
| mozilla-django-oidc | Sign-in through OpenID Connect | Small and maintained; hand-written token handling is easy to get wrong |
| Keycloak 26.4 | Local identity provider | Real OIDC, runs in a container, no outside account; a hosted provider would need one |
| React 19 | Front end | Fixed in ADR-09; Django templates would make the live totals and pickers harder |
| React Router 8 | Pages in the front end | The common choice; hand-written routing is not worth it |
| Vite 8 | Dev server and build | Faster and simpler than a webpack setup |
| Plain CSS | Styling | The screens are small; a CSS framework adds weight and rules to learn |
| Mailpit | Catches e-mail in development | Maintained successor of MailHog |
| Docker Compose | Runs everything with one command | No local Python or PostgreSQL install; Kubernetes is far more than one server needs |
| Caddy 2 | HTTPS reverse proxy | Gets certificates by itself; Nginx needs a separate tool for that |
| gunicorn | Production application server | `runserver` is not for production |
| GitHub Actions | Continuous integration | Built into the repository host; Jenkins needs its own server |
| pytest, pytest-django | Back-end tests | Shorter tests and better fixtures than `unittest` |
| pytest-cov (coverage.py) | Coverage, minimum 70% in CI | The standard tool |
| Vitest, Testing Library, jsdom | Front-end unit tests | Shares the Vite setup, unlike Jest |
| Playwright | End-to-end tests in Chromium, Firefox, WebKit | Covers WebKit, which Selenium and Cypress handle less well |
| axe-core | Accessibility checks (WCAG 2.1 AA) | Runs inside the Playwright tests; manual-only checks are not repeatable |
| k6 | Load test | Script in JavaScript, runs from one container; JMeter is heavier |
| OWASP ZAP | Baseline security scan | Free and scriptable; Burp's scanner is paid |
| Ruff | Python lint | One fast tool instead of Flake8 plus plugins |
| Black | Python format | No style discussions |
| ESLint | JavaScript lint, with React hook rules | The standard linter |
| Prettier | JavaScript format | The standard formatter |
| pip-audit | Known vulnerabilities in Python packages | From the Python Packaging Authority; no account needed |
| npm audit | Known vulnerabilities in npm packages | Comes with npm |
| pg_dump, pg_restore | Backup and restore | Come with PostgreSQL |

## 4. Project structure

```
GrantGate/
├── docker-compose.yml          development stack
├── .env.example                every setting, without values for secrets
├── config/call_rules.json      the rule values (a controlled item)
├── backend/
│   ├── accounts/               users, departments, sign-in, role permissions
│   ├── audit/                  audit entries
│   ├── notifications/          e-mail wording and sending
│   ├── grants/
│   │   ├── rules.py            every rule check, no database access
│   │   ├── services/           what happens: one module per activity
│   │   ├── api/                serializers, views, URLs
│   │   ├── models.py           tables and constraints
│   │   ├── migrations/         includes the trigger and the PI review view
│   │   ├── management/commands/  seed, run_reminders, import_departments, export_realm
│   │   ├── clock.py            the only source of "now", so tests can move time
│   │   └── seed_data.py        invented development data
│   ├── config/                 Django settings (base, dev, prod), URLs, error format
│   └── tests/                  pytest; test names follow the acceptance criteria
├── frontend/src/               App.jsx (routes), api.js, pages/, components/ (design system), styles/tokens.css
├── e2e/                        Playwright tests, run on your machine
├── tests/load/                 k6 script and runner
├── infra/
│   ├── docker-compose.prod.yml production overrides
│   ├── caddy/Caddyfile         HTTPS and headers
│   ├── backup/                 backup, nightly loop, restore test
│   └── keycloak/               test realm and users
├── docs/                       this guide, decisions, runbook, demo, evidence
└── .github/workflows/ci.yml    CI pipeline
```

**Where to start reading:** `backend/grants/rules.py`, then `backend/grants/services/`
(begin with `assignment.py` and `decision.py`), then `grants/models.py` and `grants/api/views.py`.
Views never contain rules; they call a service.

### The user interface

The front end uses a small design system. Colours, type sizes, spacing, radii and shadows are
defined once in `frontend/src/styles/tokens.css`; the reusable pieces (app shell, sidebar, page
header, button, card, table, badge, stat card, form field, empty state, toast, confirm dialog,
skeleton, banner, progress bar, score input) are in `frontend/src/components/`. Pages use only
these, with no inline styles. Fonts (Inter and Source Serif 4) and icons (lucide-react) are
installed from npm and served by the app itself.

- **Home (`/`)**: the officer and the dean see the calls dashboard (stat cards, banners for
  overdue reviews and proposals without an eligible reviewer, and a "Needs action" column; the
  dean also sees "Ready to decide"). A researcher sees reviews to do with due dates, their
  proposals, and the calls open for submission.
- **Open a call** is a side panel on the dashboard. **Reviewers** for a proposal are a searchable
  list with load bars; people who cannot take the proposal are greyed out with the reason.
- **Review form**: three 1 to 10 controls, a live character counter and a confirm step.
- **Decision**: a ranked table, a sticky bar with the running total against the fund (red when
  over), and a confirm dialog.
- Proposal states always show colour and text. Money is shown as JOD with separators; dates as
  "12 Dec 2026, 3 days left".

Screenshots of every screen are in `docs/ui/before/` (old design) and `docs/ui/after/`. To
retake them (stack up and seeded; the decided and PI-results screens need a decided call):
`cd e2e && node screenshots.mjs ../docs/ui/after`.

## 5. Data model

```mermaid
erDiagram
    Department ||--o{ User : has
    User ||--o{ Proposal : "submits as PI"
    Call ||--o{ Proposal : receives
    Proposal ||--o{ CoInvestigator : lists
    Proposal ||--o{ Assignment : "is reviewed by"
    User ||--o{ Assignment : reviews
```

| Table | Holds | Key constraints |
|---|---|---|
| `accounts_department` | Departments | unique `code`, unique `name` |
| `accounts_user` | Users; no passwords are used | unique `email`, unique `oidc_sub`; valid role; every role but admin needs a department |
| `grants_call` | Calls and their copy of the rule values | cap above zero; fund at least the cap |
| `grants_proposal` | Proposals, state, average, award, attachment | one per PI per call; budget above zero; award not above the request; valid state |
| `grants_coinvestigator` | Co-investigators | each person once per proposal |
| `grants_assignment` | One reviewer on one proposal, with scores and comment | reviewer once per proposal; not the PI; other department; scores 1 to 10; a submitted review is complete with 50+ characters |
| `audit_auditentry` | Who did what to which record, and when | none |
| `pi_review_view` | View: scores and comments of submitted reviews | has no reviewer column |

`grants_assignment` also stores the PI and both departments, so the database can compare them.
The trigger checks that these copies are true and that the reviewer is not a co-investigator.

## 6. API

Base path `/api`. Sign-in uses a session cookie; requests that change data need the CSRF token.
Errors look like `{"error": "code", "message": "text"}`. Without a session the answer is 401;
with the wrong role, 403.

| Method and path | Who | Requirement | Does |
|---|---|---|---|
| `GET /api/me` | signed in | FR-01 | The current user |
| `GET /oidc/authenticate/`, `GET /oidc/callback/`, `POST /oidc/logout/` | anyone | FR-01 | Sign in and out |
| `GET /api/calls` | signed in | FR-02 | List calls |
| `POST /api/calls` | officer | FR-02 | Open a call |
| `GET /api/calls/{id}` | signed in | FR-02 | One call |
| `GET /api/calls/{id}/proposals` | officer, dean | FR-04 | Proposals of a call |
| `POST /api/calls/{id}/proposals` | researcher | FR-03 | Submit |
| `GET /api/proposals` (`?mine=1`) | signed in | FR-03 | Proposals you may see |
| `GET /api/proposals/{id}` | PI team, reviewer, officer, dean | NFR-05 | One proposal |
| `POST /api/proposals/{id}/accept` | officer | FR-04 | Accept |
| `POST /api/proposals/{id}/return` | officer | FR-04 | Return with a reason |
| `POST /api/proposals/{id}/resubmit` | the PI | FR-04 | Resubmit |
| `GET /api/proposals/{id}/attachment` | whoever sees the proposal | optional | Download the PDF |
| `POST /api/proposals/{id}/attachment` | the PI | optional | Attach a PDF (field `file`) |
| `GET /api/proposals/{id}/candidates` | officer | FR-05 | Reviewers, with the reason when not allowed |
| `POST /api/proposals/{id}/assignments` | officer | FR-05, FR-14 | Assign a reviewer |
| `GET /api/assignments` | signed in | FR-07 | Your own review tasks |
| `GET /api/assignments/{id}/review` | that reviewer | FR-07 | Read a task |
| `PUT /api/assignments/{id}/review` | that reviewer | FR-07, FR-09 | Submit the review |
| `POST /api/assignments/{id}/cancel` | officer | FR-08 | Remove an overdue reviewer |
| `GET /api/calls/{id}/decision` | dean | FR-10 | Preview with suggested awards |
| `POST /api/calls/{id}/decision` | dean | FR-10, FR-18 | Decide, once |
| `GET /api/proposals/{id}/reviews` | the PI, after the decision | FR-11 | Anonymous reviews |
| `GET /api/calls/{id}/report` | officer, dean | FR-12 | Call report |
| `POST /api/admin/departments/import` | admin | FR-17 | Import the CSV (field `csv`, as text) |
| `GET /api/researchers` | researcher | FR-03 | List for the co-investigator picker |

## 7. Run it on your machine

### Prerequisites

| Tool | Get it | Check |
|---|---|---|
| Git | https://git-scm.com/downloads | `git --version` |
| Docker Desktop (Windows, macOS) or Docker Engine with the Compose plugin (Linux) | https://docs.docker.com/get-started/get-docker/ | `docker --version` and `docker compose version` |
| Node 22, only for the end-to-end tests | https://nodejs.org | `node --version` |

Start Docker Desktop and wait until it says it is running. Use PowerShell on Windows and a
terminal on macOS or Linux. Commands are the same unless a table says otherwise.

### Get the code and settings

```bash
git clone https://github.com/jawad-sakher99/GrantGate.git
cd GrantGate
cp .env.example .env
```

Open `.env` and fill in the five empty values. This command prints one random value; run it once
for each:

```bash
docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(48))"
```

| Variable | Meaning | Default |
|---|---|---|
| `COMPOSE_PROJECT_NAME` | Name prefix for containers and volumes; leave it | `grantgate` |
| `WEB_PORT` | The application in development | 15173 |
| `API_PORT` | The API in development | 18000 |
| `OIDC_PORT` | Keycloak | 18080 |
| `DB_PORT` | PostgreSQL in development | 15432 |
| `MAILPIT_PORT` | Mail inbox web page | 18025 |
| `SMTP_PORT` | Mail server port | 11025 |
| `HTTPS_PORT` | The application in production | 18443 |
| `SITE_ADDRESS` | Host name served in production | `localhost` |
| `PUBLIC_URL` | Full production address | `https://localhost:18443` |
| `TLS` | `internal` for a local certificate, or an e-mail address for a public one | `internal` |
| `POSTGRES_PASSWORD` | Database password | you choose |
| `DJANGO_SECRET_KEY` | Signs sessions; at least 50 characters | you choose |
| `OIDC_CLIENT_SECRET` | Shared by the API and Keycloak | you choose |
| `KEYCLOAK_ADMIN_PASSWORD` | Keycloak's `admin` console user | you choose |
| `SEED_PASSWORD` | Password of every test user | you choose |

Never commit `.env`.

### Check the ports are free

| System | Command (no output means free) |
|---|---|
| Windows | `Get-NetTCPConnection -State Listen \| Where-Object LocalPort -in 15173,18000,18080,15432,18025,11025,18443` |
| macOS | `lsof -nP -iTCP -sTCP:LISTEN \| grep -E ':(15173\|18000\|18080\|15432\|18025\|11025\|18443) '` |
| Linux | `ss -ltn \| grep -E ':(15173\|18000\|18080\|15432\|18025\|11025\|18443) '` |

If a port is busy, set a free one in `.env`. After changing `WEB_PORT`, `API_PORT`, `OIDC_PORT`
or `PUBLIC_URL`, also change the address you open, and recreate Keycloak:
`docker compose up -d --force-recreate oidc`.

### Start

```bash
docker compose up -d --build
docker compose exec api python manage.py migrate
docker compose exec api python manage.py seed
```

The first build takes several minutes, and Keycloak needs about a minute after that. `migrate`
also runs by itself when the API starts. `seed` adds 25 departments, 205 users and, if there are
no calls yet, 3 calls with 150 proposals. It sends no e-mail.

| Open | Address |
|---|---|
| Application | http://localhost:15173 |
| Mail inbox | http://localhost:18025 |
| Keycloak console | http://localhost:18080 |

### Test users

| User | Role |
|---|---|
| `officer1`, `officer2`, `officer3` | officer |
| `dean1` | dean |
| `admin1` | admin |
| `researcher001` to `researcher200` | researcher |

The password of each is the `SEED_PASSWORD` you put in `.env`. Use a private window for each
person, or sign out in between.

### Five-minute demo

Start from a fresh seed (see "Stop and reset").

1. **Open a call** (`officer1`): on Calls, fill in a title, a future deadline, cap `1000`,
   fund `5000`.
2. **Submit** (`researcher001`): next to that call choose "Submit a proposal"; budget `900`.
   A budget of `1001` is refused.
3. **Accept** (`officer1`): click the call's title, then "Accept".
4. **Assign** (`officer1`): press "Reviewers". `Researcher001` shows "is the PI" and people of
   their department show "same department as PI": they cannot be chosen. Assign three others.
   Each gets an e-mail in the mail inbox.
5. **Review** (each of the three; the username is the name in lower case): "My reviews", open
   it, give three scores and a comment of at least 50 characters. After the third the proposal
   is "reviewed".
6. **Over-award** (`dean1`): the new call cannot be decided before its deadline, so open
   "Seed call: ready to decide", then "Decide this call". Type the full requested budget for the
   eligible proposal that shows `0`, press "Decide the call", then "Confirm decision". It is
   refused and nothing changes. An amount above a proposal's request is refused too.
7. **Decide**: set it back to `0` and confirm again.
8. **Anonymity** (`researcher119`, the top-ranked winner): "My proposals", "Read the reviews". Scores and comments,
   no names.

### Stop and reset

| Task | Command |
|---|---|
| Stop, keep data | `docker compose stop` |
| Remove containers, keep data | `docker compose down` |
| Empty the database and seed again | `docker compose exec api python manage.py flush --no-input` then `docker compose exec api python manage.py seed` |
| Delete containers **and all data** | `docker compose down -v` |
| Read logs | `docker compose logs -f api scheduler` |

### E-mail

Mailpit at http://localhost:18025 shows every message: review requests, reminders, overdue
alerts and decisions. To send due reminders now instead of waiting for the hourly job:

```bash
docker compose exec api python manage.py run_reminders --once
```

## 8. Tests and evidence

With the development stack up:

| Test | Command |
|---|---|
| Back end with coverage | `docker compose exec api pytest --cov` |
| Python lint and format | `docker compose exec api ruff check .` and `docker compose exec api black --check .` |
| Missing migrations | `docker compose exec api python manage.py makemigrations --check --dry-run` |
| Front-end unit tests | `docker compose exec web npm test` |
| JavaScript lint | `docker compose exec web npm run lint` |
| Dependency audit | `docker compose exec api pip-audit -r requirements.txt` and `docker compose exec web npm audit --audit-level=high` |
| Simulated fortnight (reminder on day 11, overdue on day 15) | `docker compose exec api pytest tests/test_fr_08_reminders.py -v` |

Back-end tests run on a real PostgreSQL database that pytest creates and removes.

**End to end** (on your machine, stack up and seeded):

```bash
cd e2e
npm ci
npx playwright install chromium firefox webkit
npx playwright test
```

On Linux add `--with-deps` to the install command. The tests create calls and decide one, so
reset the data afterwards. WebKit can be several times slower than the other two. For one
browser add `--project=chromium`.

**Load** (production stack up, see section 9; in Git Bash, macOS or Linux):

```bash
bash tests/load/run.sh
```

**Security scan** (production stack up; macOS or Linux shown):

```bash
mkdir -p zap-report && chmod 777 zap-report
docker run --rm --name grantgate-zap --network container:grantgate-proxy \
  -v "$PWD/zap-report:/zap/wrk:rw" zaproxy/zap-stable \
  zap-baseline.py -t https://localhost -r zap-baseline.html -w zap-baseline.md -I
```

In PowerShell, create the folder with `mkdir zap-report` and run the `docker run` command on one
line with `-v "${PWD}/zap-report:/zap/wrk:rw"`.

**Backup and restore** (production stack up):

```bash
docker compose -f docker-compose.yml -f infra/docker-compose.prod.yml exec backup bash /scripts/backup.sh
docker compose -f docker-compose.yml -f infra/docker-compose.prod.yml exec backup bash /scripts/restore-test.sh
```

### Evidence

| File in `docs/` | Shows |
|---|---|
| `test-evidence/coverage.txt` | Back-end coverage by file |
| `test-evidence/axe-results.md` | Accessibility results, screen by screen |
| `test-evidence/k6-summary.md` | Load test results |
| `test-evidence/zap-baseline.md` | Security scan |
| `test-evidence/restore-record.md` | A tested restore |
| `security/owasp-checklist.md` | OWASP Top 10 review |

To refresh the accessibility file, run the end-to-end tests with `WRITE_EVIDENCE=1`
(PowerShell: `$env:WRITE_EVIDENCE="1"`).

## 9. Production

The production stack is the development file plus `infra/docker-compose.prod.yml`. It uses
gunicorn, serves the built front end through Caddy over HTTPS, does not publish the API or the
database, and adds backups.

```bash
docker compose -f docker-compose.yml -f infra/docker-compose.prod.yml up -d --build
```

- Open https://localhost:18443. The local certificate is self-signed, so the browser warns once.
- Back to development: `docker compose up -d --build --remove-orphans`.
- Backups go to the `grantgate-backups` volume at start and every 24 hours; 14 days are kept.
- Restore steps and real-host settings: [runbook](runbook.md).
- The project has not been deployed to a server; the CI `deploy` job is a placeholder.

## 10. Development workflow

| Item | Convention |
|---|---|
| Branches | `feature/FR-05-assignment`, `fix/<issue>`, `docs/<topic>`; never commit to `main` |
| Commits | Small, prefixed: `feat(FR-05): ...`, `test(AC-05.4): ...`, `fix: ...`, `chore: ...`, `docs: ...` |
| Pull requests | One per requirement; merged with a merge commit when CI is green; no force-push |
| Tags | `v0.1.0` sign-in to screening; `v0.2.0` assignment and reviews; `v0.3.0` decision, report and deployment; `v1.0.0` release |

CI (`.github/workflows/ci.yml`) runs on every pull request, on `main` and on `v*` tags:

| Job | Stages |
|---|---|
| `backend` | Ruff, Black, missing-migration check, pytest with 70% minimum coverage, pip-audit |
| `frontend` | ESLint, Prettier check, unit tests, build, npm audit |
| `images` | Builds both Docker images |
| `e2e` | Starts the whole stack, seeds it, runs Playwright in three browsers |
| `deploy` | Tags only, after the others; prints a message |

### Adding a requirement

1. Branch from an up-to-date `main`.
2. Write a test per acceptance criterion in `backend/tests/`, named like
   `test_ac_05_4_reviewer_with_5_is_rejected`.
3. Put the check in `grants/rules.py` and the work in a module of `grants/services/`.
4. Add the endpoint in `grants/api/` and its roles in `tests/test_access.py`.
5. For a new table or column: `docker compose exec api python manage.py makemigrations`, then
   `docker compose exec api python manage.py migrate`.
6. Add the screen in `frontend/src/pages/`.
7. Run the checks of section 8, push, and open a pull request.

## 11. Troubleshooting

Start with the logs: `docker compose logs --tail 100 api oidc scheduler web`.

| Problem | Cause and fix |
|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop is not running. Start it and wait. |
| `port is already allocated` | Another program uses the port. Change it in `.env` (section 7). |
| Prettier fails on every file on Windows | Windows line endings. `.gitattributes` keeps LF; clone again, or run `git add --renormalize .` |
| Sign-in redirects to `http://api:8000` | The dev proxy rewrote the Host header. `frontend/vite.config.js` must keep `changeOrigin: false`. |
| Keycloak says "Invalid parameter: redirect_uri" | Ports or `PUBLIC_URL` changed after Keycloak was created. `docker compose up -d --force-recreate oidc` |
| "Sign-in failed. Your account may not be registered" | The database is not seeded: run `seed`. |
| A new `.env` password does not work | Keycloak reads passwords only when created (recreate it). The database password is fixed when its volume is first created. |
| `column ... does not exist` | A migration is not applied: `docker compose exec api python manage.py migrate` |
| Scheduler errors about missing tables at first start | It must wait for the migrations; its compose command does. Check you did not override it. |
| Upload fails with a server error in production after using development | The upload folder belonged to `root`. The `media-owner` service fixes it; run the production `up` again. |
| `/scripts/backup.sh: No such file` mentioning `C:/Program Files/Git` | Git Bash rewrote the path. Use PowerShell, or start the command with `MSYS_NO_PATHCONV=1`. |
| ZAP: `Received fatal alert: internal_error` | The client sent no host name. The Caddyfile sets `default_sni`; restart the proxy. |
| An end-to-end test times out | A slow browser or a loaded machine, often WebKit. Run that file and browser alone. |

## 12. Requirements traceability

| ID | Requirement | Status | Tests (`backend/tests/`) |
|---|---|---|---|
| FR-01 | Sign in with OpenID Connect; roles and departments | Done | `test_fr_01_roles.py`, `test_phase0.py` |
| FR-02 | Open a call | Done | `test_fr_02_calls.py` |
| FR-03 | Submit one proposal per call within the cap | Done | `test_fr_03_submission.py` |
| FR-04 | Accept, return, resubmit | Done | `test_fr_04_screening.py` |
| FR-05 | Assign reviewers with conflict and load checks | Done | `test_fr_05_assignment.py` |
| FR-06 | Reviewer declines | Cut | |
| FR-07 | Review with three scores and a comment | Done | `test_fr_07_reviews.py` |
| FR-08 | Reminders and overdue alerts | Done | `test_fr_08_reminders.py` |
| FR-09 | Third review sets the average | Done | `test_fr_09_reviewed.py` |
| FR-10 | Awards within budget and fund | Done | `test_fr_10_decision.py` |
| FR-11 | Anonymous reviews for the PI | Done | `test_fr_11_anonymity.py` |
| FR-12 | Call report | Done | `test_fr_12_report.py` |
| FR-13 | PI withdraws | Cut | |
| FR-14 | Review request e-mail | Done | `test_fr_14_request_email.py` |
| FR-15 | Final report upload | Out of scope | |
| FR-16 | Audit entries | Done; the admin screen for them was cut | `test_fr_16_audit.py` |
| FR-17 | Import departments | Done | `test_fr_17_import.py` |
| FR-18 | A call is decided once | Done | `test_fr_10_decision.py` |

The optional PDF attachment is also done (`test_attachment.py`).

### Decisions

Full text in [DECISIONS.md](DECISIONS.md).

| Topic | Decision |
|---|---|
| Users | They exist in GrantGate before first sign-in; sign-in never creates one (ADR-10) |
| Hosting | Not chosen yet; production is tested locally (ADR-11) |
| Average | Merit, feasibility and impact weigh the same |
| Not enough fund | Highest average first, then earlier submission; a proposal that does not fit is skipped and the next may be funded |
| Dean's amounts | The dean may change the suggested amounts; `0` declines |
| Conflicts | Only the PI's department and the co-investigators themselves |
| Deadline | Ends at the end of that day, Asia/Amman |
| Reviewers | Any researcher; they can see who wrote the proposal |
| Open reviews | A call cannot be decided while a proposal is under review |
| Unscreened proposals | Left undecided |
| Co-investigators | Must be researchers |
| Attachment | PDF up to 5 MB, changeable only before acceptance |
| Overdue review | The officer may remove it and assign someone else, with a full new period |
| Department import | Does not change existing assignments |

Not measured or not built: uptime in the week before a deadline (there is no server), request
rate limiting, and a separate test run in Microsoft Edge.
