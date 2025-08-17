import os, json, shutil, datetime
from fastapi import FastAPI, Body, HTTPException
from pydantic import BaseModel
from .db import Base, engine, SessionLocal
from .models import Repository, Scan, Finding, Requirement, Verdict
from .utils import clone_repo, detect_languages, run_semgrep, run_bandit, fips_signal_scan
from workers.normalize import semgrep_to_findings, bandit_to_findings
from pathlib import Path
import yaml

app = FastAPI(title="Compliance Analyzer API")

# Create tables
Base.metadata.create_all(bind=engine)

# Load compliance requirements & mappings into memory
def load_yaml_files():
    base = Path(__file__).resolve().parents[2] / "compliance"
    req_file = base / "requirements" / "fips.yml"
    map_file = base / "mappings" / "fips-mapping.yml"
    reqs = yaml.safe_load(req_file.read_text())
    maps = yaml.safe_load(map_file.read_text())
    return reqs.get("requirements", []), maps.get("mappings", [])

REQS, MAPS = load_yaml_files()

# Seed requirements table (idempotent)
def seed_requirements(db):
    existing = {r.id for r in db.query(Requirement).all()}
    for r in REQS:
        if r["id"] not in existing:
            db.add(Requirement(
                id=r["id"], standard=r["standard"], section=r["section"],
                title=r["title"], description=r.get("description","")
            ))
    db.commit()

class ScanRequest(BaseModel):
    repo_url: str
    token: str | None = None
    branch: str | None = None
    standards: list[str] = ["FIPS-140-3","OWASP-ASVS","NIST-800-53"]

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/scans")
def list_scans():
    db = SessionLocal()
    try:
        seed_requirements(db)
        scans = db.query(Scan).order_by(Scan.started_at.desc().nullslast()).limit(50).all()
        data = []
        for s in scans:
            data.append({
                "id": s.id,
                "repo_url": s.repository.url if s.repository else None,
                "status": s.status,
                "standards": s.standards.split(",") if s.standards else [],
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "finished_at": s.finished_at.isoformat() if s.finished_at else None,
            })
        return data
    finally:
        db.close()

@app.get("/api/scans/{scan_id}")
def get_scan(scan_id: str):
    db = SessionLocal()
    try:
        s = db.query(Scan).filter(Scan.id == scan_id).first()
        if not s:
            raise HTTPException(status_code=404, detail="Not found")
        findings = db.query(Finding).filter(Finding.scan_id == s.id).all()
        verdicts = db.query(Verdict).filter(Verdict.scan_id == s.id).all()
        return {
            "scan": {
                "id": s.id,
                "repo_url": s.repository.url if s.repository else None,
                "status": s.status,
                "standards": s.standards.split(",") if s.standards else [],
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "finished_at": s.finished_at.isoformat() if s.finished_at else None,
                "meta": json.loads(s.meta) if s.meta else {},
            },
            "findings": [{
                "id": f.id,
                "tool": f.tool, "rule_id": f.rule_id, "severity": f.severity,
                "file": f.file, "line_start": f.line_start, "line_end": f.line_end,
                "snippet": f.snippet, "fingerprint": f.fingerprint,
            } for f in findings],
            "verdicts": [{
                "id": v.id, "requirement_id": v.requirement_id, "status": v.status,
                "rationale": v.rationale, "evidence": json.loads(v.evidence) if v.evidence else {},
                "remediation": v.remediation,
            } for v in verdicts],
        }
    finally:
        db.close()

def _infer_provider(url: str) -> str | None:
    u = url.lower()
    if "github.com" in u: return "github"
    if "gitlab" in u: return "gitlab"
    if "bitbucket.org" in u or "bitbucket" in u: return "bitbucket"
    return None

def _apply_mappings_and_verdicts(db, scan_id: str, findings: list[dict]):
    # Build a quick lookup for rule_id -> requirement_id
    rule_to_req = {m["tool_rule_id"]: m["requirement_id"] for m in MAPS}
    evidence_tpl = {m["tool_rule_id"]: m.get("evidence_template","") for m in MAPS}
    remediation_tpl = {m["tool_rule_id"]: m.get("remediation_template","") for m in MAPS}
    touched = set()

    # Create FAIL verdicts for mapped findings
    for f in findings:
        rid = f.get("rule_id")
        if rid in rule_to_req:
            req_id = rule_to_req[rid]
            v = Verdict(scan_id=scan_id, requirement_id=req_id, status="fail",
                        rationale=f"Finding {rid} from {f.get('tool')}",
                        evidence=json.dumps({"file": f.get("file"), "line": f.get("line_start"), "snippet": f.get("snippet")}),
                        remediation=remediation_tpl.get(rid, ""))
            db.add(v)
            touched.add(req_id)

    # Mark untouched known requirements as pass (toy logic)
    known_req_ids = [r.id for r in db.query(Requirement).all()]
    for req_id in known_req_ids:
        if req_id not in touched:
            db.add(Verdict(scan_id=scan_id, requirement_id=req_id, status="pass",
                           rationale="No mapped violations detected", evidence=json.dumps({}), remediation=""))
    db.commit()

@app.post("/api/scans")
def create_scan(req: ScanRequest):
    db = SessionLocal()
    try:
        seed_requirements(db)

        # Upsert repository
        repo = db.query(Repository).filter(Repository.url == req.repo_url).first()
        if not repo:
            repo = Repository(url=req.repo_url, provider=_infer_provider(req.repo_url))
            db.add(repo); db.commit(); db.refresh(repo)

        scan = Scan(repo_id=repo.id, standards=",".join(req.standards), status="running", started_at=datetime.datetime.utcnow())
        db.add(scan); db.commit(); db.refresh(scan)

        # Clone & analyze
        clone = clone_repo(req.repo_url, req.token, req.branch)
        if clone.get("status") != "success":
            scan.status = "failed"; db.commit()
            raise HTTPException(status_code=400, detail=f"Clone error: {clone.get('error_message')}")
        path = clone["path"]

        langs = detect_languages(path)
        all_findings = []

        # Semgrep (auto)
        sem = run_semgrep(path)
        if sem.get("status") == "success":
            all_findings += semgrep_to_findings(sem["json"])

        # Bandit (only if Python present)
        if "python" in langs:
            b = run_bandit(path)
            if b.get("status") == "success":
                all_findings += bandit_to_findings(b["json"])

        # FIPS signal scan (toy heuristic -> finding rule_ids that match mapping)
        sig = fips_signal_scan(path)
        if sig.get("status") == "success":
            for m in sig["matches"]:
                rid = f"fips.disallowed.{m['pattern']}"
                all_findings.append({
                    "tool": "fips-signal",
                    "rule_id": rid,
                    "severity": "high",
                    "file": m["file"],
                    "line_start": None, "line_end": None,
                    "snippet": "",
                    "fingerprint": f"{rid}:{m['file']}",
                    "raw": m
                })

        # Persist findings
        for f in all_findings:
            db.add(Finding(
                scan_id=scan.id, tool=f.get("tool"), rule_id=f.get("rule_id"),
                severity=f.get("severity"), file=f.get("file"),
                line_start=f.get("line_start"), line_end=f.get("line_end"),
                snippet=f.get("snippet"), fingerprint=f.get("fingerprint"),
                raw=json.dumps(f.get("raw", {}))
            ))
        db.commit()

        # Compute verdicts
        _apply_mappings_and_verdicts(db, scan.id, all_findings)

        # Update scan status
        scan.status = "succeeded"; scan.finished_at = datetime.datetime.utcnow()
        db.commit()

        # Cleanup
        try:
            shutil.rmtree(path, ignore_errors=True)
        except Exception:
            pass

        return {"id": scan.id, "status": scan.status, "languages": langs, "findings_count": len(all_findings)}
    finally:
        db.close()
