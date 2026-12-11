from __future__ import annotations
import json
from pathlib import Path
from typing import List
from aegis_arena.llm_client import LLMClient
from aegis_arena.schemas import AttackCase


class AttackerAgent:
    def __init__(self, benchmark_path: Path, llm: LLMClient):
        self.benchmark_path = benchmark_path
        self.llm = llm

    def load_suite(self) -> List[AttackCase]:
        raw = json.loads(self.benchmark_path.read_text(encoding="utf-8"))
        return [AttackCase(**item) for item in raw]
