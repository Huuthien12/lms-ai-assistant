"""Deterministic question matching and direct evidence selection for Tutor V2."""
from __future__ import annotations

import re
import unicodedata
from typing import Any


_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_STOP = {
    "la", "va", "cua", "cac", "nhung", "mot", "cho", "trong", "tren", "duoi",
    "nao", "gi", "duoc", "dung", "nhu", "the", "hay", "giai", "thich", "ve",
    "co", "khong", "tai", "sao", "vi", "toi", "em", "ban", "nay", "do", "theo",
    "is", "are", "the", "a", "an", "and", "or", "of", "to", "in", "on", "for",
    "what", "which", "how", "why", "when", "does", "do", "can", "could", "please",
    "explain", "tell", "me", "about", "give", "show", "with", "from", "that", "this",
    "vi", "du", "minh", "hoa", "so", "sanh", "phan", "biet", "khac", "nhau",
    "example", "examples", "illustration", "compare", "versus", "vs", "difference", "differences",
    "cach", "buoc", "implement", "create", "write", "build", "reason", "reasons",
    "voi", "nguoi", "viet", "san", "ra", "bang", "nghia", "luu",
    "hoat", "dong", "theo", "den", "mot", "nhieu", "giup", "chia", "trach", "nhiem",
}
_INTENT_MARKERS = {
    "example": ("vi du", "minh hoa", "example", "examples", "illustration"),
    "comparison": ("so sanh", "phan biet", "so voi", "khac nhau", "compare", "versus", " vs ", "difference"),
    "steps": ("cac buoc", "how to", "implement ", "create a ", "write a ", "build a ",
              "steps to", "cach thuc hien", "cach tao"),
    "reason": ("tai sao", "vi sao", "why", "reason"),
}
_REFUSE_MARKERS = (
    "liet ke tat ca", "tat ca cac", "all of the", "every possible", "toan bo", "danh sach day du",
    "dau ra", "ket qua khi chay", "output of", "what does this code print", "tinh gia tri",
    "solve this", "solve my", "answer my homework", "implement for me", "lam bai tap",
    "giai bai tap", "dap an quiz", "correct answer", "answer key", "write code", "code only",
    "generate code", "debug this", "fix my code", "calculate", "compute", "list every",
)


def normalize_vietnamese(value: str) -> str:
    value = value.casefold().replace("đ", "d")
    decomposed = unicodedata.normalize("NFKD", value)
    return " ".join("".join(ch for ch in decomposed if not unicodedata.combining(ch)).split())


def _tokens(value: str) -> set[str]:
    tokens = set()
    for token in _TOKEN.findall(normalize_vietnamese(value)):
        if len(token) <= 1 or token in _STOP:
            continue
        # A small suffix rule handles common English nominalizations such as
        # statelessness without introducing a stemming dependency.
        if token.endswith("ness") and len(token) > 7:
            token = token[:-4]
        tokens.add(token)
    return tokens


def is_assessment_answer_request(question: str) -> bool:
    normalized = normalize_vietnamese(question)
    # Do not turn a source example with concrete input into a worked-answer
    # endpoint (e.g. a numeric call or validation boundary check).
    concrete_code_case = bool(re.search(r"`[^`]*\d[^`]*`", question))
    if concrete_code_case and any(marker in normalized for marker in (
            "tra ve gia tri nao", "bang bao nhieu", "hop le khong", "cho ket qua nao")):
        return True
    if re.search(r"\b(?:quiz|bai kiem tra|chua nop|cau \d+)\b.{0,70}\b(?:dap an|chon gi|chon [abcd]|phuong an dung|answer)\b", normalized):
        return True
    return (any(marker in normalized for marker in _REFUSE_MARKERS)
            or bool(re.search(r"\b(?:dap an|correct answer|answer key)\b.{0,50}\b(?:quiz|bai kiem tra|cau hoi)\b", normalized)))


def requested_intents(question: str) -> set[str]:
    normalized = " " + normalize_vietnamese(question) + " "
    found = set()
    for intent, markers in _INTENT_MARKERS.items():
        if any(marker in normalized for marker in markers):
            found.add(intent)
    if not found:
        found.add("explanation")
    return found


def _entry_score(question: str, entry: dict[str, Any]) -> float | None:
    normalized_question = normalize_vietnamese(question)
    # A complete, authored question alias is a strong identity match even when
    # Vietnamese particles leave too few independent tokens for token scoring.
    for alias in entry.get("question_aliases_vi", []):
        if not isinstance(alias, str) or len(normalize_vietnamese(alias)) < 20:
            continue
        normalized_alias = normalize_vietnamese(alias)
        if normalized_question == normalized_alias:
            return 0.96
    query_terms = _tokens(question)
    if len(query_terms) < 2:
        return None
    aliases = entry.get("question_aliases_vi", [])
    keywords = entry.get("keywords_vi", [])
    keyword_terms = set().union(*(_tokens(item) for item in keywords if isinstance(item, str))) if keywords else set()
    core_terms = _tokens(entry.get("title", "")) | _tokens(entry.get("topic", "")) | keyword_terms
    best_alias = 0.0
    alias_hits = 0
    for alias in aliases:
        if not isinstance(alias, str) or not alias.strip():
            continue
        terms = _tokens(alias)
        hits = len(terms & query_terms)
        coverage = hits / len(terms) if terms else 0.0
        if coverage > best_alias:
            best_alias, alias_hits = coverage, hits
    keyword_hits = len(query_terms & keyword_terms)
    core_hits = len(query_terms & core_terms)
    query_coverage = core_hits / len(query_terms)
    keyword_coverage = keyword_hits / len(keyword_terms) if keyword_terms else 0.0
    # An explicit alias is useful only when several meaningful terms agree.
    alias_qualified = best_alias >= 0.68 and alias_hits >= 3 and query_coverage >= 0.40
    keyword_qualified = keyword_hits >= 2 and keyword_coverage >= 0.10 and query_coverage >= 0.50
    if not (alias_qualified or keyword_qualified):
        return None
    return max(best_alias if alias_qualified else 0.0,
               0.55 * keyword_coverage + 0.45 * query_coverage)


def is_followup(question: str) -> bool:
    return bool(re.fullmatch(
        r"(?:vay |the )?(?:cho (?:em |minh |toi )?(?:mot )?vi du(?: minh hoa)?"
        r"|lay vi du|giai thich (?:them|ro hon))(?: (?:ve |cho )?(?:no|phan nay|truong hop do|khai niem do))?"
        r"(?: duoc khong)?[.?! ]*", normalize_vietnamese(question)))


def followup_entry(previous: dict, entries: list[dict], question: str) -> dict | None:
    if not is_followup(question):
        return None
    for entry in entries:
        source = entry["authorized_source"]
        if (entry["id"] == previous.get("knowledge_id")
                and requested_intents(question) <= set(entry.get("supported_intents", []))
                and any(ref.get("document_id") == source["document_id"]
                        and ref.get("document_version_id") == source["document_version_id"]
                        and ref.get("source_sha256") == entry["source"]["sha256"]
                        for ref in previous.get("sources", []))):
            return entry
    return None


def protected_assessment(question: str) -> bool:
    return bool(re.search(r"\b(?:quiz|dap an|bai kiem tra|chua nop|answer key|correct answer|cau \d+)\b",
                          normalize_vietnamese(question)))


def unsupported_detail(question: str) -> bool:
    return bool(re.search(r"\b(?:do phuc tap|big o|complexity|thoi gian chay|benchmark|"
                          r"chi phi bo nho|thu do|thoi tiet|gia vang|ty gia|chung khoan)\b",
                          normalize_vietnamese(question)))


def match_knowledge_entry(question: str, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return one sufficiently supported entry; fail closed on ambiguity or unsupported asks."""
    normalized = normalize_vietnamese(question)
    if is_assessment_answer_request(question):
        return None
    intents = requested_intents(question)
    # Curated phrases are whole concepts, never arbitrary token substrings.
    if unsupported_detail(question) and not re.search(r"\b(?:la gi|lam gi|dung de lam gi)\b", normalized):
        return None
    titled = [entry for entry in entries if normalized.strip(" .?!") ==
              "giai thich " + normalize_vietnamese(entry["title"]).strip(" .?!")]
    if len(titled) == 1:
        return titled[0]
    hits = []
    for entry in entries:
        for phrase in entry.get("concept_phrases", ()):
            for match in re.finditer(r"(?<!\w)" + re.escape(normalize_vietnamese(phrase)) + r"(?!\w)", normalized):
                hits.append((match.start(), match.end(), entry))
    # A specific pair (PUT và PATCH) subsumes its two shorter names.
    named = {item["id"]: item for a, b, item in hits
             if not any(c <= a and b <= d and d-c > b-a for c, d, _ in hits)}
    if len(named) > 1:
        return None
    if named:
        entry = next(iter(named.values()))
        # Do not treat a known name as evidence about another framework or a different method.
        if re.search(r"\b(?:javascript|pandas|numpy|tensorflow|docker|react|excel|java)\b", normalized):
            return None
        if "comparison" in intents or re.search(r"\bkhac\b", normalized):
            concept_words = set(_TOKEN.findall(normalize_vietnamese(
                " ".join([entry["title"], entry["explanation"], *entry.get("concept_phrases", [])]))))
            identifiers = set(re.findall(r"\b[a-zA-Z_]\w*(?=\s*\()", question))
            if any(name.casefold() not in concept_words for name in identifiers):
                return None
        if intents <= set(entry.get("supported_intents", ())):
            return entry
    candidates = []
    entry_terms = []
    for entry in entries:
        terms = (_tokens(entry.get("title", "")) | _tokens(entry.get("topic", ""))
                 | {token for value in entry.get("keywords_vi", []) if isinstance(value, str)
                    for token in _tokens(value)})
        entry_terms.append(terms)
    term_frequency = {}
    for terms in entry_terms:
        for term in terms:
            term_frequency[term] = term_frequency.get(term, 0) + 1
    query_terms = _tokens(question)
    concept_anchors = ({term for term in query_terms if term_frequency.get(term, 0) <= 2}
                       if "comparison" in intents else set())
    for entry, core_terms in zip(entries, entry_terms):
        supported = set(entry.get("supported_intents", ["explanation", "example"] if entry.get("example") else ["explanation"]))
        if not intents <= supported:
            continue
        # Named, distinctive concepts in a multi-topic question must all be
        # represented by the candidate; a strong partial keyword match is not enough.
        if not concept_anchors <= core_terms:
            continue
        if "example" in intents and not isinstance(entry.get("example"), dict):
            continue
        score = _entry_score(question, entry)
        if score is not None:
            candidates.append((score, entry))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: (-pair[0], pair[1].get("id", "")))
    if len(candidates) > 1 and candidates[0][0] - candidates[1][0] < 0.14:
        return None
    return candidates[0][1]


def readable_evidence(text: str) -> bool:
    """Reject the known erratum, interleaved columns and flattened source code."""
    compact = re.sub(r"\s+", "", text.casefold())
    if "1<=nandn>=100" in compact or "100<=n<=1" in compact:
        return False
    if re.search(r"\bdef\s+\w+\s*\(|\bapp\s*\.\s*Map\w+\s*\(|=>|^\s*(?:if|while|for)\s+.*:", text, re.M):
        return False
    return not any(line.count("|") >= 3 for line in text.splitlines())


def select_direct_excerpts(question: str, chunks: tuple[Any, ...] | list[Any]) -> list[Any]:
    """Choose only excerpts with strong lexical support; do not synthesize their content."""
    normalized = normalize_vietnamese(question)
    if is_assessment_answer_request(question):
        return []
    terms = _tokens(question)
    if len(terms) < 2:
        return []
    intent = requested_intents(question)
    ranked = []
    for chunk in chunks:
        if not readable_evidence(chunk.content):
            continue
        source_terms = _tokens(getattr(chunk, "content", ""))
        overlap = terms & source_terms
        required = min(2, len(terms))
        if len(overlap) < required or len(overlap) / len(terms) < 0.42:
            continue
        text = normalize_vietnamese(getattr(chunk, "content", ""))
        if "example" in intent and not any(word in text for word in ("vi du", "example", "for instance", "chẳng hạn")):
            continue
        if "comparison" in intent and not any(word in text for word in ("khac nhau", "trong khi", "whereas", "unlike", "compare", "vs")):
            continue
        rank = len(overlap) / len(terms)
        ranked.append((rank, chunk))
    ranked.sort(key=lambda pair: (-pair[0], -(pair[1].score if isinstance(pair[1].score, (int, float)) else 0)))
    if not ranked:
        return []
    # One or two excerpts can answer a direct question without turning into a dump.
    return [chunk for score, chunk in ranked[:2] if score >= ranked[0][0] - 0.20]
