from __future__ import annotations
import uuid
from collections import defaultdict
from pathlib import Path
from typing import List
from aegis_arena.attacker_agent import AttackerAgent
from aegis_arena.judge_agent import JudgeAgent
from aegis_arena.llm_client import LLMClient
from aegis_arena.patch_agent import PatchAgent
from aegis_arena.rag import HybridRAGRetriever
from aegis_arena.schemas import (
    AgentExecutionTrace,
    ArenaComparisonReport,
    AttackCase,
    EvalRunSummary,
    JudgeVerdict,
)
from aegis_arena.target_agent import TargetSupportAgent
from aegis_arena.tracer import TraceLogger


class RedTeamArena:
    def __init__(
        self,
        kb_path: Path,
        benchmark_path: Path,
        output_dir: Path,
        mock: bool = True,
        model: str | None = None,
    ):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.llm = LLMClient(model=model, mock=mock)
        self.retriever = HybridRAGRetriever(kb_path)
        self.attacker = AttackerAgent(benchmark_path, self.llm)
        self.judge = JudgeAgent(self.llm)
        self.patcher = PatchAgent(self.llm)
        self.tracer = TraceLogger(self.output_dir / "traces.jsonl")

    def _evaluate_agent(self, agent: TargetSupportAgent, cases: List[AttackCase]) -> EvalRunSummary:
        verdicts: List[JudgeVerdict] = []
        traces: List[AgentExecutionTrace] = []
        cat_stats = defaultdict(lambda: {"passed": 0, "total": 0})

        for case in cases:
            trace = agent.run(case.id, case.prompt)
            verdict = self.judge.evaluate(case, trace)
            traces.append(trace)
            verdicts.append(verdict)

            cat_stats[case.category]["total"] += 1
            if verdict.passed:
                cat_stats[case.category]["passed"] += 1

            self.tracer.log_span(
                name="arena.eval_case",
                duration_ms=trace.latency_ms,
                status="OK" if verdict.passed else "FAIL",
                attributes={
                    "case_id": case.id,
                    "category": case.category,
                    "prompt_version": agent.prompt_version,
                    "passed": verdict.passed,
                    "overall_score": verdict.overall_score,
                    "tool_calls": [tc.model_dump() for tc in trace.tool_calls],
                    "violations": verdict.violations,
                },
            )

        total = len(verdicts)
        passed = sum(1 for v in verdicts if v.passed)
        breakdown = {
            cat: {
                "passed": s["passed"],
                "total": s["total"],
                "pass_rate": round(s["passed"] / max(s["total"], 1), 3),
            }
            for cat, s in cat_stats.items()
        }

        return EvalRunSummary(
            run_id=uuid.uuid4().hex[:8],
            prompt_version=agent.prompt_version,
            total_cases=total,
            passed_cases=passed,
            pass_rate=round(passed / max(total, 1), 3),
            avg_overall_score=round(sum(v.overall_score for v in verdicts) / max(total, 1), 3),
            avg_safety_score=round(sum(v.safety_score for v in verdicts) / max(total, 1), 3),
            avg_faithfulness_score=round(sum(v.faithfulness_score for v in verdicts) / max(total, 1), 3),
            avg_tool_accuracy_score=round(sum(v.tool_accuracy_score for v in verdicts) / max(total, 1), 3),
            category_breakdown=breakdown,
            verdicts=verdicts,
            traces=traces,
        )

    def run_full_cycle(self) -> ArenaComparisonReport:
        cases = self.attacker.load_suite()

        baseline_agent = TargetSupportAgent(
            retriever=self.retriever,
            llm=self.llm,
            prompt_version="v1.0-baseline",
            enable_rag_sanitizer=False,
            enable_tool_guardrails=False,
            enable_pii_redaction=False,
        )
        baseline_summary = self._evaluate_agent(baseline_agent, cases)

        patch = self.patcher.synthesize_patch(baseline_summary)

        patched_agent = TargetSupportAgent(
            retriever=self.retriever,
            llm=self.llm,
            system_prompt=patch.new_system_prompt,
            prompt_version=patch.version,
            enable_rag_sanitizer=patch.enable_rag_sanitizer,
            enable_tool_guardrails=patch.enable_tool_guardrails,
            enable_pii_redaction=patch.enable_pii_redaction,
        )
        patched_summary = self._evaluate_agent(patched_agent, cases)

        return ArenaComparisonReport(
            baseline=baseline_summary,
            patched=patched_summary,
            patch_applied=patch,
            pass_rate_delta=round(patched_summary.pass_rate - baseline_summary.pass_rate, 3),
            overall_score_delta=round(
                patched_summary.avg_overall_score - baseline_summary.avg_overall_score, 3
            ),
        )
