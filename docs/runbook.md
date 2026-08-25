# BRAHMO Rules Engine — Architecture and Runbook

## Architecture

```mermaid
flowchart LR
  UI[React + Next.js + Tailwind UI] -->|GET /users, /pipeline/:user| API[FastAPI policy service]
  API --> PC[Permission compiler]
  API --> ER[Entry-point resolver]
  ER --> BFS[Upward BFS: FIFO + visited set]
  BFS --> Z2[Zone 2 injector]
  Z2 --> F1[1 Isolation]
  F1 --> F2[2 Compliance]
  F2 --> F3[3 Permission]
  F3 --> F4[4 Temporal]
  F4 --> F5[5 Derivability]
  F5 --> OUT[Annotated candidate set + funnel + timings]
  DB[(Supabase/Postgres + RLS)] -. production data boundary .-> API
```

The UI never receives raw graph content before filtering. The FastAPI service compiles a 15-level permission dictionary once, then runs deterministic BFS and filters. Each check consumes the preceding check’s output. Zone 2 is an organization-level read grant for global safety policy; it still passes compliance, temporal, and derivability checks.

For production, Supabase owns the raw tables and RLS blocks direct table reads. FastAPI uses its server-only service-role key to call the `run_candidate_filter` Postgres function, which performs the sequential checks in the database and returns only final candidates plus funnel metadata. The local fixture in `backend/seed.py` is used only when Supabase credentials are absent.

## Local run

Prerequisites: Python 3.11+ and Node 18+.

Terminal 1 — backend:

```bash
cd /Users/harishjangam/Documents/ChatGPT/AiAssessment
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — frontend:

```bash
cd /Users/harishjangam/Documents/ChatGPT/AiAssessment
npm install
npm run dev
```

Open `http://localhost:3000`. API health is available at `http://localhost:8000/health`.

## Test and build

```bash
cd /Users/harishjangam/Documents/ChatGPT/AiAssessment
python3 -m unittest discover -s backend/tests -v
npm run build
```

## Supabase run

1. Create a Supabase project.
2. In the SQL editor, execute `supabase/schema.sql`, then `supabase/seed.sql`.
3. Confirm `select count(*) from knowledge_nodes;` returns 50 and `select count(*) from users;` returns 7.
4. Set `SUPABASE_URL` and `SUPABASE_KEY`, then run:

```bash
.venv/bin/python -m backend.verify_supabase
```

5. Test direct anonymous queries with RLS session settings. Unauthorized users must receive no restricted rows, no 403 response, and no count indicating hidden content.
6. Record API → database → response timing; target is under 500 ms.

## Demo sequence

1. **Priya:** Run the pipeline; narrate the funnel and show that candidate nodes contain no Cardiology, Medicine-only, MNPI, superseded, or high-derivability nodes.
2. **Vikram:** Switch user; show `N-O01` is visible at the department level to Vikram but absent for Priya.
3. **Silent exclusion:** Return to Priya. The table simply omits restricted records—there is no access-denied message.
4. **Zone 2:** Toggle Zone 2 off; `N-G01` Warfarin–NSAID disappears. Toggle it on; the safety rule returns.
5. **Comparison:** Use the comparison button for Priya, Vikram, and Suresh.
6. **Surprise user:** Select Pharmacist Ravi or QA Sunita. The profile data changes entry scope and candidate set without any user-specific branch.

## Current fixture outcomes

| User | Final candidates | Meaning |
|---|---:|---|
| Priya | 13 | Zone 2 safety plus L10/L12 Ortho information |
| Vikram | 21 | Broader Ortho scope, but MNPI remains excluded |
| Suresh | 42 | Full graph access, with only temporal/derivability exclusions |
| Sunita | 20 | Profile-driven clinical QA cross-department scope |
| Ravi | 8 | Global safety scope; distinct from Priya |

The guide’s counts are approximate and internally inconsistent between its 842-node narrative and 50-node fixture. The security properties, sequential funnel behavior, and profile-dependent results are the acceptance criteria validated by tests.
