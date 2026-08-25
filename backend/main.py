from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from .pipeline import run_pipeline
from .seed import USERS
from .repository import SupabaseRepository

app = FastAPI(title="BRAHMO Rules Engine", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["GET"], allow_headers=["*"])

def repository(): return SupabaseRepository() if SupabaseRepository.configured() else None

@app.get("/health")
def health(): return {"status": "ok", "llm_calls": 0, "data_source": "supabase" if repository() else "fixture"}

@app.get("/users")
def list_users():
    source = repository()
    return source.users() if source else USERS

@app.get("/pipeline/{user_id}")
def pipeline(user_id: str, zone2: bool = Query(True)):
    source = repository(); active_users = source.users() if source else USERS
    if not any(user.id == user_id for user in active_users): raise HTTPException(404, "User not found")
    if not source: return run_pipeline(user_id, include_zone2=zone2)
    active_levels = source.levels()
    return run_pipeline(user_id, include_zone2=zone2, users=active_users, levels=active_levels, nodes=[], database_filter=source.filter_candidates)
