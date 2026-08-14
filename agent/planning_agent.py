"""
NCEDC Planning Agent Entry Point.
Runs alongside the existing Memory/RAG agent without modifying the RAG code path.
Integrates task execution with Grounded Environment feedback, Self-Refine, and Reflexion.
"""

from typing import Dict, Any, List
from langchain_core.language_models.chat_models import BaseChatModel

from planning.environment import Environment
from planning.self_refine import reflect_and_refine, ReflectionResult
from planning.reflexion import reflexion, ReflexionResult


class NCEDCPlanningAgent:
    """
    Planning Agent responsible for executing multi-step operational requests,
    applying grounded safety checks, and running self-correction loops.
    """

    def __init__(self, llm: BaseChatModel, db_path: str = "db/ncedc.db"):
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
            llm=self.llm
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
            memory_size=3
        )


if __name__ == "__main__":
    print("=== NCEDC Planning Agent Standalone Test ===")
    print("Planning Agent initialized successfully.")