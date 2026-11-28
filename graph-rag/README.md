# Formula 1 Assistant — Milestone 3

A planning base for the Formula 1 Graph-RAG assistant. Our immediate focus is
Part 1: understanding user questions through intent classification and entity
extraction. The LLM-answer layer is owned by a teammate; prediction execution
will be integrated separately.

## Current status

The ten intent family names are agreed. The specific question types, required
inputs, outputs, and clarification rules still need review before implementation.
See [intent scope](docs/intent-scope.md).

Earlier experimental code and question definitions are retained under
`archive/early-drafts/`. They are unapproved drafts, not the active application.
There is no application to launch and no dependency installation is needed yet.

```text
.
├── README.md
├── docs/
│   └── intent-scope.md
├── pyproject.toml
├── .env.example
├── .gitignore
└── archive/
    └── early-drafts/
```

## Running the Phase 2 code

Needs Python 3.12+ (installed through `uv`) and a git-ignored `.env` (see `.env.example`).

```powershell
uv sync --python 3.13
uv run python -m acl_ms3.understanding.gazetteer   # build data/gazetteer.json from the graph
uv run pytest
uv run python scripts/demo.py
```

See `docs/intent_merge_plan.md` (design) and `docs/pipeline_contract.md` (interface).
The sections below describe the earlier planning stage.

## Review-first workflow

1. Confirm what each intent family means.
2. Select useful supported question types and define their inputs and outputs.
3. Check the selected scope against the assignment requirements.
4. Agree on clarification and conversation-memory behavior.
5. Obtain the project owner's approval before changing code or running commands.
6. Implement rule-based classification, entity handling, and a neural approach
   using the same labels. Prepare formal evaluation after the first implementation,
   separately from development examples.

Four different questions per intent do not require four different capabilities.
Do not inherit every question from the brainstorming catalog automatically.

## Previous milestones and configuration

This repository does not contain or modify Milestone 1 or Milestone 2.
Future retrieval will connect to the existing Neo4j database, preserve its labels
and relationship directions, and use predefined parameterized read queries.
The LLM will not write Cypher. Model execution will load saved Milestone 1
artifacts and preprocessing; it will not retrain the model inside the app.

`.env.example` lists future Neo4j connection settings. Real credentials belong in
an ignored `.env` file or environment variables. Configuration loading is not
implemented. Users supply familiar names, codes, dates, and race details;
database identifiers remain internal.

Use Python 3.12 or newer when implementation resumes. The submission branch is
`Milestone3`. Keep this repository private until the assignment's evaluation
procedure calls for changing its visibility.
