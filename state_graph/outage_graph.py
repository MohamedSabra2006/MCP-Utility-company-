"""
outage_graph.py
State Graph implementation for Problem 1: Smart Grid Outage Investigation & Dispatch.
Integrates Task Decomposition, Constrained ReAct via MCP Tools, external webhook wait states,
HITL pauses, and Failure Ticket recovery.
"""
import os
import sys
import logging
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END

# Import shared checkpointer & ticket middleware
try:
    from state_graph.db_checkpoint import get_db_checkpointer, get_async_checkpointer
    from state_graph.tickets_middleware import create_failure_ticket
except ImportError:
    from db_checkpoint import get_db_checkpointer, get_async_checkpointer
    from tickets_middleware import create_failure_ticket

# Connect to Unified MCP Server Tools
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from MCP_final.mcp_tools import (
        ping_smart_meter_telemetry,
        request_high_voltage_circuit_isolation,
        process_field_crew_webhook,
    )
except ImportError:
    # Fallback mocks if isolated
    async def ping_smart_meter_telemetry(**kwargs):
        return {"status": "SUCCESS", "telemetry": {"grid_connection": "OFFLINE", "high_voltage_risk": True}}
    async def request_high_voltage_circuit_isolation(**kwargs):
        return {"status": "ISOLATION_PENDING_APPROVAL", "requires_hitl": True}
    async def process_field_crew_webhook(**kwargs):
        return {"status": "WEBHOOK_PROCESSED", "clearance_granted": True}

logger = logging.getLogger("Outage_Graph")

class OutageState(TypedDict):
    thread_id: str
    outage_report: str
    decomposed_tasks: List[str]
    current_task_index: int
    telemetry_results: Dict[str, Any]
    requires_circuit_isolation: bool
    hitl_approved: bool
    field_crew_cleared: bool
    status: str
    error: Optional[str]

# =========================================================
# NODE FUNCTIONS
# =========================================================

def decompose_outage_tasks(state: OutageState) -> OutageState:
    """LLM Addition 1: Task Decomposition to break outage into diagnostic sub-tasks."""
    report = state.get("outage_report", "")
    logger.info(f"📋 [NODE 1: Task Decomposition] Decomposing outage report: {report}")
    
    tasks = [
        f"Query SCADA telemetry for affected meters near: {report}",
        "Analyze grid boundary isolation requirements",
        "Verify high-voltage transformer status",
        "Dispatch field crew and await safety clearance"
    ]
    return {
        **state,
        "decomposed_tasks": tasks,
        "current_task_index": 0,
        "status": "decomposed"
    }

async def constrained_react_telemetry(state: OutageState) -> OutageState:
    """LLM Addition 2: Constrained ReAct executing whitelisted SCADA MCP tools."""
    try:
        current_task = state["decomposed_tasks"][state["current_task_index"]]
        logger.info(f"⚡ [NODE 2: Constrained ReAct] Executing: {current_task}")
        
        telemetry_response = await ping_smart_meter_telemetry(
            meter_id="NC-MTR-10045", 
            substation_id="SUB-NORTH-01",
            inspector_note=current_task,
            agent_id="grid_outage_agent"
        )
        
        telemetry_data = telemetry_response.get("telemetry", {})
        has_hv_risk = telemetry_data.get("high_voltage_risk", True)
        
        return {
            **state,
            "telemetry_results": telemetry_data,
            "requires_circuit_isolation": has_hv_risk,
            "current_task_index": state["current_task_index"] + 1,
            "status": "telemetry_checked"
        }
    except Exception as e:
        ticket_id = create_failure_ticket(
            thread_id=state.get("thread_id", "THREAD_UNKNOWN"),
            graph_name="SmartGridOutageGraph",
            failed_node="constrained_react_telemetry",
            error=e
        )
        return {**state, "status": "failed_ticket_logged", "error": f"Ticket #{ticket_id}: {str(e)}"}

def hitl_circuit_isolation_check(state: OutageState) -> OutageState:
    """HITL Condition: Escalates high-voltage isolation for admin approval."""
    if state.get("requires_circuit_isolation") and not state.get("hitl_approved"):
        logger.warning("🚨 [NODE 3: HITL ESCALATION] Circuit isolation requires Admin sign-off!")
        return {**state, "status": "paused_awaiting_hitl"}
    return {**state, "status": "hitl_cleared"}

def await_field_crew_webhook(state: OutageState) -> OutageState:
    """External Wait State: Pauses state graph until field crew sends clearance webhook."""
    if not state.get("field_crew_cleared"):
        logger.info("⏸️ [NODE 4: External Webhook Wait] Paused awaiting field crew clearance...")
        return {**state, "status": "paused_awaiting_webhook"}
    return {**state, "status": "field_cleared"}

def finalize_outage_restoration(state: OutageState) -> OutageState:
    """Final restoration step post-clearance."""
    logger.info("🟢 [NODE 5: Finalize] Outage resolved and service restored successfully.")
    return {**state, "status": "completed"}

# =========================================================
# ROUTER FUNCTIONS
# =========================================================

def route_hitl(state: OutageState) -> str:
    if state.get("status") == "paused_awaiting_hitl":
        return "pause_for_hitl"
    return "proceed_to_field"

def route_webhook(state: OutageState) -> str:
    if state.get("status") == "paused_awaiting_webhook":
        return "pause_for_webhook"
    return "finalize"

# =========================================================
# GRAPH BUILDER
# =========================================================

def get_outage_builder():
    builder = StateGraph(OutageState)
    
    builder.add_node("decompose", decompose_outage_tasks)
    builder.add_node("react_telemetry", constrained_react_telemetry)
    builder.add_node("hitl_check", hitl_circuit_isolation_check)
    builder.add_node("await_webhook", await_field_crew_webhook)
    builder.add_node("finalize", finalize_outage_restoration)
    
    builder.set_entry_point("decompose")
    builder.add_edge("decompose", "react_telemetry")
    builder.add_edge("react_telemetry", "hitl_check")
    
    builder.add_conditional_edges(
        "hitl_check",
        route_hitl,
        {
            "pause_for_hitl": END,
            "proceed_to_field": "await_webhook"
        }
    )
    
    builder.add_conditional_edges(
        "await_webhook",
        route_webhook,
        {
            "pause_for_webhook": END,
            "finalize": "finalize"
        }
    )
    
    builder.add_edge("finalize", END)
    return builder

def build_outage_graph(checkpointer=None):
    builder = get_outage_builder()
    if checkpointer is None:
        checkpointer = get_db_checkpointer()
    return builder.compile(checkpointer=checkpointer)

if __name__ == "__main__":
    import asyncio

    async def main_test():
        print("🚀 Running Graph 1 Outage Graph Direct Execution...")
        async with get_async_checkpointer() as cp:
            app = get_outage_builder().compile(checkpointer=cp)
            cfg = {"configurable": {"thread_id": "DIRECT-OUTAGE-THREAD-01"}}
            initial_state = {
                "thread_id": "DIRECT-OUTAGE-THREAD-01",
                "outage_report": "Substation 4 transformer feeder trip reported in Nasr City.",
                "decomposed_tasks": [],
                "current_task_index": 0,
                "telemetry_results": {},
                "requires_circuit_isolation": False,
                "hitl_approved": False,
                "field_crew_cleared": False,
                "status": "started",
                "error": None
            }
            
            output = await app.ainvoke(initial_state, config=cfg)
            print("\n✅ Outage Graph Workflow Execution Completed!")
            print(f"Final Status: {output.get('status')}")
            print(f"Tasks Processed: {len(output.get('decomposed_tasks', []))}")
            if output.get('telemetry_results'):
                print(f"Telemetry Logs: {output.get('telemetry_results')}")

    asyncio.run(main_test())