from pydantic import BaseModel, Field
from typing import Optional, Dict, Any

class HITLTask(BaseModel):
    task_id: str
    graph_id: str
    status: str = "pending"
    proposed_credit_amount: float
    reason: str
    metadata: Optional[Dict[str, Any]] = None

class FailureTicket(BaseModel):
    ticket_id: str
    dispute_id: str
    error_code: str
    description: str
    severity: str = "HIGH"
    status: str = "OPEN"