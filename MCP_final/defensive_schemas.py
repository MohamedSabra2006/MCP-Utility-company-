"""
defensive_schemas.py
Defensive schemas for Smart Grid telemetry, SCADA pings, and circuit isolations.
Integrates Pydantic DAG task validation and environment feedback schemas.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator
import networkx as nx

# --- Outage & Grid Tool Schemas ---

class SCADAPingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    meter_id: str = Field(..., pattern=r"^NC-MTR-[0-9]{5}$", description="Target meter ID format: NC-MTR-XXXXX")
    substation_id: str = Field(..., min_length=3)
    inspector_note: Optional[str] = Field(default="", description="Inspector rationale or diagnostic note")


class HighVoltageIsolationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    feeder_id: str = Field(..., pattern=r"^FDR-[0-9]{3,4}$")
    substation_id: str = Field(..., min_length=3)
    authorized_operator_id: str = Field(..., min_length=4)
    emergency_reason: str = Field(..., min_length=10)


class FieldCrewStatusInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket_id: str = Field(..., pattern=r"^TCK-[A-Z0-9]{8}$")
    crew_unit_id: str = Field(..., min_length=3)
    clearance_granted: bool = Field(...)
    field_notes: str = Field(default="")


# --- Environment & Grounded Feedback Schema ---

class EnvironmentFeedbackSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    success: bool
    score: float = Field(ge=0.0, le=1.0)
    details: List[str] = Field(default_factory=list)


# --- Structured Task Plan Validation Schema ---

class OutageTask(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]*$")
    instruction: str = Field(min_length=5)
    depends_on: list[str] = Field(default_factory=list)


class OutagePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=5)
    tasks: list[OutageTask] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_dag(self) -> "OutagePlan":
        ids = [t.id for t in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("Task ids must be unique.")
        known = set(ids)
        for t in self.tasks:
            missing = set(t.depends_on) - known
            if missing:
                raise ValueError(f"{t.id} has unknown dependencies: {sorted(missing)}")
            if t.id in t.depends_on:
                raise ValueError(f"{t.id} cannot depend on itself")

        # Graph acyclicity check using NetworkX
        g = nx.DiGraph()
        g.add_nodes_from(ids)
        g.add_edges_from((dep, t.id) for t in self.tasks for dep in t.depends_on)
        
        if not nx.is_directed_acyclic_graph(g):
            cycle = nx.find_cycle(g)
            blocked = sorted({node for edge in cycle for node in edge[:2]})
            raise ValueError(f"Cycle detected in plan graph! Blocked tasks: {blocked}")
        return self