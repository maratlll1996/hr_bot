import json
from flask import Blueprint, render_template
from app.db import SessionLocal
from app.models import Candidate

admin_bp = Blueprint("admin", __name__)

@admin_bp.get("/")
def dashboard():
    with SessionLocal() as db:
        items = db.query(Candidate).order_by(Candidate.created_at.desc()).all()
    return render_template("dashboard.html", items=items)

@admin_bp.get("/candidate/<int:candidate_id>")
def candidate_view(candidate_id: int):
    with SessionLocal() as db:
        cand = db.get(Candidate, candidate_id)
        interview = cand.interview if cand else None
        analysis = interview.analysis if interview else None

    answers_pretty = json.dumps(answers, ensure_ascii=False, indent=2)
    baseline_pretty = json.dumps(baseline, ensure_ascii=False, indent=2)
    llm_pretty = json.dumps(llm, ensure_ascii=False, indent=2)

    return render_template(
    "candidate.html",
    cand=cand,
    answers_pretty=answers_pretty,
    baseline_pretty=baseline_pretty,
    llm_pretty=llm_pretty,
)
