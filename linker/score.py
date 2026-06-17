from linker.types import GoldSpan
from linker.link import LinkResult


def score(predictions: list[LinkResult], gold: list[GoldSpan]) -> dict:
    # Index gold spans by (doc_id, start, end)
    gold_by_doc: dict[str, dict[tuple[int, int], GoldSpan]] = {}

    for g in gold:
        gold_by_doc.setdefault(g.doc_id, {})[(g.start, g.end)] = g

    # Index predictions by (doc_id, start, end)
    pred_index: dict[tuple[str, int, int], LinkResult] = {}

    for p in predictions:
        pred_index[(p.doc_id, p.start, p.end)] = p

    doc_precisions = []
    doc_recalls = []
    doc_f1s = []

    for doc_id, spans in gold_by_doc.items():

        tp = 0
        fp = 0
        fn = 0

        for (start, end), gold_span in spans.items():

            pred = pred_index.get((doc_id, start, end))

            gold_is_nil = gold_span.gold_node_id is None
            pred_is_nil = (pred is None) or (pred.predicted_node_id is None)

            if gold_is_nil and pred_is_nil:
                continue

            if gold_is_nil and not pred_is_nil:
                fp += 1
                continue

            if not gold_is_nil and pred_is_nil:
                fn += 1
                continue

            # both non-NIL
            if pred.predicted_node_id == gold_span.gold_node_id:
                tp += 1
            else:
                fp += 1
                fn += 1

        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

        doc_precisions.append(precision)
        doc_recalls.append(recall)
        doc_f1s.append(f1)

    if not doc_precisions:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    return {
        "precision": sum(doc_precisions) / len(doc_precisions),
        "recall": sum(doc_recalls) / len(doc_recalls),
        "f1": sum(doc_f1s) / len(doc_f1s),
    }