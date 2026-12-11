# AegisArena v2 — Interactive Adversarial Agent Red-Teaming Workbench

A full-stack, dynamic multi-agent red-teaming & auto-eval platform with:
- **Interactive Multi-Tab Web Workbench** (`http://127.0.0.1:8000`)
- **Slide-Over Trace Inspector** (Baseline vs. Patched response diff, retrieved BM25 RAG chunks, injection flags, and tool call logs)
- **Live Attack Playground** with real-time defense toggles (`Hardened Prompt`, `RAG Injection Sanitizer`, `Tool Guardrails`, `PII Redaction`)
- **Dynamic Hybrid RAG Knowledge Base** (inspect & inject new documents on the fly)
- **OpenAI Responses API** support + deterministic `--mock` mode

## Quickstart (Windows / macOS / Linux)
```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn aegis_arena.api:app --reload
```
Open **`http://127.0.0.1:8000`** in your browser!
