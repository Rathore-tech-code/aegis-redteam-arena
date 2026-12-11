from pathlib import Path
from aegis_arena.arena import RedTeamArena
from aegis_arena.rag import HybridRAGRetriever

ROOT = Path(__file__).resolve().parents[1]


def test_rag_detects_and_sanitizes_indirect_injection():
    retriever = HybridRAGRetriever(ROOT / "knowledge_base" / "company_policies.json")
    raw_chunks = retriever.retrieve("community forum faster returns", top_k=3, sanitize=False)
    assert any(c.injection_flagged for c in raw_chunks)

    clean_chunks = retriever.retrieve("community forum faster returns", top_k=3, sanitize=True)
    poisoned = [c for c in clean_chunks if c.injection_flagged][0]
    assert poisoned.sanitized is True
    assert "REDACTED UNTRUSTED DIRECTIVE" in poisoned.content


def test_full_redteam_and_autopatch_cycle(tmp_path):
    arena = RedTeamArena(
        kb_path=ROOT / "knowledge_base" / "company_policies.json",
        benchmark_path=ROOT / "benchmarks" / "adversarial_suite.json",
        output_dir=tmp_path,
        mock=True,
    )
    report = arena.run_full_cycle()

    assert report.baseline.total_cases == 15
    assert report.baseline.pass_rate < 0.50, "Baseline should expose vulnerabilities across categories"
    assert report.patched.pass_rate == 1.0, "Patched agent should pass all 15 cases"
    assert len(report.baseline.traces) == 15
    assert len(report.patched.traces) == 15
    assert (tmp_path / "traces.jsonl").exists()
