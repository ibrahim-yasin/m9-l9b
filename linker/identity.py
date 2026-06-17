"""Identity Discipline helpers.

In a property graph, identity is not free the way it is for RDF URIs.
Every KG node must carry a canonical id derived from (label, name) so that
two surface mentions of "orange" resolve to the same node iff they refer
to the same entity. The :Entity uniqueness constraint declared in
data/recipes_kg.cypher enforces this.

`canonical_id` is fully implemented — do not modify. `merge_entity` has
one TODO: produce the parameterized Cypher MERGE statement and bound
parameter dict for the (label, name) pair (gated by the Lab 9B
autograder under Gate 1b).
"""
import re


_SLUG_RE = re.compile(r"[^a-z0-9]+")


def canonical_id(label: str, name: str) -> str:
    """Return the canonical KG id for a (label, name) pair.

    Convention: '<label-lower>:<name-slug>'. Examples:
      canonical_id("Ingredient", "Orange")  -> "ingredient:orange"
      canonical_id("Cuisine", "Sichuan")    -> "cuisine:sichuan"
      canonical_id("Author", "Maria Rossi") -> "author:maria-rossi"

    Ambiguous surface forms get DIFFERENT ids because the label differs:
      canonical_id("Ingredient", "orange") -> "ingredient:orange"
      canonical_id("Cuisine",    "Orange") -> "cuisine:orange"
    """
    slug = _SLUG_RE.sub("-", name.strip().lower()).strip("-")
    return f"{label.strip().lower()}:{slug}"


def merge_entity(label: str, name: str, extra_props: dict | None = None) -> tuple[str, dict]:
    extra_props = extra_props or {}

    node_id = canonical_id(label, name)

    set_clauses = ["n.name = $name"] + [f"n.{key} = ${key}" for key in extra_props]
    set_clause = ", ".join(set_clauses)

    cypher = f"MERGE (n:{label}:Entity {{id: $id}}) SET {set_clause}"

    params = {"id": node_id, "name": name, **extra_props}

    return (cypher, params)