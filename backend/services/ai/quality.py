import ast
import re
from fractions import Fraction
from typing import Any


_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_HAN_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
_SOURCE = re.compile(r"\[\s*Nguồn\s*:?\s*#?\s*(\d+(?:\s*[,;]\s*\d+)*)\s*\]", re.IGNORECASE)
_INTERNAL_MARKER = re.compile(r"\b(?:reference_data|system_prompt|prompt_version)\b", re.IGNORECASE)
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_ARITHMETIC = re.compile(r"(?<![\w.])\d+(?:\s*[+\-*/×÷]\s*\d+)+(?:\s*=\s*\d+)?")
_STOP_WORDS = {
    "the", "and", "for", "that", "this", "with", "from", "what", "when", "where", "which", "who",
    "how", "why", "does", "did", "are", "was", "were", "has", "have", "had", "can", "could",
    "is", "in", "on", "as", "by", "be", "been", "will", "it", "its", "then", "than",
    "của", "là", "và", "các", "những", "một", "cho", "trong", "trên", "dưới", "nào", "gì",
    "được", "dùng", "như", "thế", "nào", "hãy", "giải", "thích", "về", "có", "không", "tại", "sao",
}


def _terms(value: str) -> set[str]:
    return {token.casefold() for token in _TOKEN.findall(value)
            if len(token) > 1 and token.casefold() not in _STOP_WORDS}


def _formulae(value: str) -> list[str]:
    requirements = []
    for match in _ARITHMETIC.finditer(value):
        expression = re.match(r"\d+(?:\.\d+)?(?:\s*[+\-*/×÷]\s*\d+(?:\.\d+)?)+", match.group(0))
        if expression is None:
            return ["__unverified_arithmetic__"]
        normalized = re.sub(r"\s+", "", expression.group(0)).replace("×", "*").replace("÷", "/")
        try:
            tree = ast.parse(normalized, mode="eval")
            result = _evaluate_arithmetic(tree.body)
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
            return ["__unverified_arithmetic__"]
        requirements.append(normalized + "=" + _format_arithmetic_result(result))
    return requirements


def _evaluate_arithmetic(node: ast.AST) -> Fraction:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return Fraction(str(node.value))
    if not isinstance(node, ast.BinOp):
        raise ValueError("unsupported arithmetic expression")
    left, right = _evaluate_arithmetic(node.left), _evaluate_arithmetic(node.right)
    if isinstance(node.op, ast.Add): return left + right
    if isinstance(node.op, ast.Sub): return left - right
    if isinstance(node.op, ast.Mult): return left * right
    if isinstance(node.op, ast.Div): return left / right
    raise ValueError("unsupported arithmetic operator")


def _format_arithmetic_result(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return format(value.numerator / value.denominator, ".12g")


def _citation_claims(value: str) -> list[tuple[list[int], str]]:
    claims = []
    previous_end = 0
    for match in _SOURCE.finditer(value):
        prefix = value[previous_end:match.start()].rstrip()
        if prefix.endswith((".", "!", "?")):
            prefix = prefix[:-1].rstrip()
        # After an earlier citation, bind to the sentence after it; otherwise
        # retain the full first claim, including its final punctuation-stripped text.
        start = previous_end
        if previous_end:
            boundary = max(prefix.rfind(mark) for mark in (".", "!", "?", "\n"))
            if boundary >= 0:
                start = previous_end + boundary + 1
        numbers = [int(number) for number in re.split(r"\s*[,;]\s*", match.group(1))]
        cited_text = prefix[max(0, start - previous_end):].strip()
        # A citation at paragraph end must not let a supported opening sentence
        # mask an unsupported later sentence. Check each sentence against the
        # cited source independently. Keep punctuation inside code expressions
        # unless followed by whitespace, which is the usual prose boundary.
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+(?!=)|\n+", cited_text) if part.strip()]
        claims.extend((numbers, sentence) for sentence in (sentences or [cited_text]))
        previous_end = match.end()
    return claims


def _citation_supports(question: str, claim: str, source: str) -> bool:
    question_formulae = _formulae(question)
    normalized_source = re.sub(r"\s+", "", source).replace("×", "*").replace("÷", "/")
    if any(formula not in normalized_source for formula in question_formulae):
        return False
    question_terms = _terms(question)
    source_terms = _terms(source)
    claim_terms = _terms(claim)
    query_supported = bool(question_terms & source_terms) if question_terms else bool(question_formulae)
    if claim_terms:
        claim_supported = len(claim_terms & source_terms) >= min(2, len(claim_terms))
    elif question_formulae:
        claim_numbers = set(re.findall(r"\d+", claim))
        source_numbers = set(re.findall(r"\d+", source))
        claim_supported = bool(claim_numbers and claim_numbers <= source_numbers)
    else:
        claim_supported = False
    # Fail closed when the question has no textual or exact-formula evidence anchor.
    return query_supported and claim_supported


def query_has_evidence_anchor(question: str, source: str) -> bool:
    """Conservative lexical/formula pre-filter; it is not an entailment model."""
    terms = _terms(question)
    formulae = _formulae(question)
    normalized_source = re.sub(r"\s+", "", source).replace("×", "*").replace("÷", "/")
    if _ARITHMETIC.search(question):
        return bool(formulae and all(formula in normalized_source for formula in formulae))
    return bool((terms and terms & _terms(source))
                or (formulae and all(formula in normalized_source for formula in formulae)))


def evaluate_answer(status: str, raw_response: str, source_count: int, *,
                    question: str | None = None, source_texts: list[str] | None = None) -> dict[str, Any]:
    citation_claims = _citation_claims(raw_response)
    citations = [value for numbers, _ in citation_claims for value in numbers]
    if source_count == 0:
        citation_status = "not_required" if not citations else "invalid"
    elif not citations:
        citation_status = "missing"
    else:
        citation_status = "valid" if all(1 <= value <= source_count for value in citations) else "invalid"
    han_count = len(_HAN.findall(raw_response))
    letter_count = sum(character.isalpha() for character in raw_response)
    han_ratio = han_count / letter_count if letter_count else 0.0
    longest_han_run = max((len(value) for value in _HAN_RUN.findall(raw_response)), default=0)
    substantial_han = han_count >= 2 and (han_ratio >= 0.5 or longest_han_run >= 8)
    internal_marker_leak = bool(_INTERNAL_MARKER.search(raw_response))
    valid_citations = citation_status in {"valid", "not_required"}
    support_status = "not_evaluated"
    supported_citations = []
    if source_count and source_texts is not None and question is not None:
        support_status = "unsupported"
        if citation_status == "valid" and citation_claims:
            support_status = "supported"
            for numbers, claim in citation_claims:
                for number in numbers:
                    if not _citation_supports(question, claim, source_texts[number - 1]):
                        support_status = "unsupported"
                        break
                    supported_citations.append(number)
                if support_status == "unsupported":
                    break
    checks = {
        "provider_success": status == "success",
        "nonempty": bool(raw_response.strip()),
        "contains_han": han_count > 0,
        "han_character_count": han_count,
        "han_ratio": round(han_ratio, 4),
        "han_is_substantial": substantial_han,
        "citation_numbers": citations,
        "citation_status": citation_status,
        "citation_support_status": support_status,
        "cited_source_indices": list(dict.fromkeys(supported_citations)),
        "citations_valid": valid_citations,
        "internal_marker_leak": internal_marker_leak,
    }
    checks["passed"] = (checks["provider_success"] and checks["nonempty"]
                        and not substantial_han and not internal_marker_leak and valid_citations
                        and support_status != "unsupported")
    checks["quality_status"] = "passed" if checks["passed"] else "failed"
    if checks["passed"] and checks["contains_han"]:
        checks["quality_status"] = "warning"
    if not checks["provider_success"]:
        checks["display_action"] = "empty"
    elif not checks["nonempty"] or substantial_han or internal_marker_leak or support_status == "unsupported":
        checks["display_action"] = "fallback"
    else:
        checks["display_action"] = "raw"
    return checks


def displayed_answer(status: str, raw_response: str, evaluation: dict[str, Any]) -> str:
    if status != "success":
        return ""
    if evaluation["display_action"] == "fallback":
        return ("Tôi chưa thể tạo câu trả lời tiếng Việt đáng tin cậy từ các đoạn trích này. "
                "Vui lòng hỏi lại về một ý cụ thể trong tài liệu.")
    return raw_response
