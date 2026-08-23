"""
tickets_middleware.py
Middleware for logging unexpected runtime exceptions during graph execution,
creating tickets with a full lifecycle (open, investigating, resolved),
and supporting checkpoint state resumption post-admin resolution.
"""
import sqlite3
import os
import uuid
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger("Tickets_Middleware")
DB_FILE = os.path.join(os.path.dirname(__file__), "tickets.db")

def init_tickets_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS failure_tickets (
            ticket_id TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL,
            graph_name TEXT NOT NULL,
            failed_node TEXT NOT NULL,
            error_message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_tickets_db()

def create_failure_ticket(thread_id: str, graph_name: str, failed_node: str, error: Any) -> str:
    """Logs an unplanned runtime exception and generates an open ticket."""
    ticket_id = f"TCK-{uuid.uuid4().hex[:8].upper()}"
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO failure_tickets (ticket_id, thread_id, graph_name, failed_node, error_message, status)
        VALUES (?, ?, ?, ?, ?, 'open')
    """, (ticket_id, thread_id, graph_name, failed_node, str(error)))
    conn.commit()
    conn.close()
    logger.error(f"🚨 UNPLANNED FAILURE TICKET LOGGED: {ticket_id} for Thread '{thread_id}' at node '{failed_node}'")
    return ticket_id

def update_ticket_status(ticket_id: str, new_status: str) -> bool:
    """Updates ticket status to 'open', 'investigating', or 'resolved'."""
    if new_status not in {"open", "investigating", "resolved"}:
        raise ValueError(f"Invalid status '{new_status}'. Must be open, investigating, or resolved.")
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("UPDATE failure_tickets SET status = ? WHERE ticket_id = ?", (new_status, ticket_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def resolve_ticket(ticket_id: str) -> bool:
    """Convenience method to resolve a failure ticket."""
    return update_ticket_status(ticket_id, "resolved")

def get_all_tickets(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetches failure tickets with optional status filtering for the Admin Surface."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    if status_filter:
        cursor.execute("SELECT ticket_id, thread_id, graph_name, failed_node, error_message, status, created_at FROM failure_tickets WHERE status = ?", (status_filter,))
    else:
        cursor.execute("SELECT ticket_id, thread_id, graph_name, failed_node, error_message, status, created_at FROM failure_tickets ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "ticket_id": r[0],
            "thread_id": r[1],
            "graph_name": r[2],
            "failed_node": r[3],
            "error_message": r[4],
            "status": r[5],
            "created_at": r[6]
        }
        for r in rows
    ]

def get_open_tickets() -> List[Dict[str, Any]]:
    return get_all_tickets(status_filter="open")