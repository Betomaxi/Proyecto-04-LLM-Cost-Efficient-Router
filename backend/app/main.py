import csv
import hashlib
import hmac
import io
import json
import secrets
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.db import Base, SessionLocal, engine, get_db
from app.models import AppSetting, BenchmarkResult, RequestHistory, User
from app.schemas import BenchmarkInput, ChatInput, Credentials, SettingsUpdate
from app.services import calculate_metrics, process_chat, request_to_dict, run_benchmark
from app.settings_store import (
    DEFAULT_SETTINGS,
    get_app_settings,
    migrate_legacy_model_defaults,
    save_app_settings,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for key, value in DEFAULT_SETTINGS.items():
            if db.get(AppSetting, key) is None:
                db.add(AppSetting(key=key, value=json.dumps(value)))
        migrate_legacy_model_defaults(db)
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="llm_router_session",
    same_site="lax",
    https_only=False,
    max_age=60 * 60 * 24 * 7,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    if not isinstance(user_id, int):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    user = db.get(User, user_id)
    if user is None:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Session is no longer valid. Sign in again.")
    return user


def user_payload(user: User) -> dict[str, Any]:
    return {"id": user.id, "username": user.username, "created_at": user.created_at.isoformat()}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "llm-router"}


@app.post("/api/auth/register", status_code=201)
def register(payload: Credentials, request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    username = payload.username.strip().lower()
    existing = db.scalar(select(User).where(User.username == username))
    if existing is not None:
        raise HTTPException(status_code=409, detail="That username is already registered.")
    user = User(username=username, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    request.session.clear()
    request.session["user_id"] = user.id
    return {"user": user_payload(user)}


@app.post("/api/auth/login")
def login(payload: Credentials, request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    username = payload.username.strip().lower()
    user = db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Username or password is incorrect.")
    request.session.clear()
    request.session["user_id"] = user.id
    return {"user": user_payload(user)}


@app.post("/api/auth/logout")
def logout(request: Request, user: User = Depends(current_user)) -> dict[str, str]:
    request.session.clear()
    return {"status": "signed out"}


@app.get("/api/auth/me")
def me(request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    user_id = request.session.get("user_id")
    if not isinstance(user_id, int):
        return {"user": None}
    user = db.get(User, user_id)
    if user is None:
        request.session.clear()
        return {"user": None}
    return {"user": user_payload(user)}


@app.get("/api/settings")
def read_settings(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    values = get_app_settings(db)
    return {
        **values,
        "provider_credentials": {
            "gemini_api": bool(settings.google_api_key),
            "vertex_ai": bool(settings.google_cloud_project),
        },
        "ollama_base_url": settings.ollama_base_url,
    }


@app.patch("/api/settings")
def update_settings(
    payload: SettingsUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Provide at least one setting to update.")
    values = save_app_settings(db, updates)
    return {
        **values,
        "provider_credentials": {
            "gemini_api": bool(settings.google_api_key),
            "vertex_ai": bool(settings.google_cloud_project),
        },
        "ollama_base_url": settings.ollama_base_url,
    }


@app.post("/api/chat")
async def chat(
    payload: ChatInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if len(payload.prompt) > settings.max_prompt_chars:
        raise HTTPException(
            status_code=413,
            detail=f"Prompt exceeds the configured {settings.max_prompt_chars}-character limit.",
        )
    row = await process_chat(db, user.id, payload)
    if row.status != "completed":
        raise HTTPException(
            status_code=502,
            detail={"message": row.error_message, "request_id": row.id},
        )
    return request_to_dict(row)


@app.get("/api/history")
def history(
    limit: int = 100,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    if not 1 <= limit <= 500:
        raise HTTPException(status_code=422, detail="History limit must be between 1 and 500.")
    rows = db.scalars(
        select(RequestHistory)
        .where(RequestHistory.user_id == user.id)
        .order_by(RequestHistory.created_at.desc())
        .limit(limit)
    )
    return [request_to_dict(row) for row in rows]


@app.delete("/api/history/{request_id}", status_code=204)
def delete_history_item(
    request_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    row = db.get(RequestHistory, request_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="History item not found.")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


@app.delete("/api/history", status_code=204)
def clear_history(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    rows = list(db.scalars(select(RequestHistory).where(RequestHistory.user_id == user.id)))
    for row in rows:
        db.delete(row)
    db.commit()
    return Response(status_code=204)


@app.get("/api/history/export")
def export_history(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    rows = list(
        db.scalars(
            select(RequestHistory)
            .where(RequestHistory.user_id == user.id)
            .order_by(RequestHistory.created_at.asc())
        )
    )
    output = io.StringIO()
    fields = [
        "id",
        "prompt",
        "response",
        "requested_tier",
        "routed_tier",
        "effective_tier",
        "requested_provider",
        "effective_provider",
        "model",
        "input_tokens",
        "output_tokens",
        "thought_tokens",
        "thoughts",
        "billable_output_tokens",
        "thinking_ratio_percent",
        "latency_ms",
        "estimated_cost_usd",
        "fallback_used",
        "status",
        "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: request_to_dict(row)[key] for key in fields})
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="router-history.csv"'},
    )


@app.get("/api/metrics")
def metrics(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    return calculate_metrics(db, user.id)


@app.post("/api/benchmarks/run")
async def benchmark(
    payload: BenchmarkInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return await run_benchmark(db, user.id, payload.judge_provider, payload.judge_model)


@app.get("/api/benchmarks/latest")
def latest_benchmark(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any] | None:
    from app.models import BenchmarkRun

    run = db.scalar(
        select(BenchmarkRun)
        .where(BenchmarkRun.user_id == user.id)
        .order_by(BenchmarkRun.started_at.desc())
    )
    if run is None:
        return None

    def serialize_result(result: BenchmarkResult) -> dict[str, Any]:
        request_row = db.get(RequestHistory, result.request_id) if result.request_id else None
        return {
            "case_name": result.case_name,
            "expected_tier": result.expected_tier,
            "routed_tier": result.routed_tier,
            "routing_correct": result.routed_tier == result.expected_tier,
            "request": request_to_dict(request_row) if request_row is not None else None,
            "judge_provider": result.judge_provider,
            "judge_model": result.judge_model,
            "judge_input_tokens": result.judge_input_tokens,
            "judge_output_tokens": result.judge_output_tokens,
            "judge_thought_tokens": result.judge_thought_tokens,
            "judge_thoughts": result.judge_thoughts,
            "judge_score": result.judge_score,
            "judge_rationale": result.judge_rationale,
            "judge_error": result.judge_error,
            "judge_cost_usd": result.judge_cost_usd,
            "judged_at": result.judged_at.isoformat() if result.judged_at else None,
        }

    return {
        "id": run.id,
        "total_cases": run.total_cases,
        "routing_accuracy": run.routing_accuracy,
        "judge_provider": run.judge_provider,
        "judge_model": run.judge_model,
        "started_at": run.started_at.isoformat(),
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "results": [serialize_result(result) for result in run.results],
    }


