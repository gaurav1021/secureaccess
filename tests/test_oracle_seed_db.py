"""Oracle against the real dev database: the loader reproduces the spec namespace,
and the seeded graph yields the expected verdicts (Gaurav ALLOW, Rahul ALLOW,
Priya DENY on Document 101) plus every current-state case of the seed scenario.
"""

from __future__ import annotations

import psycopg
import pytest

from fixtures.handbuilt import SEED, SEED_IDS, SPEC_NAMESPACE
from secureaccess.oracle_loader import load_namespace, load_oracle

pytestmark = pytest.mark.db


def test_loaded_namespace_equals_spec(dev_conn: psycopg.Connection) -> None:
    ns = load_namespace(dev_conn)
    assert ns.relations == SPEC_NAMESPACE.relations
    assert ns.rewrites == SPEC_NAMESPACE.rewrites


def test_seed_verdicts_on_document_101(dev_conn: psycopg.Connection,
                                       seed_ids: dict[tuple[str, str], int]) -> None:
    oracle = load_oracle(dev_conn)
    doc = seed_ids[("document", "Document 101")]
    assert oracle.check(seed_ids[("user", "Gaurav")], "viewer", "document", doc) is True
    assert oracle.check(seed_ids[("user", "Rahul")], "viewer", "document", doc) is True
    assert oracle.check(seed_ids[("user", "Priya")], "viewer", "document", doc) is False


def test_seed_scenario_current_state_on_db(dev_conn: psycopg.Connection,
                                           seed_ids: dict[tuple[str, str], int]) -> None:
    """Remap fixture IDs to real DB IDs and replay every current-state case."""
    to_db = {SEED_IDS[key]: seed_ids[key] for key in SEED_IDS}
    oracle = load_oracle(dev_conn)
    for case in SEED.checks:
        if case.at is None:
            got = oracle.check(to_db[case.user], case.relation, case.object_type, to_db[case.object_id])
            assert got is case.expected, case
    for e in SEED.expands:
        if e.at is None:
            assert oracle.expand(e.relation, e.object_type, to_db[e.object_id]) == {to_db[u] for u in e.expected}
    for l in SEED.lookups:
        if l.at is None:
            assert oracle.lookup(to_db[l.user], l.relation, l.object_type) == {to_db[o] for o in l.expected}
