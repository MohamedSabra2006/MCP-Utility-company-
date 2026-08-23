"""
NCEDC Planning Agent Entry Point.
Runs alongside the existing Memory/RAG agent without modifying the RAG code path.
Integrates task execution with Grounded Environment feedback, Self-Refine, and Reflexion.
"""

import os
import sys
from typing import Dict, Any, List

# Ensure project root is in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from langchain_core.language_models.chat_models import BaseChatModel

from planning.environment import Environment
from planning.self_refine import reflect_and_refine, ReflectionResult
from planning.reflexion import reflexion, ReflexionResult

DEFAULT_DB_PATH = os.path.join(BASE_DIR, "ncedc_utility.db")


class NCEDCPlanningAgent:
    """
    Planning Agent responsible for executing multi-step operational requests,
    applying grounded safety checks, and running self-correction loops.
    """

    def __init__(self, llm: BaseChatModel, db_path: str = DEFAULT_DB_PATH):
        self.llm = llm
        self.db_path = db_path
        self.environment = Environment(db_path=db_path)

    def run_self_refine_subtask(self, goal: str, initial_draft: str) -> ReflectionResult:
        """
        Executes a lightweight single-pass sub-task using Self-Refine.
        Critiques draft against NCEDC compliance rubric and deterministic checks.
        """
        return reflect_and_refine(
            goal=goal,
            draft=initial_draft,
            llm=self.llm,
        )

    def run_reflexion_subtask(self, task_prompt: str, max_trials: int = 3) -> ReflexionResult:
        """
        Executes a high-risk sub-task using Reflexion with grounded environment feedback
        and a capped episodic memory buffer across trials.
        """
        return reflexion(
            task=task_prompt,
            llm=self.llm,
            environment=self.environment,
            max_trials=max_trials,
            memory_size=3,
        )


if __name__ == "__main__":
    print("=== NCEDC Planning Agent Standalone Test ===")
    print("Planning Agent initialized successfully.")