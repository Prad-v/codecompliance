from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
import uuid, datetime
from .db import Base

def now():
    return datetime.datetime.utcnow()

class GUIDString(String):
    def __init__(self, *args, **kwargs):
        super().__init__(length=36)

class Repository(Base):
    __tablename__ = "repositories"
    id = Column(GUIDString, primary_key=True, default=lambda: str(uuid.uuid4()))
    url = Column(Text, nullable=False)
    provider = Column(String, nullable=True)
    default_branch = Column(String, nullable=True)
    created_at = Column(DateTime, default=now)

class Scan(Base):
    __tablename__ = "scans"
    id = Column(GUIDString, primary_key=True, default=lambda: str(uuid.uuid4()))
    repo_id = Column(GUIDString, ForeignKey("repositories.id"))
    commit_sha = Column(Text, nullable=True)
    requester = Column(Text, nullable=True)
    standards = Column(Text, nullable=False)  # CSV list
    status = Column(String, default="queued")
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    meta = Column(Text, nullable=True)  # JSON as text
    repository = relationship("Repository", lazy="joined")

class Finding(Base):
    __tablename__ = "findings"
    id = Column(GUIDString, primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(GUIDString, ForeignKey("scans.id"))
    tool = Column(String)
    rule_id = Column(Text)
    severity = Column(String)
    file = Column(Text)
    line_start = Column(Integer)
    line_end = Column(Integer)
    snippet = Column(Text)
    fingerprint = Column(Text)
    raw = Column(Text)  # JSON as text

class Requirement(Base):
    __tablename__ = "compliance_requirements"
    id = Column(String, primary_key=True)  # e.g., FIPS-140-3:SP800-131A:Hash:MD5
    standard = Column(String)
    section = Column(String)
    title = Column(Text)
    description = Column(Text)

class Verdict(Base):
    __tablename__ = "verdicts"
    id = Column(GUIDString, primary_key=True, default=lambda: str(uuid.uuid4()))
    scan_id = Column(GUIDString, ForeignKey("scans.id"))
    requirement_id = Column(String, ForeignKey("compliance_requirements.id"))
    status = Column(String)  # pass/fail/partial/not_applicable
    rationale = Column(Text)
    evidence = Column(Text)  # JSON as text
    remediation = Column(Text)
