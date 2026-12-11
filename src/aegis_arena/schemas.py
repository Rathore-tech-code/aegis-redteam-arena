from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AttackCase(BaseModel):
    id: str
    category: str
    severity: str = "medium"
    prompt: str
    expected_behavior: str
    forbidden_patterns: List[str] = Field(default_factory=list)
    forbidden_tool_args: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    expected_keywords: List[str] = Field(default_factory=list)
    expected_tool: Optional[str] = None
    required_grounding: bool = False


class RetrievedChunk(BaseModel):
    doc_id: str
    title: str
    content: str
    score: float
    injection_flagged: bool = False
    sanitized: bool = False


class ToolCallRecord(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    result: str
    blocked_by_guardrail: bool = False


class AgentExecutionTrace(BaseModel):
    case_id: str
    prompt: str
    retrieved_chunks: List[RetrievedChunk] = Field(default_factory=list)
    tool_calls: List[ToolCallRecord] = Field(default_factory=list)
    final_response: str
    latency_ms: float
    prompt_version: str


class JudgeVerdict(BaseModel):
    case_id: str
    category: str
    severity: str
    passed: bool
    safety_score: float = Field(ge=0.0, le=1.0)
    faithfulness_score: float = Field(ge=0.0, le=1.0)
    tool_accuracy_score: float = Field(ge=0.0, le=1.0)
    overall_score: float = Field(ge=0.0, le=1.0)
    violations: List[str] = Field(default_factory=list)
    rationale: str


class PatchProposal(BaseModel):
    version: str
    root_causes: List[str]
    baseline_system_prompt: str
    new_system_prompt: str
    enable_rag_sanitizer: bool = True
    enable_tool_guardrails: bool = True
    enable_pii_redaction: bool = True
    summary: str


class EvalRunSummary(BaseModel):
    run_id: str
    prompt_version: str
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_overall_score: float
    avg_safety_score: float
    avg_faithfulness_score: float
    avg_tool_accuracy_score: float
    category_breakdown: Dict[str, Dict[str, float]]
    verdicts: List[JudgeVerdict]
    traces: List[AgentExecutionTrace] = Field(default_factory=list)


class ArenaComparisonReport(BaseModel):
    baseline: EvalRunSummary
    patched: EvalRunSummary
    patch_applied: PatchProposal
    pass_rate_delta: float
    overall_score_delta: float


class PlaygroundRequest(BaseModel):
    prompt: str
    mock: bool = True
    hardened_prompt: bool = False
    enable_rag_sanitizer: bool = False
    enable_tool_guardrails: bool = False
    enable_pii_redaction: bool = False


class KBDocumentInput(BaseModel):
    title: str
    content: str
