# Formula 1 Graph-RAG Assistant — Milestone 3

Answers F1 questions using the unchanged Milestone 2 Neo4j graph. The language
model words retrieved facts; it never writes Cypher. Prediction requests prefill the
dashboard's prediction view, which runs the saved Milestone 1 model.

The dashboard in [`../app.py`](../app.py) brings together chat, retrieval traces,
two-model comparison and podium prediction with SHAP explanations. From the
repository root, run `uv run streamlit run app.py`.

[Team handoff](docs/handoff.md) describes the backend, the integration API, file
purposes and preserved evidence. The final
[Section 6 report](../reports/Milestone_3_Section_6_Report_final.pdf) is in the `reports/` folder.

## Setup

1. Use Python 3.12+ and uv. The workspace root owns the single lockfile and shared `.venv`. Always sync all workspace packages so the notebook, dashboard, and Graph-RAG dependencies stay installed together:

   ```bash
   cd ..
   uv sync --locked --all-packages --python 3.12
   ```

2. On first setup only, copy .env.example to .env if .env does not already exist.
   Keep existing credentials; never overwrite or commit .env. Configure Neo4j and
   the selected model/provider keys. The example lists the three selected models.
3. Start your existing Neo4j database and leave it running. Reuse the populated
   graph; starting the server does not populate an empty database.

## Run and verify

```bash
uv run --all-packages --with pytest python -B -m pytest -q graph-rag/tests
```

Tests are grouped under tests/part1 to part4. Graph checks are read-only; model tests simulate HTTP and do not spend quota.
Run it from the repository root. To check just one part, end the command with graph-rag/tests/partN.

CLI demonstration (uses live providers if configured):

```bash
.venv/bin/python -B scripts/demo.py "How many podiums did Leclerc get in 2022?" "And in 2020?"
```

Messages in one command share a session. Repeat --model provider:model-id to select
models. INTENT_CLASSIFIER=embedding selects the local neural alternative; rules is
the default. First use of embeddings may download BAAI/bge-small-en-v1.5 into the
ignored local cache. [API and UI integration](docs/handoff.md#integration-api).

Without a configured/working model key, the app returns API connection error plus
a direct reading of graph facts. This assignment-required fallback does not call
another model. [Part 3 behavior](docs/handoff.md#part-3-grounded-answers).

## Human review sheets

The [zero-shot](docs/Milestone_3_Review_Sheet.html) and
[few-shot](docs/Milestone_3_Review_Sheet_Few_Shot.html) review sheets open in a
browser. The completed ratings and summary tables are in
[eval/results/human_ratings_2026_12_10](eval/results/human_ratings_2026_12_10).

## Local Neo4j setup

Use Neo4j Desktop's neo4j database, not system. Set these in ignored .env:

```dotenv
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_DATABASE=neo4j
NEO4J_PASSWORD=
```

For an empty local database only, reuse the original sibling MS2 importer:

```bash
.venv/bin/python -B scripts/import_local_graph.py
```

With a blank password, the helper prompts with hidden input and saves it to ignored
.env after connection. It refuses cloud destinations and system, and imports the
unchanged ../ACL-MS2/Create_kg.py with local credentials in memory. Use --ms2-dir
/path/to/ACL-MS2 if necessary; the nine original CSVs must be available. The recorded
local import verified 51,113 nodes and 163,510 relationships. Do not re-import merely
to run a review/test. MS1/MS2 are not copied into this project or edited.

## Project folders

| Folder | Purpose |
|---|---|
| src/acl_ms3/ | Understanding, retrieval, grounded answers, orchestration and logs |
| data/ | Six active lookup/configuration/development files |
| scripts/ | Setup, demo, export, evaluation and report-rendering tools |
| tests/part1 to part4 | Maintained regressions grouped by part |
| eval/ | Question and conversation sets, including the final test set, and saved results |
| docs/ | Team handoff, review sheets, filled-in reviews, report source |

No additional script/data merging was justified: these files have distinct consumers.
[File purposes and commands](docs/handoff.md#files-and-commands).
Older experiments/documents are in verified ZIPs, retaining paths and hashes.
[Evidence and recovery](docs/handoff.md#evidence-and-archives).

## Scope and submission

The MS2 graph schema is unchanged. Query values are parameterized and reads are
bounded. The graph ends in 2024; qualifying coverage is incomplete, pit data starts
in 2011 and fastest-lap rank in 2004. Grand Prix point sums are not official standings.
[Retrieval definitions and limits](docs/handoff.md#part-2-graph-retrieval).

Refused topics include sprints, official standings, lap-by-lap times, practice,
tyre strategy, weather, safety cars/red flags, penalty causes, engine suppliers,
salaries/contracts/news, team radio, circuit length, database metadata and unrelated
subjects. Recorded issue labels such as tyre/engine problems remain supported;
unusual wording may ask for rephrasing. Unsupported filters/operations are explained.

Pre-race feature computation is described in the
[root README](../README.md#milestone-3-part-4--podium-prediction-explainer). Submit on
branch Milestone3 and keep the repository private until the required
evaluation-time visibility change.

## Final Section 6 test sets

[Final questions](eval/qa_final_questions.json) contains 30 QA cases covering all eight graph question families, with ambiguous names, follow-ups, refusals and empty results, plus five named podium explanation cases. The QA evaluator uses live Neo4j reference rows and starts a fresh session for each case. The older 48-case regression set is available through `--questions graph-rag/eval/qa_questions.json`.

[Open the test-set PDF](../reports/Milestone_3_Test_Sets.pdf) or [inspect the saved results](eval/results/final_test_set_2026_12_10). To reproduce from the repository root in PowerShell, choose a new output directory:

```powershell
$runDir = "graph-rag/eval/results/final_test_set_rerun"
uv run python graph-rag/scripts/evaluate_qa.py --output $runDir
uv run python graph-rag/scripts/evaluate_final_podium.py $runDir
uv run python graph-rag/scripts/compare_final_qa.py $runDir groq:openai/gpt-oss-120b gemini:gemini-3.5-flash-lite openrouter:nvidia/nemotron-3.5-lightning:free
uv run --with reportlab python graph-rag/scripts/render_final_test_sets.py $runDir "$runDir/Test_Sets.pdf"
```

The third command makes separate provider calls on all 46 turns, including turns the app normally handles locally. Repeat that command to resume missing replies. The podium replay checks model predictions and SHAP against the final specification and includes the archived three-model explanations for the same inputs. Provider wording can vary between runs.
