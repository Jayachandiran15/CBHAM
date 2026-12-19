import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.graph import graph_service
from app.models.auth import User
from app.models.experiment import Experiment
from app.models.verification import Claim, Evidence
from app.schemas.graph import GraphEdgeOut, GraphNodeOut, GraphQueryRequest, GraphResponse

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])


def _ensure_experiment_access(exp: Experiment, user: User) -> None:
    role = user.role.name if user.role else ""
    if exp.owner_id != user.id and role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden experiment graph access.")


@router.get("/experiment/{experiment_id}", response_model=GraphResponse)
def get_experiment_graph(
    experiment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exp = db.scalar(select(Experiment).where(Experiment.id == experiment_id))
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    _ensure_experiment_access(exp, current_user)

    payload = graph_service.build_experiment_graph_from_db(db, experiment_id)
    synced = graph_service.sync_to_neo4j(payload)
    return GraphResponse(
        nodes=[GraphNodeOut(**n) for n in payload.nodes],
        edges=[GraphEdgeOut(**e) for e in payload.edges],
        source="neo4j" if synced else payload.source,
        neo4j_connected=synced,
    )


@router.get("/claim/{claim_id}", response_model=GraphResponse)
def get_claim_subgraph(
    claim_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    claim = db.execute(
        select(Claim)
        .options(
            joinedload(Claim.hallucination_result),
            joinedload(Claim.evidence_items).joinedload(Evidence.source),
        )
        .where(Claim.id == claim_id)
    ).unique().scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")

    nodes = [
        GraphNodeOut(
            id=f"claim:{claim.id}",
            node_type="Claim",
            label=claim.claim_text[:90],
            data={"claim_text": claim.claim_text, "claim_type": claim.claim_type},
        )
    ]
    edges = []
    if claim.hallucination_result:
        hr = claim.hallucination_result
        v_id = f"verdict:{hr.id}"
        nodes.append(
            GraphNodeOut(
                id=v_id,
                node_type="HallucinationVerdict",
                label=hr.verdict.upper(),
                data={"verdict": hr.verdict, "confidence": hr.confidence, "explanation": hr.explanation},
            )
        )
        edges.append(GraphEdgeOut(id=f"{claim.id}->verdict", source=f"claim:{claim.id}", target=v_id, relation="HAS_VERDICT"))

    for ev in claim.evidence_items:
        ev_id = f"evidence:{ev.id}"
        nodes.append(
            GraphNodeOut(
                id=ev_id,
                node_type="Evidence",
                label=ev.source.title if ev.source else "Evidence",
                data={"passage_text": ev.passage_text, "rerank_score": ev.rerank_score},
            )
        )
        edges.append(GraphEdgeOut(id=f"{claim.id}->{ev.id}", source=f"claim:{claim.id}", target=ev_id, relation="RETRIEVED_EVIDENCE"))

    return GraphResponse(
        nodes=nodes,
        edges=edges,
        source="relational_projection",
        neo4j_connected=graph_service.is_available(),
    )


@router.post("/query", response_model=GraphResponse)
def query_experiment_graph(
    payload: GraphQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exp = db.scalar(select(Experiment).where(Experiment.id == payload.experiment_id))
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    _ensure_experiment_access(exp, current_user)

    full = graph_service.build_experiment_graph_from_db(db, payload.experiment_id)
    allowed_types = set(payload.node_types) if payload.node_types else None
    query_low = (payload.search or "").strip().lower()

    filtered_nodes = []
    for node in full.nodes:
        if allowed_types and node["node_type"] not in allowed_types:
            continue
        if query_low and query_low not in node["label"].lower() and query_low not in str(node["data"]).lower():
            continue
        filtered_nodes.append(node)

    kept_ids = {n["id"] for n in filtered_nodes}
    filtered_edges = [
        e for e in full.edges if e["source"] in kept_ids and e["target"] in kept_ids
    ]

    return GraphResponse(
        nodes=[GraphNodeOut(**n) for n in filtered_nodes],
        edges=[GraphEdgeOut(**e) for e in filtered_edges],
        source=full.source,
        neo4j_connected=graph_service.is_available(),
    )
