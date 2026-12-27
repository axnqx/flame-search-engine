"""Corpus-aware BM25 with explainable phrase, title, role, and trust boosts."""
from __future__ import annotations
import math
from app.utils.text_processing import normalize_text, terms

ROLE_INTENTS = {
    "finance": {"price", "pricing", "cost", "fee", "billing", "charge", "budget", "revenue", "free", "monthly", "payment"},
    "engineering": {"api", "cpu", "memory", "latency", "performance", "implementation", "limit", "runtime", "configuration", "throughput", "architecture"},
    "security": {"security", "secure", "isolation", "encryption", "auth", "authentication", "permission", "vulnerability", "patch", "tenant", "tenants", "isolated", "isolates", "fixes", "credential"},
    "legal": {"statute", "regulation", "court", "opinion", "law", "jurisdiction", "compliance", "case", "ruling"},
    "emergency response": {"emergency", "disaster", "relief", "shelter", "safety", "incident", "evacuation", "response", "medical", "logistics"},
    "event planning": {"event", "festival", "venue", "capacity", "permit", "crowd", "schedule", "vendor", "stage", "sanitation"},
}

ROLE_ALIASES = {
    "emergency response": (
        "disaster relief",
        "relief coordinator",
        "emergency management",
        "emergency response",
    ),
    "event planning": (
        "event planner",
        "event planning",
        "festival planner",
        "festival",
    ),
}

def _role_terms(role: str | None) -> set[str]:
    if not role:
        return set()
    normalized = normalize_text(role)
    known = set()
    for name, values in ROLE_INTENTS.items():
        aliases = ROLE_ALIASES.get(name, ())
        if name in normalized or any(alias in normalized for alias in aliases):
            known.update(values)
    # Keep the literal role words as a weak signal for custom roles, while
    # letting the intent vocabulary do the useful semantic matching.
    return known | set(terms(role))

def rank_documents(query: str, documents: list[dict], role: str | None = None) -> list[float]:
    """Return one deterministic weighted BM25 score for each title/text/trust record."""
    query_terms = list(dict.fromkeys(terms(query)))
    if not query_terms:
        return [0.0] * len(documents)
    tokenized = []
    title_terms = []
    for document in documents:
        title_terms.append(terms(str(document.get("title", "")), keep_stop_words=True))
        tokenized.append(terms(str(document.get("text", "")), keep_stop_words=True))
    count = len(documents)
    lengths = [len(title) + len(body) for title, body in zip(title_terms, tokenized)]
    average_length = sum(lengths) / max(1, count)
    document_frequency = {term: sum(1 for title, body in zip(title_terms, tokenized) if term in title or term in body) for term in query_terms}
    role_terms = _role_terms(role)
    phrase = normalize_text(query)
    output: list[float] = []
    for index, document in enumerate(documents):
        title = str(document.get("title", ""))
        body = str(document.get("text", ""))
        normalized_title = normalize_text(title)
        normalized_body = normalize_text(body)
        length = max(1, lengths[index])
        score = 0.0
        for term in query_terms:
            df = document_frequency[term]
            idf = math.log(1.0 + (count - df + 0.5) / (df + 0.5))
            body_tf = tokenized[index].count(term)
            title_tf = title_terms[index].count(term)
            tf = body_tf + 2.0 * title_tf
            denominator = tf + 1.5 * (1.0 - 0.75 + 0.75 * length / max(1.0, average_length))
            score += idf * tf * 2.5 / denominator if denominator else 0.0
        if not any(term in title_terms[index] or term in tokenized[index] for term in query_terms):
            output.append(0.0)
            continue
        if phrase and phrase in normalized_title:
            score += 5.0
        elif phrase and phrase in normalized_body:
            score += 2.0
        matched_role_terms = role_terms.intersection(terms(title + " " + body))
        score += min(8.0, 2.0 * len(matched_role_terms))
        if role and normalize_text(role) in normalized_title:
            score += 3.0
        elif role and normalize_text(role) in normalized_body:
            score += 1.5
        trust = float(document.get("trust", 0.5))
        score += 0.2 * max(0.0, min(1.0, trust))
        output.append(round(score, 6))
    return output

def score(query: str, title: str, text: str, role: str | None = None) -> float:
    return rank_documents(query, [{"title": title, "text": text}], role)[0]

def rank_slices(query: str, slices, role: str | None = None):
    corpus = [{"title": item.title, "text": item.content} for item in slices]
    values = rank_documents(query, corpus, role)
    return [item for _, item in sorted(zip(values, slices), key=lambda pair: (-pair[0], pair[1].slice_id))]
