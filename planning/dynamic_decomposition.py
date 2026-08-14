from collections import defaultdict, deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Any, Dict, List, Set


class NodeStatus(Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    PRUNED = "PRUNED"


@dataclass
class DynamicNode:
    """Represents a sub-task node capable of tracking runtime status."""
    node_id: str
    description: str
    dependencies: List[str] = field(default_factory=list)
    action: Callable[[Dict[str, Any]], Any] = None
    status: NodeStatus = NodeStatus.PENDING


class DynamicDAG:
    """
    Dynamic / Interleaved Decomposition Engine.
    Executes tasks iteratively, observes step results, and allows runtime graph 
    mutations (pruning stale steps and adding new contingency nodes).
    """
    def __init__(self):
        self.nodes: Dict[str, DynamicNode] = {}

    def add_node(self, node_id: str, description: str, dependencies: List[str], action: Callable[[Dict[str, Any]], Any]):
        """Adds or updates a sub-task node in the graph."""
        self.nodes[node_id] = DynamicNode(
            node_id=node_id,
            description=description,
            dependencies=dependencies,
            action=action
        )

    def validate_acyclicity(self):
        """Enforces cycle prevention on the current state of active nodes."""
        active_nodes = {k: v for k, v in self.nodes.items() if v.status != NodeStatus.PRUNED}
        in_degree = {node_id: 0 for node_id in active_nodes}
        adj_list = defaultdict(list)

        for node_id, node in active_nodes.items():
            for dep in node.dependencies:
                if dep in active_nodes:
                    adj_list[dep].append(node_id)
                    in_degree[node_id] += 1

        queue = deque([n for n, deg in in_degree.items() if deg == 0])
        visited_count = 0

        while queue:
            curr = queue.popleft()
            visited_count += 1
            for neighbor in adj_list[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if visited_count != len(active_nodes):
            raise ValueError("CRITICAL BUG: Cycle detected in dynamic graph re-plan!")

    def prune_downstream(self, failed_node_id: str) -> List[str]:
        """
        Recursively prunes all downstream nodes that depended on a failed node.
        Prevents executing corrupted or stale actions.
        """
        pruned_nodes = []
        
        def find_dependent_nodes(target_id: str):
            for nid, node in self.nodes.items():
                if target_id in node.dependencies and node.status == NodeStatus.PENDING:
                    node.status = NodeStatus.PRUNED
                    pruned_nodes.append(nid)
                    find_dependent_nodes(nid)

        find_dependent_nodes(failed_node_id)
        return pruned_nodes

    def get_next_ready_node(self) -> DynamicNode:
        """Finds the next pending node whose dependencies are all successfully completed."""
        for node_id, node in self.nodes.items():
            if node.status != NodeStatus.PENDING:
                continue
            
            # Check if all active dependencies succeeded
            deps_met = True
            for dep in node.dependencies:
                if dep in self.nodes and self.nodes[dep].status != NodeStatus.SUCCESS:
                    deps_met = False
                    break
            
            if deps_met:
                return node
        return None

    def execute(self, initial_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Executes nodes dynamically, handling observations and course corrections."""
        self.validate_acyclicity()
        context = initial_context.copy() if initial_context else {}

        print("=" * 70)
        print("⚡ EXECUTING DYNAMIC DAG PLAN (Interleaved Decomposition)")
        print("=" * 70)

        step_num = 1
        while True:
            node = self.get_next_ready_node()
            if not node:
                break  # No more executable pending nodes

            print(f"\n[Step {step_num}] Running Node '{node.node_id}': {node.description}")
            
            # Execute sub-task action
            result = node.action(context)
            context[node.node_id] = result

            # Check for runtime tool errors / observations requiring course correction
            if isinstance(result, dict) and result.get("status") == "ERROR":
                node.status = NodeStatus.FAILED
                print(f"   └── ❌ OBSERVATION ERROR: {result.get('error_msg')}")
                
                # --- DYNAMIC COURSE CORRECTION ---
                print("\n   🚨 COURSE CORRECTION TRIGGERED:")
                
                # 1. Prune invalid static path
                pruned = self.prune_downstream(node.node_id)
                print(f"      1. Pruned stale downstream nodes: {pruned}")

                # 2. Dynamically generate new corrective nodes
                print("      2. Dynamically inserting contingency sub-tasks into DAG...")
                self.course_correct_plan(node.node_id, result)
                self.validate_acyclicity()
            else:
                node.status = NodeStatus.SUCCESS
                print(f"   └── ✅ Output: {result}")

            step_num += 1

        print("\n" + "=" * 70)
        print("🏁 DYNAMIC PLAN EXECUTION COMPLETE")
        print("Graph Summary:")
        for nid, n in self.nodes.items():
            print(f"   • {nid} ({n.description}): [{n.status.value}]")
        print("=" * 70)
        return context

    def course_correct_plan(self, failed_node_id: str, error_result: Dict[str, Any]):
        """Dynamically modifies the graph based on the specific failure observation."""
        if failed_node_id == "Node_2":
            # Add Contingency Node A: Dispatch Physical Tech
            self.add_node(
                node_id="Node_2A_DispatchTech",
                description="Dispatch on-site technician for physical lockout tagout",
                dependencies=["Node_1"],
                action=tool_dispatch_technician
            )

            # Add Contingency Node B: Flag in Database
            self.add_node(
                node_id="Node_2B_UpdateDB",
                description="Flag account as PENDING_PHYSICAL_INSPECTION in database",
                dependencies=["Node_2A_DispatchTech"],
                action=tool_flag_pending_inspection
            )


# =====================================================================
# REAL-WORLD TEST CASE: Remote Smart-Meter Cutoff Failure
# =====================================================================

# Mock Tools
def tool_verify_delinquency(ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {"account_id": ctx["account_id"], "delinquent_days": 90, "authorized": True}

def tool_remote_cutoff_smart_meter(ctx: Dict[str, Any]) -> Dict[str, Any]:
    # Simulate hardware error observation mid-execution
    return {
        "status": "ERROR",
        "error_code": "SOLAR_BACKFEED_ACTIVE",
        "error_msg": "Solar Microgrid Backfeed Active / Manual Lockout Required"
    }

# Stale static tool (should be PRUNED and NEVER run)
def tool_confirm_disconnection_sensor(ctx: Dict[str, Any]) -> str:
    raise Exception("CRITICAL ERROR: Stale tool executed! Static path was not pruned!")

# Stale static tool (should be PRUNED and NEVER run)
def tool_mark_disconnected_db(ctx: Dict[str, Any]) -> str:
    raise Exception("CRITICAL ERROR: Stale tool executed! Static path was not pruned!")

# Dynamic Contingency Tools
def tool_dispatch_technician(ctx: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "work_order_id": "WO-99102",
        "assigned_crew": "Field Tech Unit 4",
        "priority": "HIGH_SAFETY_HAZARD"
    }

def tool_flag_pending_inspection(ctx: Dict[str, Any]) -> Dict[str, Any]:
    acc_id = ctx["account_id"]
    work_order = ctx["Node_2A_DispatchTech"]["work_order_id"]
    return {
        "account_id": acc_id,
        "db_status": "PENDING_PHYSICAL_INSPECTION",
        "linked_work_order": work_order,
        "updated": True
    }


# =====================================================================
# RUNNING THE TEST
# =====================================================================
if __name__ == "__main__":
    dag = DynamicDAG()

    # Define Initial Plan (What a static planner would assume works)
    dag.add_node(
        node_id="Node_1",
        description="Verify account cutoff authorization",
        dependencies=[],
        action=tool_verify_delinquency
    )

    dag.add_node(
        node_id="Node_2",
        description="Issue remote disconnect command to smart meter",
        dependencies=["Node_1"],
        action=tool_remote_cutoff_smart_meter
    )

    # These nodes assume Node 2 succeeds. If Node 2 fails, these MUST be pruned!
    dag.add_node(
        node_id="Node_3",
        description="Confirm power line zero-voltage via remote sensor",
        dependencies=["Node_2"],
        action=tool_confirm_disconnection_sensor
    )

    dag.add_node(
        node_id="Node_4",
        description="Update account status to DISCONNECTED in DB",
        dependencies=["Node_3"],
        action=tool_mark_disconnected_db
    )

    # Execute Initial Request
    request = {"account_id": "ACC-9021"}
    final_context = dag.execute(request)