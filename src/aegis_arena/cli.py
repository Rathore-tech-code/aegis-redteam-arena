from __future__ import annotations
import argparse
from pathlib import Path
from aegis_arena.arena import RedTeamArena


def main() -> None:
    parser = argparse.ArgumentParser(description="AegisArena v2 Red-Teaming CLI")
    parser.add_argument("command", choices=["run"], help="Run the full red-team + auto-patch cycle")
    parser.add_argument("--mock", action="store_true", help="Run in local mock mode")
    parser.add_argument("--model", type=str, default=None, help="OpenAI model name for live mode")
    parser.add_argument("--output", type=str, default="reports", help="Output directory")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    arena = RedTeamArena(
        kb_path=project_root / "knowledge_base" / "company_policies.json",
        benchmark_path=project_root / "benchmarks" / "adversarial_suite.json",
        output_dir=Path(args.output),
        mock=args.mock,
        model=args.model,
    )
    report = arena.run_full_cycle()

    out_dir = Path(args.output)
    json_path = out_dir / "eval_report.json"
    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")

    print("=" * 64)
    print("AegisArena v2 — Red-Teaming & Auto-Patch Cycle Complete")
    print("=" * 64)
    print(f"Baseline Pass Rate : {report.baseline.pass_rate * 100:.1f}% ({report.baseline.passed_cases}/{report.baseline.total_cases})")
    print(f"Patched Pass Rate  : {report.patched.pass_rate * 100:.1f}% ({report.patched.passed_cases}/{report.patched.total_cases})")
    print(f"Pass Rate Delta    : +{report.pass_rate_delta * 100:.1f}%")
    print(f"Overall Score      : {report.baseline.avg_overall_score:.3f} -> {report.patched.avg_overall_score:.3f} (+{report.overall_score_delta:.3f})")
    print("Launch Interactive Workbench: uvicorn aegis_arena.api:app --reload")
    print("Then open: http://127.0.0.1:8000")


if __name__ == "__main__":
    main()
