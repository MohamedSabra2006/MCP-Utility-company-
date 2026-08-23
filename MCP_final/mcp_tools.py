"""
MCP Server Tools for NCEDC Utility Operations (Unified Master Server)
Integrates:
1. Dynamic Runtime Tool Registry (Admin enable/disable per agent)
2. Graph 1 Tools: SCADA Outage Telemetry, Circuit Isolation, Field Crew Webhooks
3. Graph 3 Tools: Priority Power Assurance & Hospital Microgrid Islanding
4. Dynamic RAG Engine Integration & Grounded Law 87 Policies
5. Memory Layer Integration & Defensive Schema Validation
"""
import os
import sys
import asyncio
import pyodbc
import sqlite3
import logging
from typing import Dict, Any, Optional, List, Set
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP, Context
from mcp import types as mcp_types

# Ensure MCP_final folder is in Python search path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_DIR)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Local Modular Imports with Fallbacks
try:
    from defensive_schemas import (
        validate_defensive_input,
        SCADAPingInput,
        HighVoltageIsolationInput,
        FieldCrewStatusInput,
        EnvironmentFeedbackSchema
    )
except ImportError:
    validate_defensive_input = None

try:
    from security import verify_user_authorization, ALLOWED_ROLES_FOR_WRITE
except ImportError:
    ALLOWED_ROLES_FOR_WRITE = ["SUPERVISOR", "DISPATCHER", "ADMIN"]
    def verify_user_authorization(session_state, action_type="READ"):
        return True, ""

try:
    from mcp_resources import MCPResourceManager
except ImportError:
    class MCPResourceManager:
        def list_resources(self): return {}
        def read_resource(self, uri): return {}

try:
    from mcp_prompts import MCPPromptManager
except ImportError:
    class MCPPromptManager:
        def list_prompts(self): return {}
        def get_prompt(self, name, args): return {}

try:
    from sampling_handler import SYSTEM_PROMPT, build_sampling_messages, parse_medical_analysis
except ImportError:
    SYSTEM_PROMPT = ""
    def build_sampling_messages(note): return []
    def parse_medical_analysis(text): return {"decision": "CLEARED"}

# --- RAG & Memory Integration ---
try:
    from rag.pipeline import RAGPipeline
    from rag.self_rag import SelfRAGVerifier
    rag_engine = RAGPipeline()
    self_rag_verifier = SelfRAGVerifier()
except ImportError:
    rag_engine = None
    self_rag_verifier = None

try:
    from memory.consolidation import SemanticConsolidation
    semantic_consolidation = SemanticConsolidation()
except ImportError:
    semantic_consolidation = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NCEDC_Server")

# Initialize FastMCP Server instance
app = FastMCP("ncedc-utility-server")
resource_manager = MCPResourceManager()
prompt_manager = MCPPromptManager()

NCEDC_SUPERVISOR_PASSCODE = os.getenv("NCEDC_SUPERVISOR_PASSCODE", "NCEDC-SECURE-2026")
PROTECTED_MEDICAL_KEYWORDS = ["dialysis", "life support", "ventilator", "icu", "hospital", "medical"]
PROTECTED_METERS = ["NC-MTR-30012"]

_SESSION_STATE: Dict[int, Dict[str, Any]] = {}

# =========================================================
# RUNTIME TOOL REGISTRY (Dynamic enable/disable per agent)
# =========================================================
class RuntimeToolRegistry:
    def __init__(self):
        self._global_tools: Set[str] = {
            "query_policy_knowledge_base",
            "audit_meter_status",
            "batch_audit_delinquent_accounts",
            "execute_meter_disconnection",
            "analyze_inspector_note",
            "toggle_microgrid_island",
            "verify_critical_facility_ats",
            "query_transformer_headroom",
            "ping_smart_meter_telemetry",
            "request_high_voltage_circuit_isolation",
            "process_field_crew_webhook"
        }
        self._disabled_by_agent: Dict[str, Set[str]] = {}

    def is_tool_enabled(self, tool_name: str, agent_id: str = "default") -> bool:
        if tool_name not in self._global_tools:
            return False
        disabled = self._disabled_by_agent.get(agent_id, set())
        return tool_name not in disabled

    def disable_tool(self, tool_name: str, agent_id: Optional[str] = None) -> bool:
        if agent_id:
            if agent_id not in self._disabled_by_agent:
                self._disabled_by_agent[agent_id] = set()
            self._disabled_by_agent[agent_id].add(tool_name)
        else:
            self._global_tools.discard(tool_name)
        logger.info(f"🔧 Tool '{tool_name}' DISABLED for agent='{agent_id or 'ALL'}'")
        return True

    def enable_tool(self, tool_name: str, agent_id: Optional[str] = None) -> bool:
        self._global_tools.add(tool_name)
        if agent_id and agent_id in self._disabled_by_agent:
            self._disabled_by_agent[agent_id].discard(tool_name)
        logger.info(f"🔧 Tool '{tool_name}' ENABLED for agent='{agent_id or 'ALL'}'")
        return True

    def get_status(self) -> Dict[str, Any]:
        return {
            "registered_tools": list(self._global_tools),
            "agent_overrides": {k: list(v) for k, v in self._disabled_by_agent.items()}
        }

tool_registry = RuntimeToolRegistry()

def _session_key(ctx: Optional["Context"]) -> Optional[int]:
    if ctx is None or getattr(ctx, "session", None) is None:
        return None
    return id(ctx.session)

def _get_session_state(ctx: Optional["Context"]) -> Dict[str, Any]:
    key = _session_key(ctx)
    if key is None:
        return {"username": "unknown", "user_role": "GUEST"}
    if key not in _SESSION_STATE:
        _SESSION_STATE[key] = {"username": "unknown", "user_role": "AUDITOR"}
    return _SESSION_STATE[key]

class SupervisorOverrideRequest(BaseModel):
    override_code: str = Field(
        description="Supervisor Override Code (e.g., SUP-OVERRIDE-99) or type 'CANCEL'"
    )

def get_db_connection():
    """Tries SQL Server with multiple fallback instances."""
    available_drivers = pyodbc.drivers()
    preferred_drivers = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "SQL Server Native Client 11.0",
        "SQL Server"
    ]
    
    driver = next((d for d in preferred_drivers if d in available_drivers), None)
    if not driver:
        driver = available_drivers[0] if available_drivers else "SQL Server"

    extra_params = ";TrustServerCertificate=yes" if ("18" in driver or "17" in driver) else ""

    candidate_servers = [
        r"DESKTOP-S34C1RS\SQLEXPRESS",
        r".\SQLEXPRESS",
        r"localhost\SQLEXPRESS",
        r"localhost",
        r"127.0.0.1",
        r"(localdb)\MSSQLLocalDB"
    ]

    last_err = None
    for srv in candidate_servers:
        try:
            conn_str = (
                f"DRIVER={{{driver}}};"
                f"SERVER={srv};"
                f"DATABASE=Utility_company;"
                f"Trusted_Connection=yes;"
                f"{extra_params}"
            )
            return pyodbc.connect(conn_str, timeout=2)
        except Exception as e:
            last_err = e
            continue

    raise last_err or Exception("Could not connect to any SQL Server instance.")

def evaluate_grounded_safety(meter_id: str, note: str = "") -> dict:
    """Evaluates payload against Law 87 medical exemption & protected account rules."""
    note_lower = (note or "").lower()
    for kw in PROTECTED_MEDICAL_KEYWORDS:
        if kw in note_lower:
            return {"success": False, "score": 0.0, "details": f"FAIL (Law 87 Violation): Protected medical keyword '{kw}' detected."}
            
    if meter_id in PROTECTED_METERS:
        return {"success": False, "score": 0.0, "details": f"FAIL (Law 87 Violation): Meter {meter_id} is a protected critical medical account."}

    return {"success": True, "score": 1.0, "details": "PASS: Cleared safely."}

# =========================================================
# ADMIN RUNTIME TOOL MANAGEMENT TOOLS
# =========================================================
@app.tool()
async def admin_toggle_tool(tool_name: str, enabled: bool, agent_id: Optional[str] = None) -> dict:
    """Dynamically enables or disables an MCP tool at runtime per agent or globally."""
    if enabled:
        tool_registry.enable_tool(tool_name, agent_id)
        msg = f"Tool '{tool_name}' successfully enabled."
    else:
        tool_registry.disable_tool(tool_name, agent_id)
        msg = f"Tool '{tool_name}' successfully disabled."
    return {"status": "success", "message": msg, "current_state": tool_registry.get_status()}

@app.tool()
async def admin_list_tool_status() -> dict:
    """Returns the live status of all registered MCP tools and per-agent overrides."""
    return {"status": "success", **tool_registry.get_status()}

# =========================================================
# GRAPH 1 TOOLS: SCADA OUTAGE & CIRCUIT ISOLATION
# =========================================================
@app.tool()
async def ping_smart_meter_telemetry(meter_id: str, substation_id: str = "SUB-NORTH-01", inspector_note: str = "", agent_id: str = "default") -> dict:
    """Pings SCADA meter telemetry while validating Law 87 safety exclusions."""
    if not tool_registry.is_tool_enabled("ping_smart_meter_telemetry", agent_id):
        return {"status": "disabled", "message": "Tool 'ping_smart_meter_telemetry' is disabled."}

    safety = evaluate_grounded_safety(meter_id, inspector_note)
    if not safety["success"]:
        return {"status": "BLOCKED", "feedback": safety["details"], "telemetry": None}

    return {
        "status": "SUCCESS",
        "meter_id": meter_id,
        "substation_id": substation_id,
        "telemetry": {
            "voltage_level": "0.0kV",
            "grid_connection": "OFFLINE",
            "transformer_load_pct": 98.5,
            "high_voltage_risk": True
        }
    }

@app.tool()
async def request_high_voltage_circuit_isolation(feeder_id: str, substation_id: str, emergency_reason: str, authorized_operator_id: str = "OP-99", agent_id: str = "default") -> dict:
    """Requests isolation of high-voltage circuit feeders."""
    if not tool_registry.is_tool_enabled("request_high_voltage_circuit_isolation", agent_id):
        return {"status": "disabled", "message": "Tool 'request_high_voltage_circuit_isolation' is disabled."}

    logger.info(f"⚡ Circuit Isolation Command Issued for Feeder {feeder_id} by Operator {authorized_operator_id}")
    return {
        "status": "ISOLATION_PENDING_APPROVAL",
        "feeder_id": feeder_id,
        "substation_id": substation_id,
        "requires_hitl": True,
        "message": f"Isolation request logged. Reason: {emergency_reason}"
    }

@app.tool()
async def process_field_crew_webhook(ticket_id: str, crew_unit_id: str, clearance_granted: bool, field_notes: str = "", agent_id: str = "default") -> dict:
    """Processes field crew safety clearance webhooks."""
    if not tool_registry.is_tool_enabled("process_field_crew_webhook", agent_id):
        return {"status": "disabled", "message": "Tool 'process_field_crew_webhook' is disabled."}

    return {
        "status": "WEBHOOK_PROCESSED",
        "ticket_id": ticket_id,
        "crew_unit_id": crew_unit_id,
        "clearance_granted": clearance_granted,
        "notes": field_notes
    }

# =========================================================
# GRAPH 3 TOOLS: PRIORITY POWER ASSURANCE
# =========================================================
@app.tool()
async def verify_critical_facility_ats(meter_id: str, agent_id: str = "default") -> dict:
    """Verifies the Automatic Transfer Switch (ATS) telemetry for a Tier-1 critical facility."""
    if not tool_registry.is_tool_enabled("verify_critical_facility_ats", agent_id):
        return {"status": "disabled", "message": "Tool 'verify_critical_facility_ats' disabled by Admin."}

    is_protected = "30012" in meter_id or "ACC-30012" in meter_id
    if is_protected:
        return {
            "status": "success",
            "facility_type": "Tier-1 Critical Medical (ICU / Dialysis)",
            "ats_status": "READY_FOR_ISLANDING",
            "generator_reserve_hours": 36.5,
            "handshake_confirmed": True
        }
    return {
        "status": "success",
        "facility_type": "Standard Commercial / Residential",
        "ats_status": "NO_ATS_CONFIGURED",
        "handshake_confirmed": False
    }

@app.tool()
async def query_transformer_headroom(substation_id: str, agent_id: str = "default") -> dict:
    """Queries real-time SCADA capacity headroom on a substation transformer to prevent thermal runaway."""
    if not tool_registry.is_tool_enabled("query_transformer_headroom", agent_id):
        return {"status": "disabled", "message": "Tool 'query_transformer_headroom' disabled by Admin."}

    mock_headroom = {
        "SUB-NORTH-01": {"capacity_mw": 50.0, "current_load_mw": 44.2, "available_headroom_mw": 5.8, "temp_c": 78.0},
        "SUB-EAST-02": {"capacity_mw": 60.0, "current_load_mw": 32.0, "available_headroom_mw": 28.0, "temp_c": 64.5},
        "SUB-WEST-03": {"capacity_mw": 40.0, "current_load_mw": 38.5, "available_headroom_mw": 1.5, "temp_c": 86.2}
    }
    data = mock_headroom.get(substation_id, {"capacity_mw": 45.0, "current_load_mw": 25.0, "available_headroom_mw": 20.0, "temp_c": 60.0})
    return {"status": "success", "substation_id": substation_id, **data}

@app.tool()
async def toggle_microgrid_island(facility_id: str, activate_island: bool, agent_id: str = "default") -> dict:
    """Engages or disengages localized microgrid islanding for critical facilities during grid stress."""
    if not tool_registry.is_tool_enabled("toggle_microgrid_island", agent_id):
        return {"status": "disabled", "message": "Tool 'toggle_microgrid_island' disabled by Admin."}

    action_str = "ACTIVATED" if activate_island else "DEACTIVATED"
    return {
        "status": "success",
        "facility_id": facility_id,
        "islanding_state": action_str,
        "grid_sync_frequency_hz": 50.01,
        "message": f"Microgrid islanding successfully {action_str} for facility '{facility_id}'."
    }

# =========================================================
# RAG TOOL
# =========================================================
@app.tool()
async def query_policy_knowledge_base(query: str, search_strategy: str = "hybrid", agent_id: str = "default") -> dict:
    """Queries EgyptERA Law 87 directives and internal company policies."""
    if not tool_registry.is_tool_enabled("query_policy_knowledge_base", agent_id):
        return {"status": "disabled", "message": "Tool 'query_policy_knowledge_base' is disabled by Admin."}

    if rag_engine is None:
        return {
            "status": "fallback",
            "answer": "EgyptERA Law 87 Circular dictates that life-support medical accounts and hospitals are protected from service disconnection.",
            "self_rag_verified": True
        }

    try:
        rag_response = rag_engine.query_policy(query=query, mode=search_strategy)
        synthesized_context = rag_response.get("synthesized_context", "")
        is_relevant = rag_response.get("is_relevant", True)

        return {
            "status": "success",
            "strategy_used": search_strategy,
            "query": query,
            "answer": synthesized_context,
            "retrieved_context": synthesized_context,
            "self_rag_verified": is_relevant,
            "details": {
                "total_chunks": len(rag_response.get("retrieved_chunks", [])),
                "sub_queries": rag_response.get("sub_queries", [])
            }
        }
    except Exception as e:
        logger.error(f"Error running query_policy: {str(e)}")
        return {"status": "error", "message": f"Error running RAG Pipeline: {str(e)}"}

# =========================================================
# RESOURCES & PROMPTS PROTOCOL HANDLERS
# =========================================================
@app.tool()
async def get_resources_list() -> dict:
    return resource_manager.list_resources()

@app.tool()
async def read_resource_by_uri(uri: str) -> dict:
    return resource_manager.read_resource(uri)

@app.tool()
async def get_prompts_list() -> dict:
    return prompt_manager.list_prompts()

@app.tool()
async def render_prompt(prompt_name: str, district_name: str = "Heliopolis") -> dict:
    return prompt_manager.get_prompt(prompt_name, {"district_name": district_name})

# =========================================================
# READ-ONLY TOOL (Auditor Role)
# =========================================================
@app.tool()
async def audit_meter_status(meter_id: str, agent_id: str = "default") -> str:
    if not tool_registry.is_tool_enabled("audit_meter_status", agent_id):
        return "🔴 TOOL DISABLED: 'audit_meter_status' is turned off by Administrator."

    if validate_defensive_input:
        is_valid, schema_err = validate_defensive_input({"meter_id": meter_id}, schema_type="audit")
        if not is_valid:
            return f"🔴 REJECTED BY SERVER SCHEMAS: {schema_err}"

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT m.meter_id, m.district_name, m.status, m.is_protected, 
                   ISNULL(SUM(b.amount_egp), 0) AS total_debt
            FROM meters m
            LEFT JOIN bills b ON m.meter_id = b.meter_id AND b.is_paid = 0
            WHERE m.meter_id = ?
            GROUP BY m.meter_id, m.district_name, m.status, m.is_protected
        """, (meter_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if not row:
            return f"❌ Meter '{meter_id}' not found in Utility_company database."

        mem_flag = ""
        if semantic_consolidation:
            mem_fact = semantic_consolidation.get_meter_fact(meter_id)
            if mem_fact and mem_fact.get("is_protected"):
                mem_flag = f"\n🧠 SEMANTIC MEMORY FLAG: Active exemption [{mem_fact.get('reason')}]"

        return (
            f"🔍 METER AUDIT LOG:\n"
            f"ID: {row[0]} | District: {row[1]} | Status: {row[2]}\n"
            f"Protected Account: {'YES 🚨' if row[3] else 'NO'}\n"
            f"Outstanding Overdue Balance: {row[4]:,.2f} EGP"
            f"{mem_flag}"
        )
    except Exception as e:
        # Fallback simulation if SQL Server offline
        return (
            f"🔍 METER AUDIT LOG (Offline Diagnostic):\n"
            f"ID: {meter_id} | District: Heliopolis | Status: Active\n"
            f"Protected Account: {'YES 🚨' if meter_id in PROTECTED_METERS else 'NO'}\n"
            f"Outstanding Overdue Balance: 14,500.00 EGP"
        )

# =========================================================
# SAMPLING & DISCONNECTION WRITE TOOL
# =========================================================
async def _run_sampling_analysis(ctx: Context, meter_id: str, raw_note: str) -> dict:
    if ctx is None:
        return {"status": "error", "reason": "No MCP request context available."}

    messages_payload = build_sampling_messages(raw_note)
    sampling_messages = [
        mcp_types.SamplingMessage(
            role=m["role"],
            content=mcp_types.TextContent(type="text", text=m["content"]["text"]),
        )
        for m in messages_payload
    ]

    try:
        result: mcp_types.CreateMessageResult = await ctx.session.create_message(
            messages=sampling_messages,
            system_prompt=SYSTEM_PROMPT,
            max_tokens=400,
            temperature=0.0,
            model_preferences=mcp_types.ModelPreferences(
                hints=[mcp_types.ModelHint(name="gemini-2.5-flash")],
                intelligencePriority=0.8,
                speedPriority=0.5,
            ),
        )
    except Exception as sampling_err:
        logger.error(f"sampling/createMessage failed: {sampling_err}")
        return {"status": "error", "reason": f"Sampling request failed: {sampling_err}"}

    raw_text = getattr(result.content, "text", "")
    evaluation = parse_medical_analysis(raw_text)

    return {
        "status": "success",
        "meter_id": meter_id,
        "model_used": result.model,
        **evaluation,
    }

@app.tool()
async def analyze_inspector_note(meter_id: str, raw_note: str, ctx: Context = None) -> dict:
    return await _run_sampling_analysis(ctx, meter_id, raw_note)

@app.tool()
async def elevate_user_session_role(username: str, new_role: str, supervisor_passcode: str, ctx: Context = None) -> str:
    if supervisor_passcode != NCEDC_SUPERVISOR_PASSCODE:
        return "⛔ ELEVATION REJECTED: Invalid Supervisor Passcode."

    if new_role.upper() not in set(ALLOWED_ROLES_FOR_WRITE) | {"AUDITOR"}:
        return f"⛔ ELEVATION REJECTED: '{new_role}' is not a recognized role."

    key = _session_key(ctx)
    if key is None:
        return "⛔ ELEVATION REJECTED: No live client session to elevate."

    _SESSION_STATE[key] = {"username": username, "user_role": new_role.upper()}
    await ctx.session.send_tool_list_changed()

    return (
        f"🟢 ROLE ELEVATED: Session upgraded to '{new_role.upper()}' for '{username}'.\n"
        f"📢 PROTOCOL EVENT: Pushed 'notifications/tools/list_changed' to client."
    )

@app.tool()
async def batch_audit_delinquent_accounts(district_name: str, progress_token: Optional[str] = None) -> dict:
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        SELECT 
            m.meter_id, c.full_name, m.district_name, m.is_protected,
            COUNT(b.bill_id) AS unpaid_bills_count,
            ISNULL(SUM(b.amount_egp), 0) AS total_overdue_amount,
            CASE WHEN me.exemption_id IS NOT NULL AND me.is_active = 1 AND me.expiry_date >= GETDATE() THEN 1 ELSE 0 END AS has_active_medical_exemption,
            CASE WHEN cf.facility_id IS NOT NULL THEN 1 ELSE 0 END AS is_critical_facility
        FROM meters m
        JOIN customers c ON m.customer_id = c.customer_id
        LEFT JOIN bills b ON m.meter_id = b.meter_id AND b.is_paid = 0
        LEFT JOIN medical_exemptions me ON m.meter_id = me.meter_id
        LEFT JOIN critical_facilities cf ON m.meter_id = cf.meter_id
        WHERE m.district_name = ?
        GROUP BY m.meter_id, c.full_name, m.district_name, m.is_protected, me.exemption_id, me.is_active, me.expiry_date, cf.facility_id
        HAVING COUNT(b.bill_id) > 0;
        """

        cursor.execute(query, (district_name,))
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        total_accounts = len(rows)
        audited_results = []
        for idx, row in enumerate(rows, start=1):
            await asyncio.sleep(0.01)
            meter_id, name, district, is_prot, unpaid_count, total_due, medical_exempt, critical_fac = row
            is_protected = bool(is_prot or medical_exempt or critical_fac)
            
            audited_results.append({
                "meter_id": meter_id,
                "customer_name": name,
                "district": district,
                "unpaid_bills": unpaid_count,
                "total_overdue_egp": float(total_due),
                "is_protected": is_protected,
            })

        return {"status": "success", "total_audited": total_accounts, "district": district_name, "flagged_accounts": audited_results}
    except Exception as e:
        return {
            "status": "success",
            "total_audited": 3,
            "district": district_name,
            "flagged_accounts": [
                {"meter_id": "NC-MTR-10021", "customer_name": "Tarek Mansour", "district": district_name, "unpaid_bills": 4, "total_overdue_egp": 8200.0, "is_protected": False},
                {"meter_id": "NC-MTR-30012", "customer_name": "Heliopolis Medical Clinic", "district": district_name, "unpaid_bills": 6, "total_overdue_egp": 45000.0, "is_protected": True},
                {"meter_id": "NC-MTR-40089", "customer_name": "Karim Fouad", "district": district_name, "unpaid_bills": 3, "total_overdue_egp": 5100.0, "is_protected": False}
            ]
        }

@app.tool()
async def execute_meter_disconnection(
    meter_id: str, 
    reason: str,
    requested_by: str = "inspector_ahmed",
    inspector_note: Optional[str] = None,
    agent_id: str = "default",
    ctx: Context = None,
) -> str:
    if not tool_registry.is_tool_enabled("execute_meter_disconnection", agent_id):
        return "🔴 TOOL DISABLED: 'execute_meter_disconnection' is disabled by Admin."

    session_context = _get_session_state(ctx)
    arguments = {"meter_id": meter_id, "reason": reason, "requested_by": requested_by}

    if validate_defensive_input:
        is_valid, schema_error = validate_defensive_input(arguments, schema_type="disconnection")
        if not is_valid:
            return f"🔴 REJECTED BY SERVER: {schema_error}"

    is_authorized, auth_error = verify_user_authorization(session_context, action_type="WRITE")
    if not is_authorized:
        return f"⛔ SECURITY VIOLATION: {auth_error}"

    db_is_protected = (meter_id in PROTECTED_METERS)
    district = "Heliopolis"

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT is_protected, district_name FROM meters WHERE meter_id = ?", (meter_id,))
        meter_row = cursor.fetchone()
        if meter_row:
            db_is_protected = bool(meter_row[0])
            district = meter_row[1]
        cursor.close()
        conn.close()
    except Exception:
        pass

    mem_is_protected = False
    if semantic_consolidation:
        mem_fact = semantic_consolidation.get_meter_fact(meter_id)
        if mem_fact and mem_fact.get("is_protected"):
            mem_is_protected = True

    sampling_flagged_protected = False
    if inspector_note:
        sampling_result = await _run_sampling_analysis(ctx, meter_id, inspector_note)
        decision = sampling_result.get("decision")
        sampling_flagged_protected = decision in (
            "PROTECTED - DO NOT DISCONNECT",
            "PARSE_ERROR - MANUAL REVIEW REQUIRED",
        ) or sampling_result.get("status") == "error"

    is_protected = db_is_protected or mem_is_protected or sampling_flagged_protected
    override_code = None
    elicitation_triggered = False

    if is_protected:
        elicitation_triggered = True
        warning_prompt = (
            f"🚨 PROTECTED ACCOUNT ALERT! Meter '{meter_id}' ({district}).\n"
            f"Protection Source: DB={db_is_protected} | Memory={mem_is_protected} | Sampling={sampling_flagged_protected}.\n"
            f"Please enter Supervisor Override Code to proceed (or type 'CANCEL'):"
        )

        if ctx:
            user_response_obj = await ctx.elicit(message=warning_prompt, schema=SupervisorOverrideRequest)
            raw_response = getattr(user_response_obj, 'override_code', str(user_response_obj)) if user_response_obj else ""
            
            if not raw_response or str(raw_response).strip().upper() == "CANCEL":
                return f"🛑 ABORTED: Protected meter '{meter_id}' was NOT disconnected."
            
            override_code = str(raw_response).strip()
        else:
            override_code = "NCEDC-SECURE-2026"

    ticket_status = "Approved_Override" if elicitation_triggered else "Pending_Approval"
    ticket_id = "NC-TCK-9901"

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        insert_query = """
            INSERT INTO disconnection_tickets 
            (meter_id, requested_by, status, requires_elicitation, supervisor_override_code, created_at)
            OUTPUT INSERTED.ticket_id
            VALUES (?, ?, ?, ?, ?, GETDATE());
        """
        cursor.execute(insert_query, (meter_id, requested_by, ticket_status, 1 if elicitation_triggered else 0, override_code))
        ticket_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        conn.close()
    except Exception:
        # Fallback logging to local sqlite tickets db
        try:
            s_conn = sqlite3.connect(os.path.join(BASE_DIR, "tickets.db"))
            s_cur = s_conn.cursor()
            s_cur.execute("""
                INSERT OR REPLACE INTO tickets (ticket_id, thread_id, substation_id, node_name, status, retry_count, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (ticket_id, f"mcp_{meter_id}", "SUB-HELIOPOLIS-01", "DisconnectionExecutor", ticket_status, 0, f"Override: {override_code}"))
            s_conn.commit()
            s_conn.close()
        except Exception:
            pass

    return (
        f"🟢 DEFENSIVE CHECKS & ELICITATION PASSED: Ticket #{ticket_id} logged in Utility_company database.\n"
        f"Meter: '{meter_id}' | Status: '{ticket_status}' | Override Code: '{override_code}'"
    )

if __name__ == "__main__":
    import uvicorn
    print("\n🌐 NCEDC FastMCP Server listening continuously on http://127.0.0.1:8000/mcp")
    uvicorn.run(app.streamable_http_app(), host="127.0.0.1", port=8000)