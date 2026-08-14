from dataclasses import dataclass
from langchain_core.language_models.chat_models import BaseChatModel


@dataclass
class SelfRefineResult:
    initial_draft: str
    critique: str
    revised_output: str


def self_refine(
    task: str,
    llm: BaseChatModel,
    rubric: str = "Ensure accuracy, safety rules compliance, and clear formatting."
) -> SelfRefineResult:
    """
    Self-Refine Engine: Single-draft generation, explicit rubric critique, and one revision.
    Ideal for lightweight sub-tasks where cross-trial memory is overkill.
    """
    # Step 1: Initial Draft
    draft_response = llm.invoke([
        ("system", "You are an assistant generating an initial solution for a sub-task."),
        ("human", f"Task: {task}\nProvide an initial solution.")
    ], temperature=0.2)
    initial_draft = str(draft_response.content).strip()

    # Step 2: Critique against Rubric
    critique_response = llm.invoke([
        ("system", f"You are a strict evaluator checking output against this rubric: {rubric}"),
        ("human", f"Task: {task}\nDraft Solution:\n{initial_draft}\n\nProvide a detailed critique. Point out missing details or rule violations.")
    ], temperature=0.1)
    critique = str(critique_response.content).strip()

    # Step 3: Revision
    revision_response = llm.invoke([
        ("system", "You are an expert agent revising a draft solution based on critique feedback."),
        ("human", f"Task: {task}\nOriginal Draft:\n{initial_draft}\nCritique:\n{critique}\n\nProduce the final revised solution.")
    ], temperature=0.2)
    revised_output = str(revision_response.content).strip()

    return SelfRefineResult(
        initial_draft=initial_draft,
        critique=critique,
        revised_output=revised_output
    )
