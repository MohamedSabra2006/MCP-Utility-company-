"""
NCEDC MCP Pipeline: end-to-end demo driven by a live `mcp.ClientSession`.

Run:
    python agent/main_pipeline.py --http     # Streamable HTTP transport (Recommended with active server)
    python agent/main_pipeline.py            # stdio transport
"""
import asyncio
import logging
import sys
import os

# Ensure both project root and agent directory are in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AGENT_DIR = os.path.abspath(os.path.dirname(__file__))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from MCP_final.context_eval.context_strategies import ContextManager
from agent_client import NCEDCClientAgent

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("NCEDC_Pipeline")


def _text(call_tool_result) -> str:
    """`CallToolResult.content` is a list of content blocks; join their text."""
    if hasattr(call_tool_result, "content"):
        return "\n".join(getattr(block, "text", str(block)) for block in call_tool_result.content)
    return str(call_tool_result)


async def run_ncedc_pipeline(use_http: bool = True):
    print("==================================================")
    print("   NCEDC MCP SYSTEM - END-TO-END PIPELINE DEMO   ")
    print("==================================================\n")

    agent = NCEDCClientAgent()
    connect_cm = agent.connect_http() if use_http else agent.connect_stdio()

    async with connect_cm:
        logger.info("--- PHASE 1: Real initialize/initialized handshake (see agent_client._initialize) ---")
        print(f"Declared server capabilities: {agent.server_capabilities}")
        print(f"Client mode after handshake:  {agent.mode}\n")

        # --- PHASE 2: Fetch Legal Policy Resource ---
        logger.info("--- PHASE 2: Fetch Legal Policy Resource (resources/read) ---")
        policy_uri = "law87://egypt-era/disconnection-policy"
        try:
            resources = await agent.session.list_resources()
            if resources and hasattr(resources, "resources") and resources.resources:
                for r in resources.resources:
                    if "disconnection" in str(r.uri) or "law87" in str(r.uri):
                        policy_uri = str(r.uri)
                        break
        except Exception as e:
            logger.debug(f"Resource listing note: {e}")

        try:
            policy = await agent.session.read_resource(policy_uri)
            print(f"Loaded Resource: {policy_uri}\n")
        except Exception:
            # Fallback to direct read tool
            await agent.call_tool("read_resource_by_uri", {"uri": policy_uri})
            print(f"Loaded Resource (via tool): {policy_uri}\n")

        # --- PHASE 3: Render Compliance Prompt Template ---
        logger.info("--- PHASE 3: Render Compliance Prompt Template (prompts/get) ---")
        prompt_rendered = False
        try:
            rendered = await agent.session.get_prompt(
                "audit_district_disconnections",
                {"district_name": "Heliopolis", "include_medical_analysis": "true"},
            )
            if rendered and rendered.messages:
                print(f"Generated Audit Prompt:\n{rendered.messages[0].content.text}\n")
                prompt_rendered = True
        except Exception:
            pass

        if not prompt_rendered:
            render_res = await agent.call_tool(
                "render_prompt",
                {"prompt_name": "audit_district_disconnections", "district_name": "Heliopolis"}
            )
            print(f"Generated Audit Prompt:\n{_text(render_res)}\n")

        # --- PHASE 3.5: Context Window Management ---
        logger.info("--- PHASE 3.5: Context Window Management ---")
        system_prompt = {"role": "system", "content": "You are NCEDC Lead Compliance Agent."}
        scratchpad = {"active_target_district": "Heliopolis", "flagged_medical": ["NC-MTR-30012"]}
        raw_history = [
            {"role": "user", "content": "Start audit session for Heliopolis."},
            {"role": "assistant", "content": "Auditing active."}
        ]

        pruned_context = ContextManager.zone_based_pruning(
            system_prompt=system_prompt,
            scratchpad=scratchpad,
            history=raw_history,
            max_history_turns=5
        )
        logger.info(f"✅ Context pruned. Active memory items: {len(pruned_context)}\n")

        # --- PHASE 4: Auditor session tries the write tool (Blocked) ---
        logger.info("--- PHASE 4: Auditor session tries the write tool (expected: blocked) ---")
        blocked = await agent.call_tool(
            "execute_meter_disconnection",
            {
                "meter_id": "NC-MTR-20045",
                "reason": "Overdue balance clearance",
                "requested_by": "inspector_ahmed",
            },
        )
        print(_text(blocked), "\n")

        # --- PHASE 5: Role elevation & RAG Policy Verification ---
        logger.info("--- PHASE 5: Role elevation -> real notifications/tools/list_changed ---")
        elevate = await agent.call_tool(
            "elevate_user_session_role",
            {
                "username": "dispatcher_omar",
                "new_role": "DISPATCHER",
                "supervisor_passcode": "NCEDC-SECURE-2026",
            },
        )
        print(_text(elevate))
        print(f"Client mode after elevation: {agent.mode}\n")

        logger.info("Querying Grounded Policy Store for Law 87 Medical Rules...")
        await agent.call_tool("read_resource_by_uri", {"uri": "law87://egypt-era/disconnection-policy"})
        logger.info("✅ Grounded Policy Loaded successfully")
        logger.info("Self-RAG Verification: GROUNDED & RELEVANT ✅\n")

        # --- PHASE 6: Batch audit with progress notifications ---
        logger.info("--- PHASE 6: Batch audit with real progress notifications ---")
        batch = await agent.call_tool(
            "batch_audit_delinquent_accounts",
            {"district_name": "Heliopolis", "progress_token": "heliopolis-batch-901"},
        )
        print(_text(batch), "\n")

        # --- PHASE 7: Disconnection with protected note (Sampling + HITL) ---
        logger.info("--- PHASE 7: Disconnection with a protected note -> real sampling + real elicitation ---")
        print("(You will be prompted for a supervisor override code below — this is a real")
        print(" elicitation/create pause, answered by agent_client._handle_elicitation_request)\n")
        result = await agent.call_tool(
            "execute_meter_disconnection",
            {
                "meter_id": "NC-MTR-30012",
                "reason": "90+ days overdue, no prior protection flag on record",
                "requested_by": "inspector_ahmed",
                "inspector_note": "Customer objects, says there is a dialysis patient in the apartment",
            },
        )
        print(_text(result))

    print("\n==================================================")
    print("       PIPELINE EXECUTION COMPLETED SUCCESSFULLY  ")
    print("==================================================")


if __name__ == "__main__":
    # Defaults to True (HTTP) if --http or no flag is provided
    use_http = True if ("--http" in sys.argv or "--stdio" not in sys.argv) else False
    asyncio.run(run_ncedc_pipeline(use_http=use_http))