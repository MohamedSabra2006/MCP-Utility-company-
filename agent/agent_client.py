"""
NCEDC Client Agent: a REAL MCP client wired to a live `mcp.ClientSession`.

- Real initialize/initialized handshake via ClientSession.initialize()
- Dynamic tool discovery via tools/list
- Client-side sampling callback (sampling/createMessage)
- Async Human-In-The-Loop elicitation callback (elicitation/create)
- Dynamic tool-list change listener (notifications/tools/list_changed)
"""

import asyncio
import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from typing import Any, Optional

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.streamable_http import streamablehttp_client
from mcp import types as mcp_types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NCEDC_Client")

# Resolve absolute path to MCP_final/mcp_tools.py
DEFAULT_SERVER_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "MCP_final", "mcp_tools.py")
)


class NCEDCClientAgent:
    """
    Wraps a live `mcp.ClientSession`.
    """

    def __init__(self):
        self.session: Optional[ClientSession] = None
        self.server_capabilities: dict[str, Any] = {}
        self.available_tools: list[str] = []
        self.mode = "disconnected"
        self.can_execute_disconnections = False

    # -----------------------------------------------------------------
    # Transport: stdio (local dev)
    # -----------------------------------------------------------------
    @asynccontextmanager
    async def connect_stdio(
        self,
        server_script: Optional[str] = None,
        python_executable: Optional[str] = None,
    ):
        script = server_script or DEFAULT_SERVER_PATH
        executable = python_executable or sys.executable

        params = StdioServerParameters(command=executable, args=[script])
        logger.info(f"Connecting to NCEDC server over stdio: {executable} {script}")

        async with stdio_client(params) as (read, write):
            async with ClientSession(
                read,
                write,
                sampling_callback=self._handle_sampling_request,
                elicitation_callback=self._handle_elicitation_request,
                message_handler=self._handle_server_message,
            ) as session:
                self.session = session
                await self._initialize()
                yield self

    # -----------------------------------------------------------------
    # Transport: Streamable HTTP (deployed)
    # -----------------------------------------------------------------
    @asynccontextmanager
    async def connect_http(
        self, url: str = "http://127.0.0.1:8000/mcp/", auth_token: Optional[str] = None
    ):
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else None
        logger.info(f"Connecting to NCEDC server over Streamable HTTP at {url}...")

        async with streamablehttp_client(url, headers=headers) as (read, write, _get_session_id):
            async with ClientSession(
                read,
                write,
                sampling_callback=self._handle_sampling_request,
                elicitation_callback=self._handle_elicitation_request,
                message_handler=self._handle_server_message,
            ) as session:
                self.session = session
                await self._initialize()
                yield self

    # -----------------------------------------------------------------
    # Initialize / Capabilities Handshake
    # -----------------------------------------------------------------
    async def _initialize(self):
        init_result = await self.session.initialize()
        try:
            self.server_capabilities = init_result.capabilities.model_dump(exclude_none=True)
        except AttributeError:
            self.server_capabilities = {}
        logger.info(f"✅ initialize complete. Server declared capabilities: {self.server_capabilities}")

        await self._refresh_tools()

    async def _refresh_tools(self):
        tools_result = await self.session.list_tools()
        self.available_tools = [t.name for t in tools_result.tools]
        logger.info(f"Discovered tools via tools/list: {self.available_tools}")
        self._update_mode()

    def _update_mode(self):
        if "execute_meter_disconnection" in self.available_tools:
            self.can_execute_disconnections = True
            self.mode = "interactive-write"
            logger.info("✅ Write tool available. Mode = interactive-write.")
        else:
            self.can_execute_disconnections = False
            self.mode = "degraded-safe"
            logger.warning("🔒 Write tool not exposed by server for this session. Mode = degraded-safe (read-only).")

    # -----------------------------------------------------------------
    # Sampling Callback
    # -----------------------------------------------------------------
    async def _handle_sampling_request(self, context, params: mcp_types.CreateMessageRequestParams):
        note_text = "".join(
            m.content.text for m in params.messages if isinstance(m.content, mcp_types.TextContent)
        )
        logger.info("📥 sampling/createMessage received from server. Classifying inspector note...")
        classification_json = await self._classify_note(note_text, params.system_prompt or "")

        return mcp_types.CreateMessageResult(
            role="assistant",
            content=mcp_types.TextContent(type="text", text=classification_json),
            model="ncedc-host-heuristic-v1",
            stopReason="endTurn",
        )

    async def _classify_note(self, note_text: str, system_prompt: str) -> str:
        lowered = note_text.lower()
        life_support_terms = ["dialysis", "ventilator", "oxygen", "life support", "life-support", "concentrator"]
        flagged = any(term in lowered for term in life_support_terms)
        result = {
            "has_active_life_support": flagged,
            "other_flags": [],
            "decision": "PROTECTED - DO NOT DISCONNECT" if flagged else "NO EXEMPTION - PROCEED",
            "confidence": 0.72 if flagged else 0.6,
            "reasoning": (
                "Inspector note references active life-support equipment."
                if flagged
                else "No life-support or exemption terms found in inspector note."
            ),
        }
        return json.dumps(result)

    # -----------------------------------------------------------------
    # Elicitation Callback (Non-blocking HITL Prompt)
    # -----------------------------------------------------------------
    async def _handle_elicitation_request(self, context, params: mcp_types.ElicitRequestParams):
        print("\n" + "=" * 60)
        print("🚨 SERVER ELICITATION REQUEST")
        print(params.message)
        print("=" * 60)

        loop = asyncio.get_running_loop()
        try:
            raw = await loop.run_in_executor(
                None, input, "Supervisor override code (or 'CANCEL'): "
            )
            raw = raw.strip()
        except EOFError:
            raw = "CANCEL"

        if raw and raw.upper() != "CANCEL":
            return mcp_types.ElicitResult(action="accept", content={"override_code": raw})
        return mcp_types.ElicitResult(action="decline")

    # -----------------------------------------------------------------
    # Notification Handler
    # -----------------------------------------------------------------
    async def _handle_server_message(self, message):
        if isinstance(message, Exception):
            logger.error(f"Transport error: {message}")
            return
        payload = getattr(message, "root", message)
        if isinstance(payload, mcp_types.ToolListChangedNotification):
            logger.info("📢 Received notifications/tools/list_changed — refreshing tool list.")
            await self._refresh_tools()

    # -----------------------------------------------------------------
    # Tool Execution Helper
    # -----------------------------------------------------------------
    async def call_tool(self, name: str, arguments: dict):
        if self.session is None:
            raise RuntimeError("Not connected — use `async with agent.connect_stdio()` or `connect_http()`.")
        if name == "execute_meter_disconnection" and name not in self.available_tools:
            logger.warning(
                f"⚠️ '{name}' isn't in the currently discovered tool list (mode={self.mode}); "
                f"calling anyway and letting the server's own authorization check decide."
            )
        return await self.session.call_tool(name, arguments)