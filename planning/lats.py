import math
from dataclasses import dataclass, field
from typing import Callable, Any, Dict, List, Optional, Tuple


@dataclass
class LATSNode:
    """Represents a node in the Monte Carlo Tree Search (MCTS) graph."""
    node_id: str
    action: str
    parent: Optional['LATSNode'] = None
    children: List['LATSNode'] = field(default_factory=list)
    visits: int = 0
    value: float = 0.0  # Cumulative reward Q
    state: Dict[str, Any] = field(default_factory=dict)
    reflection: str = ""

    @property
    def mean_value(self) -> float:
        """Returns the average score Q / N for this node."""
        return self.value / self.visits if self.visits > 0 else 0.0

    def uct_score(self, c_param: float = 1.414) -> float:
        """Calculates Upper Confidence Bound applied to Trees (UCT)."""
        if self.visits == 0:
            return float('inf')  # Unvisited nodes are prioritized for exploration
        if not self.parent or self.parent.visits == 0:
            return self.mean_value
        
        exploitation = self.mean_value
        exploration = c_param * math.sqrt(math.log(self.parent.visits) / self.visits)
        return exploitation + exploration


class LATSEngine:
    """
    Language Agent Tree Search (LATS) Engine.
    Combines Monte Carlo Tree Search (MCTS) with grounded simulator feedback,
    verbal reflections on failure states, and backpropagation.
    """
    def __init__(self, task_name: str, exploration_weight: float = 1.414):
        self.task_name = task_name
        self.exploration_weight = exploration_weight
        self.root = LATSNode(
            node_id="Root",
            action="Initial Heatwave State: Substation A Overheating (98% Capacity)",
            state={"substation_a_capacity": 0.98}
        )
        self.node_counter = 0

    def select(self, node: LATSNode) -> LATSNode:
        """Phase 1: Selection - Traverses down the search tree using UCT score."""
        current = node
        while current.children:
            current = max(current.children, key=lambda child: child.uct_score(self.exploration_weight))
        return current

    def expand(
        self,
        node: LATSNode,
        generator_fn: Callable[[LATSNode], List[Tuple[str, Dict[str, Any]]]]
    ) -> List[LATSNode]:
        """Phase 2: Expansion - Generates new candidate action sequences."""
        if node.visits == 0 and node != self.root:
            return [node]  # If current node is unvisited, simulate it first

        raw_actions = generator_fn(node)
        for action_text, new_state in raw_actions:
            self.node_counter += 1
            child_node = LATSNode(
                node_id=f"Branch_{chr(64 + self.node_counter)}",
                action=action_text,
                parent=node,
                state=new_state
            )
            node.children.append(child_node)

        return node.children

    def simulate_and_reflect(
        self,
        node: LATSNode,
        simulator_fn: Callable[[LATSNode], Tuple[float, str, str]]
    ) -> float:
        """Phase 3: Simulation & Reflection - Evaluates grid feedback & generates reflections."""
        reward, observation, reflection = simulator_fn(node)
        node.state["observation"] = observation
        node.reflection = reflection
        return reward

    def backpropagate(self, node: LATSNode, reward: float):
        """Phase 4: Backpropagation - Propagates reward Q and visit count N upwards."""
        current = node
        while current is not None:
            current.visits += 1
            current.value += reward
            current = current.parent

    def run_mcts(
        self,
        generator_fn: Callable[[LATSNode], List[Tuple[str, Dict[str, Any]]]],
        simulator_fn: Callable[[LATSNode], Tuple[float, str, str]],
        iterations: int = 4
    ) -> LATSNode:
        """Runs the complete MCTS loop (Select, Expand, Simulate, Backpropagate)."""
        print("=" * 85)
        print(f"🌲 LANGUAGE AGENT TREE SEARCH (LATS / MCTS) FOR [{self.task_name}]")
        print(f"Iterations: {iterations} | Exploration Weight (c): {self.exploration_weight}")
        print("=" * 85)

        for iteration in range(1, iterations + 1):
            print(f"\n--- MCTS Iteration {iteration}/{iterations} ---")
            
            # Step 1: Select
            selected_node = self.select(self.root)
            print(f"1. 🎯 Select Node: [{selected_node.node_id}] '{selected_node.action}'")

            # Step 2: Expand
            children = self.expand(selected_node, generator_fn)
            target_node = children[0] if children else selected_node
            print(f"2. 🌿 Expand Candidate: [{target_node.node_id}] '{target_node.action}'")

            # Step 3: Simulate & Reflect
            reward = self.simulate_and_reflect(target_node, simulator_fn)
            print(f"3. 🧪 Simulator Output: {target_node.state.get('observation')}")
            print(f"   └── Verbal Reflection: \"{target_node.reflection}\"")
            print(f"   └── Computed Reward: {reward:.2f}")

            # Step 4: Backpropagate
            self.backpropagate(target_node, reward)
            print(f"4. ⬆️  Backpropagation: [{target_node.node_id}] -> Visits (N)={target_node.visits}, Cumulative Q={target_node.value:.2f}")

        # Select best branch based on mean reward value Q/N
        best_child = max(self.root.children, key=lambda child: child.mean_value)
        
        print("\n" + "=" * 85)
        print(f"🏆 LATS SEARCH COMPLETE - OPTIMAL SWITCHING SEQUENCE")
        print(f"   Selected Sequence: {best_child.action}")
        print(f"   Visits (N): {best_child.visits} | Average Value (Q/N): {best_child.mean_value:.2f}")
        print(f"   Grounding Reflection: {best_child.reflection}")
        print("=" * 85)
        return best_child


# =====================================================================
# REAL-WORLD TEST CASE: Heatwave Substation Power Rerouting
# =====================================================================

def generator_heatwave_reroute(node: LATSNode) -> List[Tuple[str, Dict[str, Any]]]:
    """Generates multi-tool switching candidate sequences."""
    return [
        (
            "Branch A: Direct transfer 25 MW load to Substation B via Feeder-2.",
            {
                "sequence": ["switch_feeder_2_close", "transfer_load_25mw"],
                "target_substation": "Substation B"
            }
        ),
        (
            "Branch B: Step down Transformer X first, then shift 15 MW to Feeder-2 and 10 MW to Feeder-4.",
            {
                "sequence": ["step_down_transformer_x", "transfer_15mw_feeder_2", "transfer_10mw_feeder_4"],
                "target_substation": "Substation B & Substation D"
            }
        ),
        (
            "Branch C: Execute emergency rolling blackout on Residential Feeder-1 to drop 20 MW load.",
            {
                "sequence": ["isolate_residential_feeder_1"],
                "target_substation": "None"
            }
        )
    ]


def simulator_grid_load_tool(node: LATSNode) -> Tuple[float, str, str]:
    """
    Simulates real grid physical bounds and returns:
    (reward_score, simulator_observation, verbal_reflection).
    """
    node_id = node.node_id

    if "Branch_A" in node_id:
        reward = 0.10
        observation = "CRITICAL_FAIL: Line Voltage Drop Exceeds 10% on Feeder-2."
        reflection = "Feeder-2 cannot take more than 15 MW without stepping down Transformer X first."
    elif "Branch_B" in node_id:
        reward = 0.95
        observation = "SUCCESS: Thermal load on Substation A reduced to 73%. Line voltages nominal (2.1% drop)."
        reflection = "Optimal multi-tool sequence executed. Load safely rebalanced across substations without causing blackouts."
    else:  # Branch C
        reward = 0.35
        observation = "SUBOPTIMAL: Restores capacity on Substation A, but cuts power to 4,500 residential homes."
        reflection = "Avoided transformer overheat, but violated core reliability guidelines by causing unforced outage."

    return reward, observation, reflection


# =====================================================================
# RUNNING THE TEST
# =====================================================================
if __name__ == "__main__":
    lats_engine = LATSEngine(
        task_name="Substation A Heatwave Overload Rerouting",
        exploration_weight=1.414
    )

    # Run 4 iterations of MCTS search
    optimal_plan = lats_engine.run_mcts(
        generator_fn=generator_heatwave_reroute,
        simulator_fn=simulator_grid_load_tool,
        iterations=4
    )