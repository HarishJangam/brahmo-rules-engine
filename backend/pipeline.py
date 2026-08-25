from __future__ import annotations
from collections import deque
from datetime import datetime, timezone
from time import perf_counter
from .models import HierarchyLevel, KnowledgeNode, User, serialise
from .seed import LEVELS, NODES, USERS

LEVEL_BY_ID = {level.id: level for level in LEVELS}

def compile_permissions(user: User) -> dict[int, dict[str, bool]]:
    """Compile once per session; all node permission checks are O(1)."""
    return {level: {"can_read": user.role == "ADMIN" or level >= user.ceiling_level, "can_write": user.role != "VIEWER" and user.write_ceiling is not None and level >= user.write_ceiling} for level in range(1, 16)}

def resolve_entry_point(user: User, level_by_id=LEVEL_BY_ID, levels=LEVELS) -> HierarchyLevel:
    if user.role == "ADMIN": return level_by_id["HL-01"]
    preferred = {("ortho", 10): "HL-10-ORTHO-W", ("medicine", 10): "HL-10-MED-W"}.get((user.department, user.ceiling_level))
    if preferred and preferred in level_by_id: return level_by_id[preferred]
    return next((level for level in levels if level.department == user.department and level.level_number == 5), level_by_id["HL-GLOBAL"])

def bfs_upward(entry_id: str, level_by_id=LEVEL_BY_ID) -> dict[str, int]:
    """Pure FIFO BFS over parent_ids. A visited map prevents cycle or multi-parent reprocessing."""
    distances = {entry_id: 0}; queue = deque([entry_id])
    while queue:
        current_id = queue.popleft()
        for parent_id in level_by_id[current_id].parent_ids:
            if parent_id not in distances:
                distances[parent_id] = distances[current_id] + 1
                queue.append(parent_id)
    return distances

def scoped_levels(user: User, upward_distances: dict[str, int], levels=LEVELS, level_by_id=LEVEL_BY_ID) -> dict[str, int]:
    """Add the user's own department branch without crossing into another department.

    This represents the assessment's 'department relevant' node scope; upward BFS itself
    remains explicit and cycle-safe. Global levels enter only in the Zone 2 stage.
    """
    distances = dict(upward_distances)
    allowed_departments = user.scope_departments or (user.department,)
    entry = resolve_entry_point(user, level_by_id, levels)
    for level in levels:
        if level.department in allowed_departments:
            distances.setdefault(level.id, max(1, abs(level.level_number - entry.level_number)))
    return distances

def run_pipeline(user_id: str, include_zone2: bool = True, users=USERS, levels=LEVELS, nodes=NODES, database_filter=None) -> dict:
    level_by_id = {level.id: level for level in levels}
    user = next((item for item in users if item.id == user_id), users[0]); timings: dict[str, int] = {}
    started = perf_counter(); permissions = compile_permissions(user); timings["permission_compile_ms"] = max(1, round((perf_counter()-started)*1000, 3))
    started = perf_counter(); entry = resolve_entry_point(user, level_by_id, levels); upward = bfs_upward(entry.id, level_by_id); distances = {level.id: 0 for level in levels} if user.role == "ADMIN" else scoped_levels(user, upward, levels, level_by_id); timings["bfs_ms"] = max(1, round((perf_counter()-started)*1000, 3))
    reachable = [node for node in nodes if node.hierarchy_level_id in distances]
    started = perf_counter(); candidates = {node.id: node for node in reachable}
    if include_zone2: candidates.update({node.id: node for node in nodes if node.zone == 2})
    current = list(candidates.values()); timings["zone2_inject_ms"] = max(1, round((perf_counter()-started)*1000, 3))
    funnel = {"total_nodes": len(nodes), "after_bfs": len(reachable), "after_zone2": len(current)}; removed = {}
    if database_filter:
        started = perf_counter(); filtered = database_filter(user, list(distances), include_zone2); timings["database_filter_ms"] = max(1, round((perf_counter()-started)*1000, 3))
        current = filtered["nodes"]; funnel.update(filtered["funnel"]); removed.update(filtered["removed"])
    else:
        current = None
    def check(name, predicate):
        nonlocal current; started_check = perf_counter(); before = len(current); current = [node for node in current if predicate(node)]; funnel[f"after_{name}"] = len(current); removed[name] = before-len(current); timings[f"check_{name}_ms"] = max(1, round((perf_counter()-started_check)*1000, 3))
    if current is not None and database_filter:
        pass
    else:
        current = list(candidates.values())
        check("isolation", lambda node: node.org_id == user.org_id)
        check("compliance", lambda node: set(node.compliance_tags).issubset(set(user.compliance_clearance)))
    # Global nodes are deliberately injected for every user. They remain subject to
    # compliance, temporal, and derivability checks; their Zone 2 designation is the
    # organization-level grant that makes hospital-wide safety constraints visible.
        check("permission", lambda node: node.zone == 2 or permissions[level_by_id[node.hierarchy_level_id].level_number]["can_read"])
        check("temporal", lambda node: node.status not in {"SUPERSEDED", "EXPIRED"} and (not node.valid_until or datetime.fromisoformat(node.valid_until) > datetime.now(timezone.utc)))
        check("derivability", lambda node: node.derivability_score < .7)
    final = []
    for node in current:
        level = level_by_id[node.hierarchy_level_id]; distance = distances.get(level.id, 3)
        final.append({**serialise(node), "hierarchy_level": level.level_number, "distance_from_entry": distance, "compression_hint": "FULL" if distance <= 1 else "COMPRESSED" if distance == 2 else "CONSTRAINT_ONLY"})
    final.sort(key=lambda node: node["importance"], reverse=True)
    timings["total_ms"] = round(sum(timings.values()), 3)
    graph_levels = [{"id": level.id, "name": level.name, "level_number": level.level_number, "department": level.department, "zone": level.zone, "reachable": level.id in distances} for level in levels]
    return serialise({"user": user, "entry_point": entry, "zone2_enabled": include_zone2, "reachable_level_ids": list(distances), "graph_levels": graph_levels, "funnel": funnel, "removed": removed, "pipeline_timing": timings, "candidate_set": final})
