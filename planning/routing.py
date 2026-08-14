from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List


class PlanningStrategy(Enum):
    PLAN_AND_SOLVE = "Plan-and-Solve (PS)"
    TREE_OF_THOUGHTS = "Tree of Thoughts (ToT)"
    LATS = "Language Agent Tree Search (LATS)"


@dataclass
class SubTask:
    """Represents a sub-task with metadata defining its execution 'shape'."""
    task_id: str
    title: str
    description: str
    has_multiple_paths: bool = False
    requires_environment_feedback: bool = False
    is_high_risk: bool = False
    is_linear_sequence: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RoutingDecision:
    """Encapsulates the router's decision and justification."""
    task_id: str
    selected_strategy: PlanningStrategy
    justification: str


class SubTaskRouter:
    """
    Analyzes sub-task characteristics ('shape') and routes them 
    to the optimal planning algorithm (PS, ToT, or LATS).
    """

    def analyze_and_route(self, task: SubTask) -> RoutingDecision:
        """
        Determines the optimal planning engine based on task traits:
        1. LATS -> Live environment/tool simulation feedback strictly required.
        2. ToT  -> Multi-option paths requiring static rubric scoring and pruning.
        3. PS   -> Single-path, deterministic, linear step-by-step procedures.
        """
        # Rule 1: Live environment/tool simulation feedback strictly required -> LATS
        if task.requires_environment_feedback:
            strategy = PlanningStrategy.LATS
            reason = (
                "Task requires live environment simulation feedback "
                "(MCTS + tool observations + backpropagation required)."
            )

        # Rule 2: Multi-option evaluation & rubric search -> ToT
        elif task.has_multiple_paths:
            strategy = PlanningStrategy.TREE_OF_THOUGHTS
            reason = (
                "Task requires evaluating alternative ordering paths, "
                "scoring against rubrics, and pruning bad branches before execution."
            )

        # Rule 3: Single-path linear steps -> Plan-and-Solve
        else:
            strategy = PlanningStrategy.PLAN_AND_SOLVE
            reason = (
                "Task is a linear, well-defined procedural sequence. "
                "Plan-and-Solve provides lowest latency and zero search overhead."
            )

        return RoutingDecision(
            task_id=task.task_id,
            selected_strategy=strategy,
            justification=reason
        )


# =====================================================================
# REAL-WORLD TEST CASE: Grid Storm Recovery Pipeline
# =====================================================================

if __name__ == "__main__":
    router = SubTaskRouter()

    # Define 3 sub-tasks representing different execution shapes
    grid_subtasks: List[SubTask] = [
        SubTask(
            task_id="TASK-01",
            title="Inspect Auxiliary Generator Oil & Fuel Levels",
            description="Run standard 5-step maintenance checklist for Backup Generator #3.",
            has_multiple_paths=False,
            requires_environment_feedback=False,
            is_high_risk=False,
            is_linear_sequence=True
        ),
        SubTask(
            task_id="TASK-02",
            title="Prioritize Substation Feeder Restoration Sequence",
            description="15 substations down; select optimal 3 feeders to restore first based on hospital, water, and home priorities.",
            has_multiple_paths=True,
            requires_environment_feedback=False,
            is_high_risk=True,
            is_linear_sequence=False
        ),
        SubTask(
            task_id="TASK-03",
            title="Reroute Grid Power During Overload",
            description="Execute multi-tool switching sequence to shift 25 MW load from Substation A to Substation B during heatwave.",
            has_multiple_paths=True,
            requires_environment_feedback=True,
            is_high_risk=True,
            is_linear_sequence=False
        )
    ]

    print("=" * 85)
    print("🚦 SUB-TASK ROUTING ENGINE (planning/router.py)")
    print("=" * 85)

    for task in grid_subtasks:
        decision = router.analyze_and_route(task)
        
        print(f"\n[Sub-Task ID: {task.task_id}] {task.title}")
        print(f" ├── Shape Attributes: Multi-Path={task.has_multiple_paths} | EnvFeedback={task.requires_environment_feedback} | HighRisk={task.is_high_risk}")
        print(f" ├── 🔀 Routed To: {decision.selected_strategy.value}")
        print(f" └── 📝 Justification: {decision.justification}")

    print("\n" + "=" * 85)
    print("✅ ROUTING COMPLETE: All tasks mapped to optimal planning engines.")
    print("=" * 85)