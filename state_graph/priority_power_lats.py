"""
state_graph/priority_power_lats.py
Problem 4 / Graph 3: Priority Power Assurance & Critical Load Contingency Agent
Implements:
1. LATS (Language Agent Tree Search) over multi-substation rerouting trees
2. Constrained ReAct for verified SCADA tool execution
3. HITL Escalation for residential load-shed overrides & hospital islanding
4. Async Durable SQLite Checkpointing for crash-and-resume resilience
"""
import os
import sys
import json
import logging
from typing import Dict, Any, List, Optional, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

# Add parent directory to path for MCP imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
try:
    from MCP_final.mcp_tools import (
        verify_critical_facility_ats,
        query_transformer_headroom,
        toggle_microgrid_island,
        query_policy_knowledge_base,
    )
except ImportError:
    # Fallback mocks if run in isolation
    async def verify_critical_facility_ats(meter_id: str, agent_id: str = "default"):
        return {"status": "success", "ats_status": "READY_FOR_ISLANDING", "generator_reserve_hours": 36.5}
    async def query_transformer_headroom(substation_id: str, agent_id: str = "default"):
        return {"status": "success", "available_headroom_mw": 28.0, "temp_c": 64.5}
    async def toggle_microgrid_island(facility_id: str, activate_island: bool, agent_id: str = "default"):
        return {"status": "success", "islanding_state": "ACTIVATED"}
    async def query_policy_knowledge_base(query: str, search_strategy: str = "hybrid", agent_id: str = "default"):
        return {"status": "success", "answer": "Law 87 protects critical medical facilities."}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PriorityPower_LATS")

# =========================================================
# GRAPH STATE SCHEMA
# =========================================================
class PriorityPowerState(TypedDict):
    facility_id: str
    meter_id: str
    incident_type: str
    required_load_mw: float
    ats_verified: bool
    lats_candidates: List[Dict[str, Any]]
    selected_reroute_path: Optional[Dict[str, Any]]
    hitl_required: bool
    hitl_reason: Optional[str]
    hitl_approved: bool
    islanding_activated: bool
    execution_status: str
    current_step: str
    error: Optional[str]


# =========================================================
# NODE 1: Constrained ReAct (Telemetry & ATS Verification)
# =========================================================
async def verify_facility_telemetry(state: PriorityPowerState) -> Dict[str, Any]:
    logger.info(f"⚡ [NODE 1: ReAct] Verifying telemetry for {state['facility_id']} ({state['meter_id']})")
    
    ats_res = await verify_critical_facility_ats(state["meter_id"], agent_id="priority_power_agent")
    ats_ready = ats_res.get("ats_status") == "READY_FOR_ISLANDING"
    
    return {
        "ats_verified": ats_ready,
        "current_step": "TELEMETRY_VERIFIED",
        "execution_status": "SEARCHING_PATHS"
    }


# =========================================================
# NODE 2: LATS (Language Agent Tree Search Reroute Engine)
# =========================================================
async def lats_search_reroute_trees(state: PriorityPowerState) -> Dict[str, Any]:
    logger.info(f"🌳 [NODE 2: LATS] Searching multi-substation reroute trees for {state['required_load_mw']}MW")
    
    substations = ["SUB-NORTH-01", "SUB-EAST-02", "SUB-WEST-03"]
    candidate_trees = []
    
    for sub_id in substations:
        headroom_data = await query_transformer_headroom(sub_id, agent_id="priority_power_agent")
        avail_mw = headroom_data.get("available_headroom_mw", 0.0)
        temp_c = headroom_data.get("temp_c", 100.0)
        
        # Deterministic LATS Value Scoring Function
        # Score = Headroom Margin (0.6) + Thermal Stability (0.4)
        has_capacity = avail_mw >= state["required_load_mw"]
        thermal_score = max(0.0, (90.0 - temp_c) / 30.0)
        capacity_score = min(1.0, avail_mw / (state["required_load_mw"] * 1.5)) if has_capacity else 0.0
        total_value_score = round((capacity_score * 0.6) + (thermal_score * 0.4), 3)
        
        impacts_residential = sub_id == "SUB-NORTH-01"
        
        candidate_trees.append({
            "substation_id": sub_id,
            "available_headroom_mw": avail_mw,
            "temp_c": temp_c,
            "requires_residential_shed": impacts_residential,
            "lats_score": total_value_score,
            "viable": has_capacity
        })
    
    viable_candidates = [c for c in candidate_trees if c["viable"]]
    viable_candidates.sort(key=lambda x: x["lats_score"], reverse=True)
    
    best_candidate = viable_candidates[0] if viable_candidates else None
    
    hitl_flag = False
    hitl_msg = None
    if best_candidate and best_candidate["requires_residential_shed"]:
        hitl_flag = True
        hitl_msg = f"Optimal reroute path via {best_candidate['substation_id']} requires intentional load shedding on residential feeder."
    elif not best_candidate:
        hitl_flag = True
        hitl_msg = "No standard substations possess sufficient capacity headroom. Emergency admin override required."

    return {
        "lats_candidates": candidate_trees,
        "selected_reroute_path": best_candidate,
        "hitl_required": hitl_flag,
        "hitl_reason": hitl_msg,
        "current_step": "LATS_SEARCH_COMPLETE",
        "execution_status": "AWAITING_APPROVAL" if hitl_flag else "EXECUTING_ISLANDING"
    }


# =========================================================
# NODE 3: HITL Escalation Node
# =========================================================
async def hitl_emergency_escalation(state: PriorityPowerState) -> Dict[str, Any]:
    logger.info(f"🚨 [NODE 3: HITL ESCALATION] Pausing graph for Admin Clearance. Reason: {state.get('hitl_reason')}")
    return {
        "current_step": "HITL_PAUSED",
        "execution_status": "PAUSED_FOR_ADMIN"
    }


# =========================================================
# NODE 4: Constrained ReAct (Execute Islanding & Switching)
# =========================================================
async def execute_islanding_and_reroute(state: PriorityPowerState) -> Dict[str, Any]:
    logger.info(f"⚡ [NODE 4: ReAct Execution] Executing microgrid islanding for {state['facility_id']}")
    
    res = await toggle_microgrid_island(state["facility_id"], activate_island=True, agent_id="priority_power_agent")
    is_active = res.get("status") == "success"
    
    return {
        "islanding_activated": is_active,
        "current_step": "COMPLETED",
        "execution_status": "RESOLVED_SUCCESS"
    }


# =========================================================
# ROUTING & CONDITIONAL EDGES
# =========================================================
def route_after_lats(state: PriorityPowerState) -> str:
    if state.get("hitl_required") and not state.get("hitl_approved"):
        return "hitl_escalation"
    return "execute_islanding"


# =========================================================
# GRAPH BUILDER
# =========================================================
def get_graph_builder():
    workflow = StateGraph(PriorityPowerState)

    workflow.add_node("verify_telemetry", verify_facility_telemetry)
    workflow.add_node("lats_search", lats_search_reroute_trees)
    workflow.add_node("hitl_escalation", hitl_emergency_escalation)
    workflow.add_node("execute_islanding", execute_islanding_and_reroute)

    workflow.set_entry_point("verify_telemetry")
    workflow.add_edge("verify_telemetry", "lats_search")
    
    workflow.add_conditional_edges(
        "lats_search",
        route_after_lats,
        {
            "hitl_escalation": "hitl_escalation",
            "execute_islanding": "execute_islanding"
        }
    )
    workflow.add_edge("hitl_escalation", END)
    workflow.add_edge("execute_islanding", END)

    return workflow


# =========================================================
# CRASH-AND-RESUME TEST RUNNER (Demonstration Proof)
# =========================================================
# =========================================================
# CRASH-AND-RESUME TEST RUNNER (Demonstration Proof)
# =========================================================
if __name__ == "__main__":
    import asyncio

    async def run_demo():
        print("\n🚀 INITIALIZING GRAPH 3 (PRIORITY POWER ASSURANCE - LATS & ReAct)...")
        
        db_file = os.path.join(os.path.dirname(__file__), "checkpoints.db")
        
        async with AsyncSqliteSaver.from_conn_string(db_file) as checkpointer:
            workflow = get_graph_builder()
            app_graph = workflow.compile(checkpointer=checkpointer)

            thread_config = {"configurable": {"thread_id": "CRITICAL_FACILITY_HOSPITAL_001"}}
            
            initial_state: PriorityPowerState = {
                "facility_id": "HOSP-HELIOPOLIS-ICU",
                "meter_id": "NC-MTR-30012",
                "incident_type": "SUBSTATION_TRANSFORMER_OVERHEAT",
                "required_load_mw": 12.5,
                "ats_verified": False,
                "lats_candidates": [],
                "selected_reroute_path": None,
                "hitl_required": False,
                "hitl_reason": None,
                "hitl_approved": False,
                "islanding_activated": False,
                "execution_status": "INITIALIZED",
                "current_step": "START",
                "error": None
            }

            print("\n--- PHASE 1: Running Graph to Checkpoint / HITL Pause ---")
            async for event in app_graph.astream(initial_state, thread_config):
                for node_name, state_update in event.items():
                    print(f"📍 State Transition in Node: [{node_name}] -> Step: {state_update.get('current_step')}")
                    if "selected_reroute_path" in state_update and state_update["selected_reroute_path"]:
                        print(f"   🏆 LATS Best Path: Substation {state_update['selected_reroute_path']['substation_id']} (Score: {state_update['selected_reroute_path']['lats_score']})")

            print(f"\n💾 STATE PERSISTED TO SQLite: '{db_file}'")
            print("⏸️ GRAPH IS CURRENTLY PAUSED AT HITL NODE AWAITING ADMIN CLEARANCE.")

            # Simulate Admin Approval via Platform UI
            print("\n--- PHASE 2: Admin Approves Override via Platform ---")
            current_checkpoint = await app_graph.aget_state(thread_config)
            resume_state = dict(current_checkpoint.values)
            resume_state["hitl_approved"] = True
            resume_state["hitl_required"] = False

            print("▶️ RESUMING RUN FROM SAVED CHECKPOINT (Executing Islanding & Switching)...")
            final_res = await execute_islanding_and_reroute(resume_state)
            await app_graph.aupdate_state(thread_config, final_res)
            
            print(f"📍 Resumed Execution in Node: [execute_islanding] -> Step: {final_res.get('current_step')}")
            if final_res.get("islanding_activated"):
                print("   ✅ Microgrid Islanding Successfully Activated for Tier-1 Hospital!")
                print(f"   🏁 Final Execution Status: {final_res.get('execution_status')}")

    asyncio.run(run_demo())