import json
from flask import Blueprint, request, jsonify, current_app
from app.db import SessionLocal
from app.models import Candidate, Interview, AnalysisResult
from app.analysis.baseline import run_baseline
from app.analysis.llm import run_llm

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _require_token(req) -> bool:
    token = req.headers.get("X-API-Token", "")
    return token == current_app.config.get("API_TOKEN", "dev-token")


@api_bp.post("/interview/submit")
def submit_interview():
    if not _require_token(request):
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(force=True)

    tg_user_id = str(payload["tg_user_id"])
    full_name = payload.get("full_name")
    answers = payload["answers"]  # dict

    with SessionLocal() as db:
        cand = db.query(Candidate).filter(Candidate.tg_user_id == tg_user_id).one_or_none()
        if not cand:
            cand = Candidate(tg_user_id=tg_user_id, full_name=full_name)
            db.add(cand)
            db.flush()

        # если интервью уже было — перезапишем (для прототипа)
        if cand.interview:
            db.delete(cand.interview)
            db.flush()

        interview = Interview(candidate_id=cand.id, raw_json=json.dumps(answers, ensure_ascii=False))
        db.add(interview)
        db.flush()

        baseline = run_baseline(answers)
        llm = run_llm(answers)

        res = AnalysisResult(
            interview_id=interview.id,
            baseline_json=json.dumps(baseline, ensure_ascii=False),
            llm_json=json.dumps(llm, ensure_ascii=False),
        )
        db.add(res)
        db.commit()

    return jsonify({"ok": True})
