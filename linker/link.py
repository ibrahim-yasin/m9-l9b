from linker.candidates import candidates
from linker.disambiguate import disambiguate
from linker.types import LinkResult

"""linker/link.py"""
def link(
    driver,
    doc_id: str,
    text: str,
    ner_spans: list[tuple[int, int, str, str]],
) -> list[LinkResult]:
    results = []
    doc_resolved = []

    for start, end, surface, ner_label in ner_spans:
        cands = candidates(driver, surface)

        if len(cands) == 0:
            predicted_node_id = None
            predicted_type_label = None
            reason = "nil-no-candidates"
        elif len(cands) == 1:
            predicted_node_id = cands[0]["id"]
            predicted_type_label = cands[0]["labels"][0]
            reason = "resolved-unique"
        else:
            chosen, reason = disambiguate(driver, cands, ner_label, doc_resolved)
            if chosen is not None:
                predicted_node_id = chosen["id"]
                predicted_type_label = chosen["labels"][0] if chosen["labels"] else None
            else:
                predicted_node_id = None
                predicted_type_label = None

        result = LinkResult(
            doc_id=doc_id,
            start=start,
            end=end,
            surface=surface,
            predicted_node_id=predicted_node_id,
            predicted_type_label=predicted_type_label,
            reason=reason,
        )

        results.append(result)
        doc_resolved.append(result)

    return results