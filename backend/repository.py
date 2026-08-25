"""Supabase-backed source of users, hierarchy metadata, and database-filtered candidates."""
import os
from dotenv import load_dotenv
from supabase import create_client
from .models import HierarchyLevel, KnowledgeNode, User

load_dotenv()

class SupabaseRepository:
    def __init__(self):
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
        if not url or not key: raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required")
        self.client = create_client(url, key)

    @staticmethod
    def configured() -> bool:
        return bool(os.getenv("SUPABASE_URL") and (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")))

    def users(self) -> list[User]:
        rows = self.client.table("users").select("*").order("id").execute().data
        return [User(row["id"], row["name"], row["role"], row["department"], row["ceiling_level"], row["org_id"], row.get("write_ceiling"), tuple(row.get("compliance_clearance") or ()), tuple(row.get("scope_departments") or ())) for row in rows]

    def levels(self) -> list[HierarchyLevel]:
        rows = self.client.table("hierarchy_levels").select("*").order("level_number").execute().data
        return [HierarchyLevel(row["id"], row["level_number"], row["level_name"], tuple(row.get("parent_ids") or ()), row.get("department"), row.get("zone", 1)) for row in rows]

    def filter_candidates(self, user: User, reachable_level_ids: list[str], include_zone2: bool) -> dict:
        payload = self.client.rpc("run_candidate_filter", {
            "p_org_id": user.org_id, "p_reachable_levels": reachable_level_ids,
            "p_clearance": list(user.compliance_clearance), "p_ceiling": user.ceiling_level,
            "p_include_zone2": include_zone2,
        }).execute().data
        nodes = [KnowledgeNode(
            row["id"], row["hierarchy_level_id"], row["type"], row["title"], row["content"], row.get("department"),
            float(row["derivability_score"]), tuple(row.get("compliance_tags") or ()), row["status"], row["zone"],
            float(row["importance"]), row["org_id"], row.get("valid_until"),
        ) for row in payload["nodes"]]
        return {"nodes": nodes, "funnel": payload["funnel"], "removed": payload["removed"]}
