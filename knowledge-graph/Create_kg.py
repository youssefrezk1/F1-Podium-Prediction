import csv
from datetime import date
from itertools import batched
from pathlib import Path

from neo4j import GraphDatabase, RoutingControl


ROOT = Path(__file__).resolve().parent
BATCH_SIZE = 1000

# Each property specification uses source:target when the CSV header differs.
TABLES = (
    ("drivers", "Driver", "driverId", 861,
     "driverId driverRef number code forename surname dob nationality", ()),
    ("constructors", "Constructor", "constructorId", 212,
     "constructorId constructorRef name:constructor_name nationality:constructor_nationality", ()),
    ("circuits", "Circuit", "circuitId", 77,
     "circuitId circuitRef name:circuit_name location:circuit_loc country:circuit_country lat lng alt", ()),
    ("seasons", "Season", "year", 75, "year", ()),
    ("status", "Status", "statusId", 139, "statusId status", ()),
    ("races", "Race", "raceId", 1125, "raceId year round name date time",
     (("AT_CIRCUIT", "Circuit", "circuitId"), ("IN_SEASON", "Season", "year"))),
    ("results", "Result", "resultId", 26759,
     "resultId number grid position positionText positionOrder points laps time milliseconds "
     "fastestLap rank fastestLapTime fastestLapSpeed",
     (("FOR_RACE", "Race", "raceId"), ("BY_DRIVER", "Driver", "driverId"),
      ("FOR_CONSTRUCTOR", "Constructor", "constructorId"), ("HAS_STATUS", "Status", "statusId"))),
    ("qualifying", "Qualifying", "qualifyId", 10494, "qualifyId number position q1 q2 q3",
     (("FOR_RACE", "Race", "raceId"), ("BY_DRIVER", "Driver", "driverId"),
      ("FOR_CONSTRUCTOR", "Constructor", "constructorId"))),
    ("pit_stops", "PitStop", "eventId", 11371, "stop lap time duration milliseconds",
     (("FOR_RACE", "Race", "raceId"), ("BY_DRIVER", "Driver", "driverId"))),
)
INTEGERS = set(
    "driverId constructorId circuitId year statusId raceId resultId qualifyId number round "
    "grid position positionOrder laps milliseconds fastestLap rank stop lap alt".split()
)
FLOATS = {"points", "lat", "lng", "fastestLapSpeed"}
DATES = {"dob", "date"}


def read_connection(directory):
    path = directory / "config.txt"
    prefix = ""
    if not path.is_file():
        path = directory / ".env"
        prefix = "NEO4J_"

    keys = {"URI", "USERNAME", "PASSWORD", "DATABASE"}
    config = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip().removeprefix(prefix)
        if sep and key in keys:
            if prefix and len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            config[key] = value

    required = ("URI", "USERNAME", "PASSWORD")
    missing = [key for key in required if not config.get(key)]
    if missing:
        raise ValueError(f"{path.name} is missing {', '.join(missing)}")
    return config["URI"], (config["USERNAME"], config["PASSWORD"]), config.get("DATABASE") or None


def convert(field, value):
    if value in ("", r"\N"):
        return None
    if field in INTEGERS:
        return int(value)
    if field in FLOATS:
        return float(value)
    if field in DATES:
        return date.fromisoformat(value)
    return value


def load_rows(directory, table, key, fields, links):
    columns = [tuple(spec.split(":", 1)) if ":" in spec else (spec, spec)
               for spec in fields.split()]
    with (directory / f"{table}.csv").open(encoding="utf-8-sig", newline="") as source:
        for raw in csv.DictReader(source):
            properties = {target: convert(target, raw[field]) for field, target in columns}
            if key == "eventId":
                properties[key] = f"{int(raw['raceId'])}:{int(raw['driverId'])}:{int(raw['stop'])}"
            parents = {parent_key: int(raw[parent_key]) for _, _, parent_key in links}
            yield {"key": properties[key], "properties": properties, "parents": parents}


def import_query(label, key, links):
    matches = []
    relationships = []
    for index, (kind, parent, parent_key) in enumerate(links):
        matches.append(f"MATCH (p{index}:{parent} {{{parent_key}: row.parents.{parent_key}}})")
        relationships.append(f"MERGE (n)-[:{kind}]->(p{index})")
    return "\n".join([
        "UNWIND $rows AS row", *matches,
        f"MERGE (n:{label} {{{key}: row.key}})",
        "SET n += row.properties", *relationships, "RETURN count(*) AS loaded",
    ])


def verify_graph(driver, database):
    expected_nodes = {label: count for _, label, _, count, _, _ in TABLES}
    expected_links = {
        (label, kind, parent): count
        for _, label, _, count, _, links in TABLES
        for kind, parent, _ in links
    }
    records, _, _ = driver.execute_query(
        "MATCH (n) RETURN labels(n) AS labels, count(*) AS total",
        database_=database, routing_=RoutingControl.READ,
    )
    nodes = {tuple(row["labels"]): row["total"] for row in records}
    records, _, _ = driver.execute_query(
        "MATCH (a)-[r]->(b) RETURN labels(a) AS source, type(r) AS kind, "
        "labels(b) AS target, count(*) AS total",
        database_=database, routing_=RoutingControl.READ,
    )
    links = {(tuple(row["source"]), row["kind"], tuple(row["target"])): row["total"]
             for row in records}
    if nodes != {(label,): count for label, count in expected_nodes.items()} or links != {
        ((label,), kind, (parent,)): count
        for (label, kind, parent), count in expected_links.items()
    }:
        raise RuntimeError(f"Graph counts differ from the milestone schema. Nodes: {nodes}. Relationships: {links}.")
    print(f"Verified {sum(nodes.values()):,} nodes and {sum(links.values()):,} relationships.")


def main():
    uri, auth, database = read_connection(ROOT)
    data_dir = ROOT / "data"
    if not data_dir.is_dir():
        data_dir = ROOT
    tables = [
        list(load_rows(data_dir, table, key, fields, links))
        for table, _, key, _, fields, links in TABLES
    ]
    for (_, label, _, expected, _, _), rows in zip(TABLES, tables, strict=True):
        keys = {row["key"] for row in rows}
        if None in keys or len(keys) != len(rows) or len(rows) != expected:
            raise ValueError(f"{label}: expected {expected:,} rows with unique, nonblank IDs.")

    nodes_created = relationships_created = 0
    with GraphDatabase.driver(uri, auth=auth) as driver:
        for (_, label, key, _, _, links), rows in zip(TABLES, tables, strict=True):
            driver.execute_query(
                f"CREATE CONSTRAINT ms2_{label.lower()}_id IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.{key} IS UNIQUE",
                database_=database,
            )
            query = import_query(label, key, links)
            for batch in batched(rows, BATCH_SIZE):
                records, summary, _ = driver.execute_query(query, rows=list(batch), database_=database)
                if records[0]["loaded"] != len(batch):
                    raise RuntimeError(f"{label}: a referenced node is missing.")
                nodes_created += summary.counters.nodes_created
                relationships_created += summary.counters.relationships_created
            print(f"Processed {len(rows):,} {label} rows.", flush=True)
        verify_graph(driver, database)
    print(f"Created {nodes_created:,} nodes and {relationships_created:,} relationships this run.")


if __name__ == "__main__":
    main()
