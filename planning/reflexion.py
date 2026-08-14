from dataclasses import dataclass
from langchain_core.language_models.chat_models import BaseChatModel
from .models import EnvironmentFeedback
from .environment import Environment


@dataclass
class ReflexionTrial:
    number: int
    attempt: str
    feedback: EnvironmentFeedback
    reflection: str | None = None


@dataclass
class ReflexionResult:
    success: bool
    output: str
    trials: list[ReflexionTrial]
    memory: list[str]


def reflexion(
    task: str,
    llm: BaseChatModel,
    environment: Environment,
    max_trials: int = 3,
    memory_size: int = 3,
) -> ReflexionResult:
    """
    Reflexion Engine: Executes a task across multiple trials, storing verbal reflections 
    from environment feedback into an episodic memory buffer for continuous learning.
    """
    if max_trials < 1 or memory_size < 1:
        raise ValueError("max_trials and memory_size must be positive")
        
    memory: list[str] = []
    trials: list[ReflexionTrial] = []
    best_attempt = ""
    best_score = -1.0

    for number in range(1, max_trials + 1):
        recalled = "\n".join(f"- {item}" for item in memory[-memory_size:]) or "- No prior trials."
        
        response = llm.invoke([
            ("system", "You are the acting agent in an enterprise Reflexion loop. Attempt the entire task again."),
            ("human", f"""Task: {task}
Episodic memory from previous failed trials:
{recalled}

Produce the complete deliverable. Apply remembered lessons without discussing them."""),
        ], temperature=0.2)

        attempt = response.content
        if not isinstance(attempt, str) or not attempt.strip():
            raise RuntimeError("The chat model returned an empty or unsupported response")
        attempt = attempt.strip()

        # Evaluate attempt against the grounded environment
        feedback = environment.evaluate_action("general_task", {"reason": attempt, "inspector_note": attempt})
        trial = ReflexionTrial(number=number, attempt=attempt, feedback=feedback)

        if feedback.score > best_score:
            best_attempt, best_score = attempt, feedback.score

        if feedback.success:
            trials.append(trial)
            return ReflexionResult(True, attempt, trials, memory[-memory_size:])

        # Verbal reflection step on failure
        response = llm.invoke([
            ("system", "Generate a concise first-person Reflexion memory regarding domain safety and compliance rules."),
            ("human", f"""Task: {task}
Failed attempt:
{attempt}

External environment feedback (score {feedback.score}):
- {feedback.feedback}

State what I did wrong and the specific strategy I should use next trial. Start with 'I'."""),
        ], temperature=0.2)

        reflection = response.content
        if not isinstance(reflection, str) or not reflection.strip():
            raise RuntimeError("The chat model returned an empty or unsupported response")
        reflection = reflection.strip()
        
        trial.reflection = reflection
        trials.append(trial)
        memory.append(reflection)

    return ReflexionResult(False, best_attempt, trials, memory[-memory_size:])
