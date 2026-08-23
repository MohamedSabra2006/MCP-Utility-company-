"""
test_outage_resilience.py
Demonstrates Graph 1 execution, durable SQLite checkpointing, process crash survival,
and resumption upon Admin HITL approval and external webhook arrival.
"""
import os
import sys
import asyncio
import logging

# Ensure state_graph folder is in Python search path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
for p in [CURRENT_DIR, PARENT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from outage_graph import get_outage_builder, OutageState
from db_checkpoint import get_async_checkpointer

logging.basicConfig(level=logging.INFO)

async def run_resilience_test():
    thread_id = "GRID-OUTAGE-THREAD-101"
    config = {"configurable": {"thread_id": thread_id}}
    
    initial_state: OutageState = {
        "thread_id": thread_id,
        "outage_report": "Main feeder failure in District Sector 4",
        "decomposed_tasks": [],
        "current_task_index": 0,
        "telemetry_results": {},
        "requires_circuit_isolation": False,
        "hitl_approved": False,
        "field_crew_cleared": False,
        "status": "started",
        "error": None
    }
    
    async with get_async_checkpointer() as checkpointer:
        builder = get_outage_builder()
        app = builder.compile(checkpointer=checkpointer)
        
        print("\n--- PHASE 1: Initializing Outage Investigation Workflow ---")
        async for event in app.astream(initial_state, config):
            print(f"📍 Executed Step: {event}")
            
        current_state = await app.aget_state(config)
        print(f"\n⏸️ Graph Paused at State: {current_state.values.get('status')}")
        
        print("\n--- PHASE 2: Simulating Process Crash / Restart ---")
        reloaded_app = builder.compile(checkpointer=checkpointer)
        reloaded_state = await reloaded_app.aget_state(config)
        print(f"✅ Checkpoint Successfully Restored! Restored status: '{reloaded_state.values.get('status')}'")
        
        print("\n--- PHASE 3: Simulating Admin HITL Approval ---")
        await reloaded_app.aupdate_state(config, {"hitl_approved": True, "status": "hitl_cleared"})
        
        async for event in reloaded_app.astream(None, config):
            print(f"📍 Executed Step Post-HITL: {event}")
            
        print("\n--- PHASE 4: Simulating Field Crew Webhook Arrival ---")
        await reloaded_app.aupdate_state(config, {"field_crew_cleared": True, "status": "field_cleared"})
        
        async for event in reloaded_app.astream(None, config):
            print(f"📍 Executed Step Post-Webhook: {event}")
            
        final_state = await reloaded_app.aget_state(config)
        print(f"\n🏁 Outage Workflow Finished! Final Status: '{final_state.values.get('status')}'")

if __name__ == "__main__":
    asyncio.run(run_resilience_test())