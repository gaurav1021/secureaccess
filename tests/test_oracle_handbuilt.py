"""Phase 2 gate: the oracle passes every hand-built case (pure Python, no database)."""

from __future__ import annotations

import pytest

from fixtures.handbuilt import SCENARIOS, SPEC_NAMESPACE, CheckCase, ExpandCase, LookupCase, Scenario
from secureaccess.oracle import Oracle

CHECKS = [(s, c) for s in SCENARIOS for c in s.checks]
EXPANDS = [(s, e) for s in SCENARIOS for e in s.expands]
LOOKUPS = [(s, l) for s in SCENARIOS for l in s.lookups]


def _id(case: object) -> str:
    return repr(case)


def oracle_for(scenario: Scenario) -> Oracle:
    return Oracle(SPEC_NAMESPACE, scenario.tuples)


@pytest.mark.parametrize(("scenario", "case"), CHECKS, ids=[f"{s.name}-{i}" for i, (s, _) in enumerate(CHECKS)])
def test_check(scenario: Scenario, case: CheckCase) -> None:
    oracle = oracle_for(scenario)
    got = oracle.check(case.user, case.relation, case.object_type, case.object_id, case.at)
    assert got is case.expected, case
    if case.at is not None:
        assert oracle.check_at(case.user, case.relation, case.object_type, case.object_id, case.at) is case.expected
    if case.depth is not None:
        assert oracle.min_depth(case.user, case.relation, case.object_type, case.object_id, case.at) == case.depth


@pytest.mark.parametrize(("scenario", "case"), EXPANDS, ids=[f"{s.name}-{i}" for i, (s, _) in enumerate(EXPANDS)])
def test_expand(scenario: Scenario, case: ExpandCase) -> None:
    got = oracle_for(scenario).expand(case.relation, case.object_type, case.object_id, case.at)
    assert got == case.expected, case


@pytest.mark.parametrize(("scenario", "case"), LOOKUPS, ids=[f"{s.name}-{i}" for i, (s, _) in enumerate(LOOKUPS)])
def test_lookup(scenario: Scenario, case: LookupCase) -> None:
    got = oracle_for(scenario).lookup(case.user, case.relation, case.object_type, case.at)
    assert got == case.expected, case


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.name for s in SCENARIOS])
def test_check_expand_lookup_are_consistent(scenario: Scenario) -> None:
    """expand(rel, obj) contains u  <=>  check(u, rel, obj)  <=>  obj in lookup(u, rel, type)."""
    oracle = oracle_for(scenario)
    users = {t.subject_id for t in scenario.tuples if t.subject_type == "user"} | {99}
    objects = {(t.object_type, t.object_id) for t in scenario.tuples}
    for at in (None, *sorted({t.valid_from for t in scenario.tuples})):
        for object_type, object_id in objects:
            for (rt, rel) in SPEC_NAMESPACE.relations:
                if rt != object_type:
                    continue
                expanded = oracle.expand(rel, object_type, object_id, at)
                for u in users:
                    allowed = oracle.check(u, rel, object_type, object_id, at)
                    assert allowed == (u in expanded)
                    assert allowed == (object_id in oracle.lookup(u, rel, object_type, at))


def test_every_required_case_category_is_present() -> None:
    names = {s.name for s in SCENARIOS}
    assert {"seed", "nested_groups", "nested_folders", "group_cycle", "folder_cycle", "diamond",
            "direct_grants", "editor_implies_viewer", "revoke_one_of_two_paths", "revoke_last_path",
            "historical_and_boundaries"} <= names


def test_undefined_relation_rejected() -> None:
    oracle = Oracle(SPEC_NAMESPACE, ())
    with pytest.raises(ValueError):
        oracle.check(1, "member", "document", 40)
    with pytest.raises(ValueError):
        oracle.expand("admin", "folder", 30)
