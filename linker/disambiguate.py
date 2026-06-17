

NER_LABEL_TO_KG_TYPE: dict[str, set[str]] = {
    "PERSON": {"Author"},
    "ORG": {"Author"},
    "GPE": {"Cuisine"},
    "FOOD": {"Recipe", "Cuisine", "Ingredient"},
    "INGREDIENT": {"Ingredient"},
    "TECHNIQUE": {"Technique"},
}


def disambiguate(
    driver,
    candidates_: list[dict],
    ner_label: str,
    doc_resolved: list,
) -> tuple[dict | None, str]:
    # 1. Empty candidate list
    if not candidates_:
        return (None, "nil-no-candidates")

    # 2. Length-1 candidate list
    if len(candidates_) == 1:
        return (candidates_[0], "resolved-unique")

    allowed_types = NER_LABEL_TO_KG_TYPE.get(ner_label, set())

    # 3. Type compatibility filter
    type_matches = [
        c for c in candidates_ if allowed_types & set(c["labels"])
    ]
    if len(type_matches) == 1:
        return (type_matches[0], "resolved-by-type")

    # Candidates to consider going forward: narrow if type filter helped
    # narrow the field (even if not to exactly one), otherwise keep all.
    pool = type_matches if type_matches else candidates_

    # 4. Hierarchical type compatibility via SUBCLASS_OF
    if allowed_types:
        hierarchy_matches = []
        with driver.session() as session:
            for c in pool:
                result = session.run(
                    """
                    MATCH (c:Entity {id: $cand_id})
                    MATCH (c)-[:SUBCLASS_OF*0..]->(ancestor:Entity)
                    RETURN collect(labels(ancestor)) AS ancestor_labels
                    """,
                    cand_id=c["id"],
                )
                record = result.single()
                ancestor_label_lists = record["ancestor_labels"] if record else []
                ancestor_labels = set()
                for labels_list in ancestor_label_lists:
                    ancestor_labels.update(labels_list)
                ancestor_labels.discard("Entity")

                if allowed_types & ancestor_labels:
                    hierarchy_matches.append(c)

        if len(hierarchy_matches) == 1:
            return (hierarchy_matches[0], "resolved-by-hierarchy")

        if hierarchy_matches:
            pool = hierarchy_matches

    # 5. Co-occurrence ranking against doc_resolved
    if doc_resolved:
        resolved_ids = {
            r.candidate["id"]
            for r in doc_resolved
            if getattr(r, "candidate", None) is not None
        }

        if resolved_ids:
            scores = {}
            with driver.session() as session:
                for c in pool:
                    result = session.run(
                        """
                        MATCH (c:Entity {id: $cand_id})-[]-(neighbour:Entity)
                        RETURN collect(neighbour.id) AS neighbour_ids
                        """,
                        cand_id=c["id"],
                    )
                    record = result.single()
                    neighbour_ids = set(record["neighbour_ids"]) if record else set()
                    scores[c["id"]] = len(neighbour_ids & resolved_ids)

            max_score = max(scores.values()) if scores else 0
            if max_score > 0:
                top = [c for c in pool if scores[c["id"]] == max_score]
                if len(top) == 1:
                    return (top[0], "resolved-by-context")

    # 6. Otherwise, abstain
    return (None, "nil-ambiguous")