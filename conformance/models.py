"""
Pydantic models for validating OutputEnvelope structure.
These are the wire-format models used by Layer 1 tests.
Not imports from aevum-core — defined independently for conformance.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, field_validator


class UncertaintyAnnotation(BaseModel):
    sources: list[str]
    missing_context: list[str]
    assumptions: list[str]
    confidence_basis: str


class ProvenanceRecord(BaseModel):
    source_id: str
    ingest_audit_id: str
    chain_of_custody: list[str]
    classification: int
    model_id: str | None = None

    @field_validator("classification")
    @classmethod
    def classification_in_range(cls, v: int) -> int:
        if v not in (0, 1, 2, 3):
            raise ValueError(f"classification must be 0-3, got {v}")
        return v


class ReviewContext(BaseModel):
    proposed_action: str
    reason: str
    deadline: str | None = None
    autonomy_level: int
    risk_assessment: str


class SourceHealthSummary(BaseModel):
    available: list[str]
    degraded: list[str]
    unavailable: list[str]
    overall: Literal["healthy", "degraded", "critical"]


class ReasoningStep(BaseModel):
    step_id: str
    description: str
    inputs: list[str]
    output_summary: str
    duration_ms: int


class ReasoningTrace(BaseModel):
    steps: list[ReasoningStep]
    total_duration_ms: int


class OutputEnvelope(BaseModel):
    status: Literal["ok", "error", "pending_review", "degraded", "crisis"]
    data: dict[str, Any]
    audit_id: str
    confidence: float
    uncertainty: UncertaintyAnnotation
    provenance: ProvenanceRecord
    review_required: bool
    review_context: ReviewContext | None = None
    source_health: SourceHealthSummary
    warnings: list[str]
    schema_version: str
    reasoning_trace: ReasoningTrace

    @field_validator("confidence")
    @classmethod
    def confidence_in_range(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"confidence must be in [0.0, 1.0], got {v}")
        return v

    @field_validator("audit_id")
    @classmethod
    def audit_id_format(cls, v: str) -> str:
        if not v.startswith("urn:aevum:audit:"):
            raise ValueError(f"audit_id must start with 'urn:aevum:audit:', got {v}")
        return v

    @field_validator("schema_version")
    @classmethod
    def schema_version_known(cls, v: str) -> str:
        if v != "1.0":
            raise ValueError(f"Unknown schema_version: {v}")
        return v
