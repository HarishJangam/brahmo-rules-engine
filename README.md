# BRAHMO Rules Engine

Deterministic, permission-aware knowledge-graph filtering for the **BFS Traversal + Five-Check Filter Pipeline** assessment. The system makes zero LLM calls and returns only the knowledge nodes a current user is allowed to receive.

## Stack

- FastAPI / Python backend
- React, Next.js, and Tailwind CSS frontend
- Supabase/Postgres schema, seed, indexes, and RLS policy assets
- Python `unittest` verification suite

## Architecture

```text
React UI → FastAPI pipeline → candidate-set JSON
                   │
                   ├─ Permission compiler: O(1) per-level lookup
                   ├─ Entry resolver + upward BFS (FIFO / visited set)
                   ├─ Zone 2 global safety injection
                   └─ Isolation → compliance → permission → temporal → derivability

Production: FastAPI ↔ Supabase/Postgres + RLS
```

Each filter consumes the previous filter’s output. Unauthorized records are silently omitted; no 403 response or restricted-node count is returned.

## Run locally

Prerequisites: Python 3.11+ and Node.js 18+.

Start FastAPI:

```bash
cd /Users/harishjangam/Documents/ChatGPT/AiAssessment
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn backend.main:app --reload --port 8000
```

In a second terminal, start the UI:

```bash
cd /Users/harishjangam/Documents/ChatGPT/AiAssessment
npm install
npm run dev
```

Open `http://localhost:3000`. FastAPI health: `http://localhost:8000/health`.

## Test

```bash
python3 -m unittest discover -s backend/tests -v
npm run build
```

The suite covers:

- 50-node seed fixture and seven user profiles
- O(1) permission compilation
- Multi-parent BFS de-duplication
- Sequential funnel monotonicity
- Priya’s silent exclusion of cross-department/MNPI/high-derivability nodes
- Vikram receiving Ortho policies Priya cannot
- Zone 2 safety toggle
- QA and Pharmacist surprise-profile behavior
- Admin cross-department and MNPI access

## Demo flow

1. Run **Nurse Priya** and narrate the funnel.
2. Show that her final set has no Cardiology, Medicine-only, MNPI, superseded, or generic high-derivability records.
3. Switch to **Dr. Vikram** to show profile-driven broader access.
4. Turn **Zone 2** off: the Warfarin–NSAID safety rule disappears. Turn it on: it returns.
5. Use the comparison button for Priya, Vikram, and Admin Suresh.
6. Select QA Sunita or Pharmacist Ravi as a surprise user.

## Supabase deployment

1. Create a Supabase project.
2. Execute `supabase/schema.sql`, then `supabase/seed.sql`, in the SQL editor.
3. Confirm 50 `knowledge_nodes` and seven `users`.
4. Configure `SUPABASE_URL` and `SUPABASE_KEY`.
5. Verify the seed:

```bash
SUPABASE_URL=... SUPABASE_KEY=... .venv/bin/python -m backend.verify_supabase
```

With `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` configured, FastAPI automatically switches from its fixture to Supabase. The service-role key stays only in the FastAPI environment; it is never placed in the browser. The database function performs the five checks and returns only final candidates/funnel counts. For the final demo, use an anon/RLS session to prove that direct table access cannot retrieve unauthorized rows, and record end-to-end API/database timing under 500 ms.

## Project structure

```text
backend/                 FastAPI, pipeline, fixture, tests
src/app/                 React/Tailwind demo UI
supabase/                schema, RLS policy, 50-node seed
docs/architecture.md     design decisions and demo Q&A
docs/runbook.md          full operating runbook
data_sources.md          seed provenance and clinical-data disclaimer
```

## Submission documentation

- [Architecture decisions](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Clinical data sources and fixture provenance](data_sources.md)

## Current fixture outcomes

| User | Candidates |
|---|---:|
| Nurse Priya | 13 |
| Dr. Vikram | 21 |
| Admin Suresh | 42 |
| QA Sunita | 20 |
| Pharmacist Ravi | 8 |

These values are appropriate for the 50-node fixture. The assessment document’s 842-node / 28-node figures are production-scale illustrations; its small-fixture values are approximate.
