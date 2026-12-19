// Neo4j Knowledge Graph Schema Constraints & Indexes for CBHAM
CREATE CONSTRAINT cbham_experiment_id IF NOT EXISTS FOR (e:Experiment) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT cbham_prompt_id IF NOT EXISTS FOR (p:Prompt) REQUIRE p.id IS UNIQUE;
CREATE CONSTRAINT cbham_model_id IF NOT EXISTS FOR (m:Model) REQUIRE m.id IS UNIQUE;
CREATE CONSTRAINT cbham_response_id IF NOT EXISTS FOR (r:Response) REQUIRE r.id IS UNIQUE;
CREATE CONSTRAINT cbham_claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT cbham_evidence_id IF NOT EXISTS FOR (ev:Evidence) REQUIRE ev.id IS UNIQUE;
CREATE CONSTRAINT cbham_verdict_id IF NOT EXISTS FOR (v:HallucinationVerdict) REQUIRE v.id IS UNIQUE;
CREATE CONSTRAINT cbham_bias_id IF NOT EXISTS FOR (b:BiasIndicator) REQUIRE b.id IS UNIQUE;
