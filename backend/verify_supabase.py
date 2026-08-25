"""Run after applying supabase/schema.sql and supabase/seed.sql to a real project."""
import os
from supabase import create_client

url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
if not url or not key:
    raise SystemExit(
        "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY before running this check."
    )
client = create_client(url, key)
nodes = client.table("knowledge_nodes").select("id", count="exact").execute()
users = client.table("users").select("id", count="exact").execute()
print({"knowledge_nodes": nodes.count, "users": users.count})
if nodes.count != 50 or users.count != 7: raise SystemExit("Seed validation failed: expected 50 nodes and 7 users.")
probe = client.rpc("run_candidate_filter", {"p_org_id": "supra", "p_reachable_levels": ["HL-01","HL-03-CLIN","HL-03-ADMIN","HL-05-ORTHO","HL-08-ORTHO-GEN","HL-08-POST-TKR","HL-10-ORTHO-W","HL-12-RAJAN","HL-05-MED","HL-08-MED-GEN","HL-10-MED-W","HL-05-CARDIO","HL-05-PAEDS","HL-05-SURG","HL-GLOBAL"], "p_clearance": ["MNPI","PHI","CONFIDENTIAL"], "p_ceiling": 1, "p_include_zone2": True}).execute().data
if len(probe["nodes"]) != 42: raise SystemExit("Database filter validation failed: expected 42 admin candidates.")
print("Seed and database filter verified. Next: run the API with this Supabase repository enabled and test the anon/RLS role.")
