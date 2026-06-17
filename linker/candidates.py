"""Candidate generation against the recipe KG.

Given a surface form (the literal text of an NER span), return all
:Entity nodes whose `name` matches case-insensitively. Candidates may
span multiple domain labels — the disambiguator resolves which one is
correct.
"""

from linker.disambiguate import NER_LABEL_TO_KG_TYPE

"""Dev evaluation harness for the linker."""
def candidates(driver, surface: str) -> list[dict]:
    with driver.session() as session:
        result = session.run(
            """
            MATCH (n:Entity)
            WHERE toLower(n.name) = toLower($surface)
            RETURN n.id AS id, n.name AS name, labels(n) AS labels
            """,
            surface=surface,
        )
        return [
            {
                "id": record["id"],
                "name": record["name"],
                "labels": [l for l in record["labels"] if l != "Entity"],
            }
            for record in result
        ]