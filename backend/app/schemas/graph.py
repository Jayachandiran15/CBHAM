import uuid
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GraphNodeOut(BaseModel):
    id: str
    node_type: str
    label: str
    data: Dict[str, Any] = Field(default_factory=dict)


class GraphEdgeOut(BaseModel):
    id: str
    source: str
    target: str
    relation: str


class GraphResponse(BaseModel):
    nodes: List[GraphNodeOut]
    edges: List[GraphEdgeOut]
    source: str
    neo4j_connected: bool


class GraphQueryRequest(BaseModel):
    experiment_id: uuid.UUID
    search: Optional[str] = Field(None, max_length=200)
    node_types: Optional[List[str]] = None
