"""
state_graph/db_checkpoint.py
Persistent SQLite checkpointer for LangGraph execution state.
Supports synchronous, asynchronous, and legacy alias imports.
"""
import os
import sqlite3
from contextlib import asynccontextmanager
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "checkpoints.sqlite")

def get_sync_checkpointer():
    """Returns a synchronous SQLite checkpointer connected to checkpoints.sqlite."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return SqliteSaver(conn)

# Alias for backwards compatibility with legacy Member 1 scripts
get_db_checkpointer = get_sync_checkpointer

@asynccontextmanager
async def get_async_checkpointer():
    """Async context manager providing an AsyncSqliteSaver."""
    async with AsyncSqliteSaver.from_conn_string(DB_PATH) as saver:
        yield saver