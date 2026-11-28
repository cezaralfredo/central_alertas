import json
import re
from typing import Any, Dict, List, Optional
from sqlmodel import Session, select

from app.llm.router import llm_router
from app.models import KnowledgeArticle, MonitoredAsset, Station


TOKEN_RE = re.compile(r"[a-zA-Z0-9À-ÿ]{3,}")


def _tokenize(text: str) -> set[str]:
    return {w.lower() for w in TOKEN_RE.findall(text or "")}


def search_knowledge_articles(
    query: str,
    session: Session,
    category: Optional[str] = None,
    top_k: int = 4,
) -> List[KnowledgeArticle]:
    """Hybrid keyword & token-overlap retrieval over technical manuals and field procedures."""
    stmt = select(KnowledgeArticle)
    if category:
        stmt = stmt.where(KnowledgeArticle.category == category)
    all_articles = list(session.exec(stmt).all())
    if not query or not query.strip():
        return all_articles[:top_k]

    q_lower = query.lower().strip()
    q_tokens = _tokenize(query)
    scored: List[tuple[float, KnowledgeArticle]] = []

    for art in all_articles:
        haystack_high = f"{art.title} {art.tags} {art.symptom_keywords} {art.equipment_brand}".lower()
        haystack_body = art.solution_steps.lower()
        score = 0.0
        if q_lower in haystack_high:
            score += 8.0
        if q_lower in haystack_body:
            score += 4.0

        high_tokens = _tokenize(haystack_high)
        body_tokens = _tokenize(haystack_body)
        score += len(q_tokens & high_tokens) * 2.5
        score += len(q_tokens & body_tokens) * 1.0
        if score > 0:
            scored.append((score, art))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [art for _, art in scored[:top_k]]


CONSULTANT_SYSTEM_PROMPT = """Você é o Consultor Técnico IA de Campo da QOS Tec (Fortaleza - CE), especialista em sistemas IMEX / Xpert / MetaPosto, concentradores Companytec / Horustech, consoles ATG Veeder-Root, TEF/SiTef e regras fiscais SEFAZ-CE.

Use os artigos da Base de Conhecimento (RAG) e o estado atual do posto (se fornecido) para responder de forma prática, direta e didática.
Sempre deixe explícito:
1) Diagnóstico provável e camada afetada (Pista, Rede Local ou Nuvem/Fiscal);
2) Passo a passo objetivo de verificação;
3) Limite de responsabilidade (o que cabe ao Representante do Sistema vs. TI do Posto, Assistência de Bombas ou Contabilidade).

Responda ESTRITAMENTE em JSON válido:
{
  "answer": "resposta técnica estruturada em texto claro (pode usar quebras de linha)",
  "layer": "PISTA | REDE_LOCAL | NUVEM_FISCAL | GERAL",
  "scope_owner": "REPRESENTANTE | TI_POSTO | TECNICO_BOMBA | CONTADOR",
  "checklist": ["passo 1", "passo 2", "passo 3"]
}"""


async def answer_field_question(
    question: str,
    session: Session,
    station_id: Optional[int] = None,
) -> Dict[str, Any]:
    matched = search_knowledge_articles(question, session=session, top_k=3)
    station_ctx = None
    if station_id:
        st = session.get(Station, station_id)
        if st:
            assets = session.exec(select(MonitoredAsset).where(MonitoredAsset.station_id == st.id)).all()
            station_ctx = {
                "name": st.name,
                "erp_system": st.erp_system,
                "has_local_it": st.has_local_it,
                "overall_status": st.overall_status,
                "cert_days_remaining": st.cert_days_remaining,
                "failing_assets": [
                    {"name": a.name, "layer": a.layer, "target": a.target, "details": a.details}
                    for a in assets
                    if a.status != "OK"
                ],
            }

    rag_payload = {
        "question": question,
        "station_context": station_ctx,
        "knowledge_base_matches": [
            {
                "id": m.id,
                "title": m.title,
                "category": m.category,
                "equipment_brand": m.equipment_brand,
                "scope_owner": m.scope_owner,
                "solution_steps": m.solution_steps,
            }
            for m in matched
        ],
    }

    llm_json, provider_used = await llm_router.complete_json(
        system_prompt=CONSULTANT_SYSTEM_PROMPT,
        user_prompt=json.dumps(rag_payload, ensure_ascii=False),
        session=session,
    )

    if llm_json and isinstance(llm_json, dict) and llm_json.get("answer"):
        return {
            "answer": llm_json["answer"],
            "layer": llm_json.get("layer", "GERAL"),
            "scope_owner": llm_json.get("scope_owner", matched[0].scope_owner if matched else "REPRESENTANTE"),
            "checklist": llm_json.get("checklist", []),
            "provider_used": provider_used,
            "sources": [
                {"id": m.id, "title": m.title, "category": m.category, "scope_owner": m.scope_owner}
                for m in matched
            ],
        }

    # Deterministic RAG fallback when no LLM API key is configured
    if matched:
        top = matched[0]
        steps = [line.strip("- •0123456789. ") for line in top.solution_steps.splitlines() if line.strip()]
        prefix = f"[Baseado no procedimento '{top.title}' ({top.equipment_brand})]\n\n"
        if station_ctx:
            prefix += f"Contexto do posto '{station_ctx['name']}': Status={station_ctx['overall_status']}, Cert A1={station_ctx['cert_days_remaining']}d.\n\n"
        return {
            "answer": prefix + top.solution_steps,
            "layer": (
                "PISTA"
                if top.category in ("CONCENTRADOR", "ATG_TANQUES")
                else ("NUVEM_FISCAL" if top.category == "SEFAZ_CE" else "REDE_LOCAL")
            ),
            "scope_owner": top.scope_owner,
            "checklist": steps[:5],
            "provider_used": "rag_local_kb",
            "sources": [
                {"id": m.id, "title": m.title, "category": m.category, "scope_owner": m.scope_owner}
                for m in matched
            ],
        }

    return {
        "answer": (
            "Não encontrei um artigo exato com esses termos na Base de Conhecimento local. "
            "Aplique a Regra dos 3 Testes: (1) valide se o Concentrador responde ping/porta TCP, "
            "(2) confira se os serviços Integrador e SiTef estão 'Running' no servidor Windows, "
            "e (3) verifique link de internet, Certificado A1 e status da SEFAZ-CE."
        ),
        "layer": "GERAL",
        "scope_owner": "REPRESENTANTE",
        "checklist": [
            "Testar ping/socket TCP do Concentrador e ATG",
            "Checar serviços Windows (ImexIntegradorPista, SiTefService, ImexCloudSync)",
            "Validar Certificado Digital A1 e conectividade SEFAZ-CE",
        ],
        "provider_used": "rag_local_kb",
        "sources": [],
    }
