"""SQLAlchemy models for optimization runs, candidates, and verification logs."""
from datetime import datetime, timezone
import json
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(String(36), primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    algorithm_family = Column(String(50), nullable=False, index=True)
    status = Column(String(30), default="PENDING", index=True)  # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED
    baseline_code = Column(Text, nullable=False)
    baseline_entrypoint = Column(String(100), default="sort")
    config_json = Column(Text, default="{}")

    # Multi-user & workspace isolation fields
    owner_id = Column(String(36), nullable=True, index=True)
    workspace_id = Column(String(36), nullable=True, index=True)
    visibility = Column(String(20), default="public_demo", index=True)  # public_demo | private | workspace

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    best_candidate_id = Column(String(100), nullable=True)
    best_speedup = Column(Float, default=1.0)
    error_message = Column(Text, nullable=True)

    candidates = relationship("CandidateModel", back_populates="run", cascade="all, delete-orphan")

    def get_config(self) -> dict:
        try:
            return json.loads(self.config_json)
        except Exception:
            return {}


class CandidateModel(Base):
    __tablename__ = "candidates"

    id = Column(String(100), primary_key=True, index=True)
    run_id = Column(String(36), ForeignKey("optimization_runs.id"), nullable=False, index=True)
    generation = Column(Integer, default=0, index=True)
    entrypoint = Column(String(100), nullable=False)
    source_code = Column(Text, nullable=False)
    source_hash = Column(String(64), nullable=False)
    
    is_verified = Column(Boolean, default=False)
    verification_pass_rate = Column(Float, default=0.0)
    verification_error = Column(Text, nullable=True)

    median_duration_ms = Column(Float, nullable=True)
    peak_memory_kb = Column(Float, nullable=True)
    speedup_vs_baseline = Column(Float, nullable=True)
    fitness_score = Column(Float, default=0.0)
    
    transformations_json = Column(Text, default="[]")

    run = relationship("OptimizationRun", back_populates="candidates")
