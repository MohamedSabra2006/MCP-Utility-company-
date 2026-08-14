from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable, Any, Dict, List


@dataclass
class DAGNode:
    """Represents a single sub-task node in the plan."""
    node_id: str
    description: str
    dependencies: List[str] = field(default_factory=list)
    action: Callable[[Dict[str, Any]], Any] = None


class StaticDAG:
    """
    Decomposition-First Static DAG Engine.
    Builds the full plan upfront, enforces acyclicity at construction time,
    and executes sub-tasks in strict topological order.
    """
    def __init__(self):
        self.nodes: Dict[str, DAGNode] = {}

    def add_node(self, node_id: str, description: str, dependencies: List[str], action: Callable[[Dict[str, Any]], Any]):
        """Adds a sub-task node to the graph."""
        self.nodes[node_id] = DAGNode(
            node_id=node_id,
            description=description,
            dependencies=dependencies,
            action=action
        )

    def topological_sort(self) -> List[str]:
        """
        Validates acyclicity using Kahn's Algorithm (In-Degree Tracking).
        Returns execution order or raises ValueError if a cycle is detected.
        """
        in_degree = {node_id: 0 for node_id in self.nodes}
        adj_list = defaultdict(list)

        # Build adjacency list and compute in-degrees
        for node_id, node in self.nodes.items():
            for dep in node.dependencies:
                if dep not in self.nodes:
                    raise ValueError(f"Dependency Error: Node '{node_id}' depends on unknown node '{dep}'.")
                adj_list[dep].append(node_id)
                in_degree[node_id] += 1

        # Queue nodes with zero in-degree (no prerequisites)
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        topo_order = []

        while queue:
            curr = queue.popleft()
            topo_order.append(curr)

            for neighbor in adj_list[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # Cycle Check: If sorted length < total nodes, a circular deadlock exists
        if len(topo_order) != len(self.nodes):
            raise ValueError("CRITICAL BUG: Cycle detected in DAG! Execution halted to prevent deadlock.")

        return topo_order

    def execute(self, initial_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Executes sub-tasks in topological order, accumulating shared context."""
        topo_order = self.topological_sort()
        context = initial_context.copy() if initial_context else {}

        print("=" * 65)
        print("🚀 EXECUTING STATIC DAG PLAN (Decomposition-First)")
        print(f"Topological Order: {' ➔ '.join(topo_order)}")
        print("=" * 65)

        for step_num, node_id in enumerate(topo_order, 1):
            node = self.nodes[node_id]
            print(f"\n[Step {step_num}] Running Node '{node.node_id}': {node.description}")
            
            # Execute node action using shared context
            result = node.action(context)
            context[node_id] = result
            print(f"   └── Output: {result}")

        print("\n" + "=" * 65)
        print("✅ STATIC PLAN EXECUTION COMPLETE")
        print("=" * 65)
        return context


# =====================================================================
# REAL-WORLD TEST CASE: Overdue Bill Warning
# =====================================================================

# Mock Tool Implementations
def tool_fetch_unpaid_balance(ctx: Dict[str, Any]) -> Dict[str, Any]:
    acc_id = ctx.get("account_id")
    # Simulate DB lookup
    return {"account_id": acc_id, "unpaid_balance": 180.00, "currency": "USD"}

def tool_verify_grace_period(ctx: Dict[str, Any]) -> Dict[str, Any]:
    # Depends on Node 1 output
    bal_data = ctx["Node_1"]
    return {
        "grace_period_expired": True,
        "days_overdue": 12,
        "cutoff_eligible": True
    }

def tool_calculate_penalty(ctx: Dict[str, Any]) -> Dict[str, Any]:
    # Depends on Node 1 (balance) and Node 2 (days overdue)
    balance = ctx["Node_1"]["unpaid_balance"]
    days_overdue = ctx["Node_2"]["days_overdue"]
    
    late_fee_rate = 0.05  # 5% late fee
    penalty_amount = balance * late_fee_rate
    total_due = balance + penalty_amount
    
    return {
        "penalty_fee": penalty_amount,
        "total_due": total_due,
        "fee_applied": True
    }

def tool_generate_notification(ctx: Dict[str, Any]) -> str:
    # Depends on Node 1, Node 2, Node 3
    acc_id = ctx["account_id"]
    total = ctx["Node_3"]["total_due"]
    penalty = ctx["Node_3"]["penalty_fee"]
    days = ctx["Node_2"]["days_overdue"]

    email_body = (
        f"Notice: Account #{acc_id} is {days} days past due. "
        f"A standard late fee of ${penalty:.2f} has been added. "
        f"Total due: ${total:.2f}. Please settle your bill immediately."
    )
    return email_body


# =====================================================================
# RUNNING THE TEST
# =====================================================================
if __name__ == "__main__":
    dag = StaticDAG()

    # Define Graph Nodes upfront (Static Plan)
    dag.add_node(
        node_id="Node_1",
        description="Fetch unpaid balance from database",
        dependencies=[],
        action=tool_fetch_unpaid_balance
    )

    dag.add_node(
        node_id="Node_2",
        description="Verify grace period expiration date",
        dependencies=["Node_1"],
        action=tool_verify_grace_period
    )

    dag.add_node(
        node_id="Node_3",
        description="Calculate standard late penalty fee",
        dependencies=["Node_1", "Node_2"],
        action=tool_calculate_penalty
    )

    dag.add_node(
        node_id="Node_4",
        description="Generate standardized SMS/Email notification",
        dependencies=["Node_1", "Node_2", "Node_3"],
        action=tool_generate_notification
    )

    # Execute Happy Path
    initial_request = {"account_id": "ACC-8831"}
    final_state = dag.execute(initial_request)


    # =================================================================
    # CYCLE DETECTION GUARDRAIL TEST
    # =================================================================
    print("\n\n" + "⚠️ " * 15)
    print("TESTING CYCLE DETECTION GUARDRAIL (Intentional Malformed DAG)")
    print("⚠️ " * 15)

    bad_dag = StaticDAG()
    bad_dag.add_node("A", "Task A", dependencies=["C"], action=lambda ctx: None) # A depends on C
    bad_dag.add_node("B", "Task B", dependencies=["A"], action=lambda ctx: None) # B depends on A
    bad_dag.add_node("C", "Task C", dependencies=["B"], action=lambda ctx: None) # C depends on B (Cycle!)

    try:
        bad_dag.execute()
    except ValueError as e:
        print(f"✅ CYCLE DETECTOR CAUGHT ERROR SUCCESSFULLY:\n   --> {e}")