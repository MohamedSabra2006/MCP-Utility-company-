"""
db_checkpoint.py
Durable State Graph Checkpointing Engine.
Provides persistent SQLite storage (both Sync and Async) to allow state graphs
to pause, survive process crashes/kills, and resume from the exact last saved state.
"""
import os
import sqlite3
from typing import Any, Optional
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

DB_FILE = os.path.join(os.path.dirname(__file__), "state_checkpoints.db")

def get_db_checkpointer() -> SqliteSaver:
    """Returns a synchronous SQLite checkpointer instance."""
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    return saver

def get_async_checkpointer() -> AsyncSqliteSaver:
    """Returns an asynchronous SQLite checkpointer instance for async LangGraph workflows."""
    return AsyncSqliteSaver.from_conn_string(DB_FILE)

def fetch_checkpoint_state(thread_id: str) -> Any:
    """Utility function to inspect synchronous state for a given thread_id."""
    checkpointer = get_db_checkpointer()
    config = {"configurable": {"thread_id": thread_id}}
    return checkpointer.get_tuple(config)