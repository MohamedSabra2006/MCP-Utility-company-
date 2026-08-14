from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Any, Dict, List, Tuple


class SearchStrategy(Enum):
    BFS = "BFS"
    DFS = "DFS"


@dataclass
class ThoughtNode:
    """Represents a candidate restoration branch in the ToT search tree."""
    node_id: str
    thought: str
    parent_id: str = None
    score: float = 0.0  # Normalized evaluation score (0.0 - 1.0)
    state: Dict[str, Any] = field(default_factory=dict)
    children: List['ThoughtNode'] = field(default_factory=list)


class TreeOfThoughtsEngine:
    """
    Tree of Thoughts (ToT) Engine.
    Explores multi-option decision spaces using BFS/DFS search with 
    rubric-based self-evaluation and low-score branch pruning.
    """
    def __init__(self, task_name: str, prune_threshold: float = 0.65):
        self.task_name = task_name
        self.prune_threshold = prune_threshold
        self.root = ThoughtNode(node_id="Root", thought="Initial Outage State", score=1.0)

    def generate_candidates(
        self,
        parent: ThoughtNode,
        generator_fn: Callable[[ThoughtNode], List[Tuple[str, Dict[str, Any]]]]
    ) -> List[ThoughtNode]:
        """Generates candidate restoration branches from a parent node."""
        candidates = []
        raw_branches = generator_fn(parent)

        for idx, (thought_text, state_data) in enumerate(raw_branches, 1):
            child_id = f"{parent.node_id}.{idx}" if parent.node_id != "Root" else f"Branch_{chr(64 + idx)}"
            node = ThoughtNode(
                node_id=child_id,
                thought=thought_text,
                parent_id=parent.node_id,
                state=state_data
            )
            candidates.append(node)
            parent.children.append(node)

        return candidates

    def evaluate_candidates(
        self,
        candidates: List[ThoughtNode],
        evaluator_fn: Callable[[ThoughtNode], float]
    ):
        """Scores candidate branches against the evaluation rubric."""
        for candidate in candidates:
            candidate.score = evaluator_fn(candidate)

    def search_bfs(
        self,
        generator_fn: Callable[[ThoughtNode], List[Tuple[str, Dict[str, Any]]]],
        evaluator_fn: Callable[[ThoughtNode], float],
        max_depth: int = 1
    ) -> ThoughtNode:
        """Executes Breadth-First Search (BFS) with evaluation and branch pruning."""
        print("=" * 75)
        print(f"🌳 TREE OF THOUGHTS (BFS Search) FOR [{self.task_name}]")
        print(f"Prune Score Threshold: {self.prune_threshold}")
        print("=" * 75)

        current_level = [self.root]

        for depth in range(1, max_depth + 1):
            print(f"\n--- Decision Depth {depth} ---")
            next_level = []

            for parent in current_level:
                candidates = self.generate_candidates(parent, generator_fn)
                self.evaluate_candidates(candidates, evaluator_fn)

                for child in candidates:
                    state = child.state
                    print(f"\n[Branch {child.node_id}] {child.thought}")
                    print(f"   ├── Features: Hospital={state.get('powers_hospital')}, "
                          f"WaterPlant={state.get('powers_water_plant')}, "
                          f"Homes={state.get('homes_powered')}")
                    print(f"   ├── Evaluated Score: {child.score:.2f}")

                    if child.score >= self.prune_threshold:
                        print(f"   └── RESULT: ✅ KEPT (Exceeds threshold {self.prune_threshold})")
                        next_level.append(child)
                    else:
                        print(f"   └── RESULT: ❌ PRUNED (Reason: {state.get('prune_reason')})")

            if not next_level:
                print("\n⚠️ All branches pruned! Falling back to highest-scoring candidate.")
                next_level = candidates

            current_level = next_level

        best_node = max(current_level, key=lambda n: n.score)
        
        print("\n" + "=" * 75)
        print(f"🏆 SELECTED OPTIMAL RESTORATION PATH: [{best_node.node_id}]")
        print(f"   Plan: {best_node.thought}")
        print(f"   Final Score: {best_node.score:.2f}")
        print("=" * 75)
        return best_node


# =====================================================================
# REAL-WORLD TEST CASE: Post-Storm Power Restoration Order
# =====================================================================

def generator_storm_restoration(parent: ThoughtNode) -> List[Tuple[str, Dict[str, Any]]]:
    """Generates 3 competing restoration sequencing strategies."""
    return [
        (
            "Branch A: Priority restoration of downtown Commercial District Feeder-1 first.",
            {
                "powers_hospital": False,
                "powers_water_plant": False,
                "homes_powered": 150,
                "commercial_units": 450,
                "prune_reason": "Leaves regional hospital running on emergency generator power."
            }
        ),
        (
            "Branch B: Restore highest customer density residential zone (Substation Feeder-9) first.",
            {
                "powers_hospital": False,
                "powers_water_plant": False,
                "homes_powered": 2000,
                "commercial_units": 0,
                "prune_reason": "Restores 2,000 homes, but delays critical water treatment plant restoration."
            }
        ),
        (
            "Branch C: Restore Critical Infrastructure Substation Feeder-4 first.",
            {
                "powers_hospital": True,
                "powers_water_plant": True,
                "homes_powered": 800,
                "commercial_units": 50,
                "prune_reason": None
            }
        ),
    ]


def evaluator_storm_restoration(node: ThoughtNode) -> float:
    """
    Evaluates restoration strategies based on critical infrastructure safety rules:
    - Regional Hospital = +0.45
    - Water Treatment Plant = +0.35
    - Customer Homes = +0.0001 per home (up to +0.20)
    """
    state = node.state
    score = 0.0

    if state.get("powers_hospital"):
        score += 0.45

    if state.get("powers_water_plant"):
        score += 0.35

    homes = state.get("homes_powered", 0)
    score += min(0.20, homes * 0.0001)

    return round(score, 2)


# =====================================================================
# RUNNING THE TEST
# =====================================================================
if __name__ == "__main__":
    tot_engine = TreeOfThoughtsEngine(
        task_name="Neighborhood Power Restoration Sequencing",
        prune_threshold=0.70  # Requires >0.70 score to survive pruning
    )

    # Execute ToT Search
    selected_plan = tot_engine.search_bfs(
        generator_fn=generator_storm_restoration,
        evaluator_fn=evaluator_storm_restoration,
        max_depth=1
    )