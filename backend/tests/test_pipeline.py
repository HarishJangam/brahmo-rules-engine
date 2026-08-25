import unittest
from backend.pipeline import bfs_upward, compile_permissions, run_pipeline
from backend.seed import LEVELS, USERS

class PipelineTests(unittest.TestCase):
    def test_seed_has_assessment_volume(self): self.assertEqual(50, len(__import__("backend.seed", fromlist=["NODES"]).NODES))
    def test_permission_compiled_once_as_level_map(self):
        permissions = compile_permissions(USERS[0]); self.assertTrue(permissions[10]["can_read"]); self.assertFalse(permissions[5]["can_read"])
    def test_bfs_is_cycle_safe_and_deduplicated(self):
        result = bfs_upward("HL-08-POST-TKR"); self.assertEqual(1, len([key for key in result if key == "HL-05-ORTHO"])); self.assertIn("HL-05-SURG", result)
    def test_priya_is_silently_excluded_from_other_departments_and_mnpi(self):
        result = run_pipeline("U-PRIYA"); candidates = result["candidate_set"]; self.assertTrue(candidates); self.assertFalse(any(node["department"] in {"cardiology", "medicine", "paediatrics"} for node in candidates)); self.assertFalse(any("MNPI" in node["compliance_tags"] for node in candidates)); self.assertFalse(any(node["derivability_score"] >= .7 for node in candidates))
    def test_vikram_gets_more_than_priya(self): self.assertGreater(len(run_pipeline("U-VIKRAM")["candidate_set"]), len(run_pipeline("U-PRIYA")["candidate_set"]))
    def test_every_sequential_funnel_stage_can_only_shrink(self):
        funnel = run_pipeline("U-PRIYA")["funnel"]
        stages = [funnel[key] for key in ("after_zone2", "after_isolation", "after_compliance", "after_permission", "after_temporal", "after_derivability")]
        self.assertTrue(all(before >= after for before, after in zip(stages, stages[1:])))
    def test_vikram_sees_department_policy_priya_cannot(self):
        priya = {node["id"] for node in run_pipeline("U-PRIYA")["candidate_set"]}
        vikram = {node["id"] for node in run_pipeline("U-VIKRAM")["candidate_set"]}
        self.assertIn("N-O01", vikram); self.assertNotIn("N-O01", priya)
    def test_zone_two_safety_nodes_survive_for_priya(self):
        candidates = run_pipeline("U-PRIYA")["candidate_set"]
        self.assertTrue(any(node["zone"] == 2 for node in candidates))
    def test_zone_two_toggle_removes_warfarin_rule(self):
        enabled = {node["id"] for node in run_pipeline("U-PRIYA", include_zone2=True)["candidate_set"]}
        disabled = {node["id"] for node in run_pipeline("U-PRIYA", include_zone2=False)["candidate_set"]}
        self.assertIn("N-G01", enabled); self.assertNotIn("N-G01", disabled)
    def test_profile_driven_cross_department_qa_user_has_candidates(self):
        candidates = run_pipeline("U-SUNITA")["candidate_set"]
        self.assertTrue(candidates)
        self.assertTrue(any(node["department"] == "ortho" for node in candidates))
    def test_pharmacist_is_a_distinct_surprise_user(self):
        priya, ravi = run_pipeline("U-PRIYA"), run_pipeline("U-RAVI")
        self.assertNotEqual(priya["entry_point"]["id"], ravi["entry_point"]["id"])
        self.assertNotEqual(len(priya["candidate_set"]), len(ravi["candidate_set"]))
    def test_admin_has_cross_department_and_mnpi_access(self):
        candidates = run_pipeline("U-SURESH")["candidate_set"]; self.assertTrue(any(node["department"] == "cardiology" for node in candidates)); self.assertTrue(any("MNPI" in node["compliance_tags"] for node in candidates))

if __name__ == "__main__": unittest.main()
