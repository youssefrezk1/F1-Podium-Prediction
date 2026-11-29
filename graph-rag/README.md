# Formula 1 Graph-RAG Assistant (Milestone 3)

Answers Formula 1 questions from the Milestone 2 Neo4j knowledge graph. The graph supplies
the facts; a language model only words them. The model never writes Cypher.

**State:** the question-answering pipeline (brief Sections 1 to 3) has a working first
version. The Streamlit app, the prediction module, the evaluations and the report are not
done. See [docs/handoff.md](docs/handoff.md) for the requirement-by-requirement status.

## Setup

1. Install [uv](https://docs.astral.sh/uv/). Python 3.12 or newer is needed.
2. Copy `.env.example` to `.env` and fill in the Neo4j settings, `GROQ_API_KEY` and
   `LLM_MODELS`. `.env` is git-ignored. **Never commit it.**
3. Make sure the Neo4j database is running (local setup: see `docs/handoff.md`).

```powershell
uv sync --python 3.13
```

## Run

```powershell
uv run pytest -q
```

```powershell
uv run python scripts/check_models.py
```

```powershell
uv run python scripts/demo.py "How many podiums did Leclerc get in 2022?" "And in 2020?"
```

Questions in one command share a conversation. `--model groq:<name>` (repeatable) picks
models. `INTENT_CLASSIFIER=embedding` switches classifier (default `rules`); its first use
downloads the `BAAI/bge-small-en-v1.5` model.

Tests that need the database use your `.env`. No test calls a language model.

Rebuild the entity name list only if the graph changes:

```powershell
uv run python -m acl_ms3.understanding.gazetteer
```

There is no Streamlit app yet, and no evaluation or report script yet.

## Layout

```text
src/acl_ms3/
  pipeline.py       Pipeline.handle(message, session): the one entry point
  understanding/    intent classifiers, entity extraction, session cache
  retrieval/        Cypher templates, router, Neo4j client, subgraph data
  llm/              grounded prompt, Groq calls, fallback text
  turnlog.py        one JSON line per turn in eval/results/turns.jsonl
data/               name list (from the graph), aliases, classifier examples, MS1 mappings
tests/              template, question-type and dialogue tests
scripts/            demo and model connection check
docs/               handoff, design decisions, interface contract
eval/results/       logs now; evaluation result files later
```

## How a question is handled

names and years found → names replaced by placeholders → intent classified → shared or
missing names settled (ask if unclear) → template chosen → parameterised Cypher run →
model words the rows → turn logged.

- 14 intents; 52 chat templates and 3 pre-race templates for the prediction explanation.
- No rows means "The knowledge graph has no data for that question"; no model is called.
- If a model call fails: "API connection error" plus a direct reading of the rows.

## Graph schema

**The Milestone 2 schema is unchanged.** All queries are read-only; no label, relationship
or property is added, renamed or removed.

Points are Grand Prix points only (no sprints). Summed points are not official standings.
Coverage: qualifying from 1994, Q3 from 2006, pit stops from 2011, fastest-lap rank from
2004. The data ends in 2024.

## Refused questions

Sprint races, official standings, lap-by-lap times, practice sessions, tyres, weather,
safety cars and red flags, reasons for penalties, engines, team principals, salaries,
contracts, news, team radio, circuit length, opinions, and questions unrelated to
Formula 1. Detection uses word lists, so an unusual wording may get "please rephrase"
instead of a refusal.

## Pre-race features (prediction)

**To be written by the prediction owner** (the brief requires this README to state how the
features are computed).

## Submission

The brief requires the branch `Milestone3` and a private repository until the evaluation.
