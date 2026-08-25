# Clinical Data Sources and Fixture Provenance

## Purpose

This project is an engineering assessment demo. Its clinical content is **synthetic, assessment-provided seed data** and must not be used for patient care, prescribing, diagnosis, or operational clinical decisions.

## Primary source

The source for all demo entities is the supplied BRAHMO Setup Guide:

- organization: Supra Multi-Specialty Hospital
- 15-level hierarchy and parent relationships
- seven user profiles, roles, ceilings, and clearances
- 50 knowledge nodes with type, zone, status, compliance tags, and derivability score
- illustrative typed node relationships

The fixture is represented in two execution forms:

| Location | Purpose |
|---|---|
| `backend/seed.py` | Local FastAPI fixture and automated-test data |
| `supabase/seed.sql` | Supabase/Postgres demo seed data |

The fields that drive authorization and filtering—organization, hierarchy level, zone, compliance tags, status, expiry, and derivability score—are maintained consistently between the two forms.

## Clinical content handling

The seed includes examples involving anticoagulants, allergies, sepsis, post-operative protocols, and patient-specific records. These are fictional examples used only to demonstrate data classification and access controls. Their role is to test that the candidate-set pipeline handles:

- hospital-wide safety constraints through Zone 2 injection;
- department and hierarchy boundaries;
- MNPI and confidential-content exclusion;
- expired/superseded material exclusion; and
- removal of generic, high-derivability facts.

No external clinical website, EMR, patient record, LLM, or live healthcare data source is queried by this project.

## Data governance model

In a production implementation, knowledge nodes would be ingested from approved, versioned sources such as hospital policies, pharmacy formularies, clinical governance decisions, and audited EHR integrations. Each source would require an owner, review schedule, status, expiry handling, audit trail, and compliance classification before entering the candidate-set pipeline.

The assessment schema contains fields for status, validity, compliance tags, and hierarchy scope. Supabase RLS and the `run_candidate_filter` database function ensure that node content is filtered before it is returned to FastAPI in database-backed mode.

## Derivability scores

The `derivability_score` is precomputed demo metadata; it is not calculated by an LLM at request time. The intended production approach is a deterministic offline ingestion rule or a governed review workflow:

- generic facts score high and are omitted;
- organization-specific operational knowledge scores low and remains eligible.

For example, “Paracetamol is an analgesic” is generic, while “Supra uses Paracetamol 650mg QDS as first-line post-TKR pain management” is organization-specific.

## Security note

The local fixture exists only for development. When `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are configured, FastAPI reads users/hierarchy from Supabase and invokes the database-side filter. The service-role key is server-only and must never be sent to the browser or committed to source control.
