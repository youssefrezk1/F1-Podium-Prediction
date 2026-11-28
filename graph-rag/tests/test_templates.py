"""Every template: static safety rules, a real run against Aura, and an empty-result case."""
import os
import re

import pytest

from acl_ms3 import config  # noqa: F401
from acl_ms3.retrieval import subgraph
from acl_ms3.retrieval.templates import TEMPLATES

# Real graph IDs (same as the CSV ids). Races are looked up by name and year.
HAMILTON, BOTTAS, NOBODY = 1, 822, -1
MERCEDES, MONACO = 131, 6
RACE = "race:"
REAL = {
    "T_driver_stats": {"driver_id": HAMILTON, "year_from": 2019, "year_to": 2019},
    "T_constructor_stats": {"constructor_id": MERCEDES, "year_from": 2014, "year_to": 2021},
    "T_h2h_teammates": {"driver_id": HAMILTON, "driver2_id": BOTTAS, "constructor_id": MERCEDES},
    "T_race_classification": {"race_id": RACE + "2019 German Grand Prix", "limit": 3},
    "T_circuit_profile": {"circuit_id": MONACO},
    "T_race_grid_gains": {"race_id": RACE + "2021 Italian Grand Prix"},
    "T_race_pitstop_extremes": {"race_id": RACE + "2023 Qatar Grand Prix"},
    "T_season_driver_points": {"year": 2016},
    "T_driver_profile": {"driver_id": HAMILTON},
    "T_constructor_profile": {"constructor_id": MERCEDES},
    "T_rank_drivers": {"metric": "wins", "circuit_id": MONACO},
    "T_seasons_covered": {},
}
EMPTY = {
    "T_driver_stats": {"driver_id": HAMILTON, "year_from": 1960, "year_to": 1960},
    "T_constructor_stats": {"constructor_id": MERCEDES, "year_from": 1980, "year_to": 1981},
    "T_h2h_teammates": {"driver_id": HAMILTON, "driver2_id": NOBODY},
    "T_race_classification": {"race_id": -1},
    "T_circuit_profile": {"circuit_id": -1},
    "T_race_grid_gains": {"race_id": -1},
    "T_race_pitstop_extremes": {"race_id": RACE + "1990 British Grand Prix"},  # before pit data
    "T_season_driver_points": {"year": 2031},
    "T_driver_profile": {"driver_id": NOBODY},
    "T_constructor_profile": {"constructor_id": -1},
    "T_rank_drivers": {"metric": "wins", "nationality": "Egyptian"},
    "T_seasons_covered": {"year_from": 2025, "year_to": 2030},
}


def test_every_template_has_both_cases():
    assert set(REAL) == set(EMPTY) == set(TEMPLATES)


@pytest.mark.parametrize("template", TEMPLATES.values(), ids=lambda t: t.id)
def test_static_rules(template):
    declared = set(template.required) | set(template.optional) | set(template.defaults)
    for cypher in filter(None, (template.cypher, template.graph_cypher)):
        assert re.search(r"LIMIT\s+(\d+|\$limit)\s*$", cypher.strip()), "must end with LIMIT"
        assert set(re.findall(r"\$(\w+)", cypher)) <= declared
        assert not re.search(r"\b(CREATE|MERGE|DELETE|SET|REMOVE|DROP)\b", cypher), "read only"


needs_aura = pytest.mark.skipif(not os.getenv("NEO4J_URI"), reason="no Neo4j settings")


@pytest.fixture(scope="module")
def graph():
    from acl_ms3.retrieval.neo4j_client import GraphClient

    client = GraphClient()
    client.run("RETURN 1 AS ok LIMIT 1")
    yield client
    client.close()


def resolve(graph, slots):
    out = dict(slots)
    value = out.get("race_id")
    if isinstance(value, str):
        year, name = value.removeprefix(RACE).split(" ", 1)
        rows = graph.run("MATCH (r:Race {year: $year, name: $name}) RETURN r.raceId AS id LIMIT 2",
                         {"year": int(year), "name": name})
        assert len(rows) == 1
        out["race_id"] = rows[0]["id"]
    return out


@needs_aura
@pytest.mark.parametrize("template_id", TEMPLATES)
def test_real_parameters_return_rows(graph, template_id):
    template = TEMPLATES[template_id]
    params = template.params(resolve(graph, REAL[template_id]))
    rows = graph.run(template.cypher, params)
    assert rows, "expected data"
    if template.graph_cypher:
        drawn = subgraph.build(graph.run_records(template.graph_cypher, params))
        assert drawn["nodes"] and drawn["edges"] and drawn["statements"]


@needs_aura
@pytest.mark.parametrize("template_id", TEMPLATES)
def test_empty_result(graph, template_id):
    template = TEMPLATES[template_id]
    assert graph.run(template.cypher, template.params(resolve(graph, EMPTY[template_id]))) == []
