# BUILD-08 Canonical Specification 
Product Overview  
Whetzy is an autonomous learning platform that measures and validates technological competency through a structured ecosystem of tracks, skills, questions, assessments, and adaptive algorithms.  
The system evolves without rearchitecting: it integrates with existing PostgreSQL, FastAPI monolith, and current infrastructure. No microservices, no new services. 
Capabilities  
Capability A: Integrity (55.1-55.4)  
55.1: Accounts and authentication  
55.2: Audit trails  
55.3: Metrics without contamination  
55.4: Coherent payments 
Capability B: Operations (55.5-55.10)  
55.5: Metrics registry  
55.6: Dashboard  
55.7: Tracing  
55.8: Alerts  
55.9: Tutor  
55.10: Economics 
Capability C: Intelligence (55.11-55.16)  
55.11: Semantic data  
55.12: Competencies  
55.13: Quality  
55.14: Evidence  
55.15: Content Studio 
Capability D: Future Readiness (55.17)  
55.17: Written contracts for credentials, organizations and API 
## Architectural Decisions (ADRs)  
ADR-1 -- Monolith, not microservices (2026-09-07)  
**Decision:** FastAPI monolith with internal service boundaries (content, engine, gamification).  
**Reason:** Single-person team, low traffic in early stage, microservices complexity not justified.  
**Alternatives discarded:** Kubernetes + separate services (too much operational overhead).  
**Status:** Implemented -- master branch is a single FastAPI application. 
ADR-2 -- Groq + qwen3.8-27b for AI tutor (2026-09-07)  
**Decision:** Groq inference API with qwen/qwen3.8-27b.  
**Reason:** Available, cost-effective, meets performance requirements for tutor functionality.  
**Status:** Partially implemented -- Groq API connection exists but quota and safety controls need validation. 
ADR-40 -- Account structure and payment model (2026-10-31)  
**Decision:** Account structure with Free/Pro/Pro Max tiers, Paddle for web payments, signed webhooks (H.29).  
**Reason:** Commercial model requires clear tier differentiation and verified payment processing.  
**Status:** Implemented -- tier structure exists; Paddle integration partially verified. 
## Master Catalog  
Per CATALOGO_MAESTRO.md, this is the single source of truth for:  
- Tracks: All canonical educational tracks with metadata, objectives, and skill mappings  
- Certifications: Defined certification paths and requirements  
- Sources: Content provenance and volume tracking  
- Volumes: Question counts, lesson counts, assessment structure  
**Rules:**  
- Each entry has a reproduction command (python scripts/check_question_bank.py, python scripts/check_docs.py, pytest tests/content).  
- When CATALOGO_MAESTRO.md conflicts with other docs, it takes precedence.  
## System Architecture 
Frontend: React + Capacitor, whetzy.com / whetzy.pages.dev, HTTPS/REST  
Backend: FastAPI monolith, api.whetzy.com, Railway PostgreSQL  
AI Tutor: Groq API with qwen3.8-27b  
Payments: Paddle (Paddle.js en /checkout + webhook firmado)  
BM25 index: in-memory, built at startup from DB  
Ledger: docs/AUTONOMOUS_STATE.md, states TODO/DONE/BLOCKED/HUMAN-BLOCKED/PARCIAL/REFUTADA/REGRESION/RESUELTA/CORREGIDA 
## Business Rules (Commercial Model)  
Tiers: Free, Pro, Pro Max  
Free: Retains documented learning engine, simulations, final assessment, and certificate functionality  
Pro: Enhanced permissions matching documented benefits  
Pro Max: Unlimited tutor entitlement + Pro benefits  
Key Rules: Free retains learning engine, simulations, assessment, certificate  
Pro/Pro Max permissions match documented benefits  
Pro Max unlimited tutor entitlement must not be confused with other features  
All usage limits, quotas, and subscription transitions must be verified  
Payment via Paddle with webhook verification (H.29)  
Refunds must not erase the historical financial record 
## Acceptance Criteria for Specification  
- All 4 capabilities with 55 blocks are documented  
- All active ADRs are identified and reconciled (ADR-1, ADR-2, ADR-40+)  
- Master catalog (CATALOGO_MAESTRO.md) is the single source of truth for tracks/certifications  
- Architecture documented: FastAPI monolith + PostgreSQL + Groq AI tutor + Paddle payments  
- Business rules: Free/Pro/Pro Max tiers with specific entitlements documented  
- Autonomous state ledger format documented and verified  
- Full ADR inventory (all ADRs in docs/DECISIONS.md catalogued)  
- Complete business rule specifications (all 55 blocks mapped to requirements)  
- API contract specifications for all endpoints  
- Test requirements for each capability and block  
- Production infrastructure requirements verified or explicitly separated as external blockers  
- All external blockers documented with precise reasons 
## Remaining Work to Complete Specification  
1. Full ADR inventory: Catalogue all ADRs in docs/DECISIONS.md and classify each  
2. Complete business rule mapping: Map all 55 blocks to their actual implementation state  
3. API contract reconciliation: Document all endpoints, schemas, and consumers  
4. Adaptive engine verification: Validate BKT, FSRS, Elo, Thompson Sampling implementations  
5. Educational content completion: Verify all tracks in CATALOGO_MAESTRO.md are valid and connected  
6. Security completion: Verify authentication, authorization, and security controls  
7. Production infrastructure: Verify or document all external blockers

## Evolución objetivo posterior — Whetzy Cognitive Engine (2026-11-29)

La arquitectura WCE se especifica en ../WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md. Es una evolución longitudinal y multidimensional sobre el baseline BKT/FSRS/Elo/IRT, no una sustitución de las cuatro capacidades ni de los 17 bloques de la serie 55. Las fases C0–C10 aún no son IDs del ledger. La primera fase es auditoría de solo lectura; shadow mode, evaluación y aprobación preceden a cualquier promoción.

