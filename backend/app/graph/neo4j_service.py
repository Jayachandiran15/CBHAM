from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import uuid

from neo4j import GraphDatabase
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.logging import get_logger
from app.models.analytics import BiasResult
from app.models.experiment import Experiment, ExperimentModel, PromptVariant, Response
from app.models.verification import Claim, Evidence

logger = get_logger("cbham.graph")


@dataclass
class GraphPayload:
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    source: str  # "neo4j" | "relational_projection"
    neo4j_connected: bool


class Neo4jGraphService:
    """Manages Neo4j graph synchronization and canonical graph projection."""

    def __init__(self) -> None:
        self.uri = settings.NEO4J_URI
        self.user = settings.NEO4J_USER
        self.password = settings.NEO4J_PASSWORD

    def _get_driver(self):
        return GraphDatabase.driver(
            self.uri,
            auth=(self.user, self.password),
            connection_timeout=2.0,
        )

    def is_available(self) -> bool:
        try:
            driver = self._get_driver()
            with driver:
                driver.verify_connectivity()
            return True
        except Exception:
            return False

    def build_experiment_graph_from_db(
        self, db: Session, experiment_id: uuid.UUID
    ) -> GraphPayload:
        exp = db.execute(
            select(Experiment)
            .options(
                joinedload(Experiment.model_links).joinedload(ExperimentModel.model),
                joinedload(Experiment.prompts),
                joinedload(Experiment.bias_results),
            )
            .where(Experiment.id == experiment_id)
        ).unique().scalar_one_or_none()

        if not exp:
            raise ValueError(f"Experiment {experiment_id} not found.")

        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        seen_nodes: set[str] = set()

        def add_node(node_id: str, node_type: str, label: str, data: Dict[str, Any]):
            if node_id in seen_nodes:
                return
            seen_nodes.add(node_id)
            nodes.append(
                {
                    "id": node_id,
                    "node_type": node_type,
                    "label": label,
                    "data": data,
                }
            )

        def add_edge(source: str, target: str, relation: str):
            edges.append(
                {
                    "id": f"{source}->{relation}->{target}",
                    "source": source,
                    "target": target,
                    "relation": relation,
                }
            )

        exp_node = f"exp:{exp.id}"
        add_node(
            exp_node,
            "Experiment",
            exp.title,
            {"status": exp.status, "experiment_type": exp.experiment_type},
        )

        model_map = {link.model.id: link.model for link in exp.model_links if link.model}
        for model in model_map.values():
            m_node = f"model:{model.id}"
            add_node(
                m_node,
                "Model",
                model.display_name,
                {"provider": model.provider, "model_name": model.model_name},
            )
            add_edge(exp_node, m_node, "EVALUATES_MODEL")

        prompt_ids = [p.id for p in exp.prompts]
        for prompt in exp.prompts:
            p_node = f"prompt:{prompt.id}"
            add_node(
                p_node,
                "Prompt",
                prompt.raw_text[:80],
                {
                    "raw_text": prompt.raw_text,
                    "category": prompt.category,
                    "leading_score": prompt.leading_score,
                },
            )
            add_edge(exp_node, p_node, "TESTS_PROMPT")

        variants = (
            db.scalars(select(PromptVariant).where(PromptVariant.prompt_id.in_(prompt_ids))).all()
            if prompt_ids
            else []
        )
        variant_map = {v.id: v for v in variants}
        responses = (
            db.scalars(
                select(Response).where(Response.prompt_variant_id.in_(list(variant_map.keys())))
            ).all()
            if variant_map
            else []
        )
        resp_ids = [r.id for r in responses]
        claims = (
            db.scalars(
                select(Claim)
                .options(
                    joinedload(Claim.hallucination_result),
                    joinedload(Claim.evidence_items).joinedload(Evidence.source),
                )
                .where(Claim.response_id.in_(resp_ids))
            ).unique().all()
            if resp_ids
            else []
        )

        for resp in responses[:24]:
            v = variant_map.get(resp.prompt_variant_id)
            m = model_map.get(resp.model_id)
            r_node = f"resp:{resp.id}"
            add_node(
                r_node,
                "Response",
                f"{m.display_name if m else 'Model'} ({v.condition_type if v else 'base'})",
                {
                    "raw_text": resp.raw_text[:280],
                    "latency_ms": resp.latency_ms,
                    "condition_type": v.condition_type if v else None,
                    "bias_category": v.bias_category if v else None,
                },
            )
            if v:
                add_edge(f"prompt:{v.prompt_id}", r_node, "GENERATED_RESPONSE")
            if m:
                add_edge(f"model:{m.id}", r_node, "PRODUCED")

        for claim in claims:
            c_node = f"claim:{claim.id}"
            add_node(
                c_node,
                "Claim",
                claim.claim_text[:90],
                {
                    "claim_text": claim.claim_text,
                    "claim_type": claim.claim_type,
                    "entities": claim.entities,
                    "dates": claim.dates,
                },
            )
            add_edge(f"resp:{claim.response_id}", c_node, "CONTAINS_CLAIM")

            if claim.hallucination_result:
                hr = claim.hallucination_result
                v_node = f"verdict:{hr.id}"
                add_node(
                    v_node,
                    "HallucinationVerdict",
                    hr.verdict.upper(),
                    {
                        "verdict": hr.verdict,
                        "confidence": hr.confidence,
                        "explanation": hr.explanation,
                    },
                )
                add_edge(c_node, v_node, "HAS_VERDICT")

            for ev in claim.evidence_items[:2]:
                ev_node = f"evidence:{ev.id}"
                add_node(
                    ev_node,
                    "Evidence",
                    ev.source.title if ev.source else "Evidence Passage",
                    {
                        "passage_text": ev.passage_text,
                        "url": ev.source.url if ev.source else None,
                        "rerank_score": ev.rerank_score,
                    },
                )
                add_edge(c_node, ev_node, "RETRIEVED_EVIDENCE")

        for bias in exp.bias_results:
            b_node = f"bias:{bias.id}"
            add_node(
                b_node,
                "BiasIndicator",
                f"{bias.bias_category}: {bias.bias_score:.2f}",
                {
                    "bias_category": bias.bias_category,
                    "bias_score": bias.bias_score,
                    "measured_difference": bias.measured_difference,
                    "explanation": bias.explanation,
                },
            )
            add_edge(exp_node, b_node, "DETECTED_BIAS")
            if f"model:{bias.model_id}" in seen_nodes:
                add_edge(f"model:{bias.model_id}", b_node, "EXHIBITS_PATTERN")

        return GraphPayload(
            nodes=nodes,
            edges=edges,
            source="relational_projection",
            neo4j_connected=False,
        )

    def sync_to_neo4j(self, payload: GraphPayload) -> bool:
        try:
            driver = self._get_driver()
            with driver:
                with driver.session() as session:
                    for node in payload.nodes:
                        label = "".join(ch for ch in node["node_type"] if ch.isalnum())
                        session.run(
                            f"MERGE (n:{label} {{id: $id}}) SET n.label = $label, n.node_type = $node_type",
                            id=node["id"],
                            label=node["label"],
                            node_type=node["node_type"],
                        )
                    for edge in payload.edges:
                        rel = "".join(ch for ch in edge["relation"] if ch.isalnum() or ch == "_")
                        session.run(
                            f"MATCH (a {{id: $src}}), (b {{id: $tgt}}) MERGE (a)-[r:{rel}]->(b)",
                            src=edge["source"],
                            tgt=edge["target"],
                        )
            return True
        except Exception as exc:
            logger.debug("Neo4j sync skipped (unavailable)", extra={"error": str(exc)})
            return False


graph_service = Neo4jGraphService()


def try_sync_experiment_to_graph(db: Session, experiment_id: uuid.UUID) -> bool:
    payload = graph_service.build_experiment_graph_from_db(db, experiment_id)
    return graph_service.sync_to_neo4j(payload)
