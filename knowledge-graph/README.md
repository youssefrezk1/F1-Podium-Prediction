# Milestone 2: F1 Knowledge Graph (Neo4j)

This folder builds the Neo4j knowledge graph that the Milestone 3 Graph-RAG assistant queries.
`Create_kg.py` loads nine Formula 1 tables from `data/` into Neo4j as nodes and relationships.

| Node | Source table | Relationships |
|---|---|---|
| `Driver`, `Constructor`, `Circuit`, `Season`, `Status` | drivers, constructors, circuits, seasons, status | — |
| `Race` | races | `AT_CIRCUIT` → Circuit, `IN_SEASON` → Season |
| `Result` | results | `FOR_RACE`, `BY_DRIVER`, `FOR_CONSTRUCTOR`, `HAS_STATUS` |
| `Qualifying` | qualifying | `FOR_RACE`, `BY_DRIVER`, `FOR_CONSTRUCTOR` |
| `PitStop` | pit_stops | `FOR_RACE`, `BY_DRIVER` |

The script checks the expected row count and unique IDs for every table, creates a uniqueness
constraint per node label, and imports rows in batches of 1,000.

## Run

1. Copy `config.example.txt` to `config.txt` and fill in your own Neo4j connection details.
   `config.txt` and `.env` are git-ignored; never commit real credentials.
2. Build the graph:

   ```bash
   uv run python Create_kg.py
   ```

`queries.txt` holds five example Cypher queries over the graph, such as season standings and
constructor reliability.
