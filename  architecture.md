# BRAHMO pipeline architecture

The FastAPI process is the policy decision point. It compiles the current user's 15-level read/write map once, resolves an entry level, and runs FIFO BFS through `parent_ids`. The `visited` distance map prevents multi-parent duplication and protects traversal if malformed data later introduces a cycle.

After traversal, Zone 2 global nodes are injected, then the five checks are deliberately executed in this order: organization isolation, compliance clearance, permission lookup, temporal validity, and precomputed derivability score. Zone 2 is an organization-level read grant for hospital-wide safety constraints, so those nodes remain eligible at the permission check; they still pass every other check. Each check takes only the previous check's output. No LLM is invoked.

For Supabase deployment, the query must set the authenticated session attributes and use the supplied RLS policy/parameterized predicates before returning node content. The browser receives only candidate nodes and aggregate funnel counts: this provides silent exclusion rather than an access-denied oracle.

The supplied brief contains contradictory illustrative counts (842/28) and the 50-node fixture acceptance counts (~15/~22/~40). Tests assert security properties and per-user differentiation rather than pretending the small fixture has 842-node production counts.

## Demo Q&A

**Why sequential rather than parallel?** A compliance-failed node is removed before permission evaluation. Each stage consumes only the previous stage’s output, making the audit funnel meaningful and minimizing work on excluded data.

**How does this scale to 15,000 nodes?** BFS is bounded by the current user’s reachable hierarchy branch. In production, isolation, compliance, permission/level, and temporal predicates execute as indexed Postgres/RLS conditions; derivability is a stored score, never computed during the request.

**Priya versus Vikram?** `N-O01` (Post-Op Vitals Monitoring) is at the Orthopaedics department level. Vikram’s level-4 ceiling can read it; Priya’s level-10 ceiling cannot. Neither needs a special code path.

**Derivability without an LLM?** Scores are precomputed at ingestion using deterministic heuristics or an offline review workflow. Generic facts such as “Paracetamol is an analgesic” score high; a Supra-specific “Paracetamol 650mg QDS post-TKR” decision scores low.

**RLS versus the application filter?** The FastAPI pipeline supplies graph scope and presentation metadata. Supabase RLS is the production enforcement layer, preventing unauthorized row content from being returned even if an endpoint is bypassed.

For the demo, `anon` can issue a `SELECT` against `knowledge_nodes`, but the RLS policy returns an empty result unless the authorized scope settings are present. This demonstrates silent exclusion rather than a permission-error oracle.

## Live Supabase verification

Set `SUPABASE_URL` and `SUPABASE_KEY`, apply the SQL files, then run `python -m backend.verify_supabase`. The command verifies the required 50 nodes and seven users; record API-to-database timing and test with the anon role before the demo.
