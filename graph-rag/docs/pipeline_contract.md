# Pipeline contract (for the UI, prediction and report owner)

Version 1. Fields may be added; existing names will not change without telling you.

## Calling it

```python
from acl_ms3.pipeline import Pipeline
from acl_ms3.understanding.session import Session

pipeline = Pipeline()                 # create once (st.cache_resource)
session = Session()                   # one per user (st.session_state)

result = pipeline.handle("Who won the 2019 German Grand Prix?", session,
                         models=["groq:<model>", "ollama:<model>"])   # optional, max 2 in the UI
```

- `handle` changes `session` in place and returns a `PipelineResult`.
- `result.to_dict()` gives plain JSON types.
- `pipeline.available_models()` lists the model ids for the two dropdowns.
- Settings come from environment variables or `.env` (see `.env.example`).

## `PipelineResult`

| Field | Type | Meaning |
|---|---|---|
| `status` | str | One of the values in the next table. **Branch on this** |
| `message` | str | The user's message, unchanged |
| `reply` | str or None | Fixed text to show when there are no model answers (clarification, refusal, no data, not supported, graph error) |
| `intent` | str or None | One of the 14 labels |
| `intent_info` | dict | `method` (`rules` / `embedding`), `status` (`classified` / `follow_up` / `gate` / `unsure`), `reason`, `scores` (top 3, embedding only) |
| `entities` | dict | Slots used for **this** turn: `{slot: {"value", "label", "source"}}`. `source` is `message`, `cache`, `choice` or `derived` (race id from name or circuit plus year) |
| `cache` | dict | `{"intent", "slots": {slot: {"value","label"}}, "surname_choices": {surname: {"value","label"}}}`. Show this in the UI |
| `clarification` | dict or None | See below |
| `template_id` | str or None | For example `T_race_classification` |
| `cypher` | str or None | The template text exactly as run |
| `params` | dict or None | Query parameters |
| `rows` | list[dict] | Named columns; `[]` if nothing was found |
| `scope_note` | str or None | What the figures cover and exclude |
| `graph` | dict or None | Only for graph-shaped results, see below |
| `answers` | list[dict] | One per requested model, see below |
| `prediction` | dict or None | `{"driver_id", "race_id", "grid"}`; any value may be None |
| `log` | dict | The record written to `eval/results/turns.jsonl` |

### `status`

| Value | What the UI should do | Retrieval trace? |
|---|---|---|
| `answer` | Show `answers` side by side | Yes |
| `no_data` | Show `reply`; no model is called | Yes (empty rows) |
| `clarify` | Show `clarification` in the chat thread | No |
| `out_of_scope` | Show `reply` | **No** |
| `prediction` | Switch to the prediction view and pre-fill from `prediction` | No |
| `unsupported` | Show `reply`: the question type is recognised but not built yet | No |
| `error` | Show `reply`: the knowledge graph could not be queried | No |

### `clarification`

```json
{"question": "Which Hamilton do you mean?",
 "slot": "driver_id",
 "options": [{"label": "Lewis Hamilton (British)", "reply": "Lewis Hamilton", "value": 1},
             {"label": "Duncan Hamilton (British)", "reply": "Duncan Hamilton", "value": 2}]}
```

Show `options` as buttons. **When one is clicked, call `handle(option["reply"], session)`.**
The user may also type the answer. `options` is empty when the reply must be typed (for
example a missing year). A new unrelated question cancels the pending clarification.

### `answers`

```json
{"model": "groq:<model>", "text": "...", "error": null, "used_fallback": false,
 "latency_s": 0.84, "input_tokens": 512, "output_tokens": 61, "prompt": "..."}
```

If a call fails or the key is missing: `error` is exactly `"API connection error"`,
`used_fallback` is `true`, and `text` is a direct reading of the rows. Show `error` and
`text`; show nothing else about the failure. Latency and token counts are then null.

### `graph`

```json
{"nodes": [{"id": "n12", "label": "Driver", "caption": "Lewis Hamilton",
            "properties": {"driverId": 1}}],
 "edges": [{"source": "n40", "target": "n12", "type": "BY_DRIVER"}],
 "statements": ["(Result)-[:BY_DRIVER]->(Driver)"]}
```

`graph` is `None` for aggregates (totals, averages, counts): show the rows only. `id`
values are only meaningful inside one result. The subgraph is limited to the rows shown.

## Podium prediction (Section 4)

We return only what the message named:
`{"driver_id": 846, "race_id": 1146, "grid": 3}`. IDs are the Milestone 2 graph IDs, which
are the same as the CSV IDs. No features are computed on our side, and missing values never
trigger a clarification. A driver surname that is still ambiguous gives `driver_id: null`.

Planned (not built yet): templates with a `$before_date` parameter for "pre-race graph
facts": driver record at a circuit, constructor reliability, driver recent results. Each
will use only races with `Race.date < $before_date`. Their ids and columns will be listed
here when they land.

## Files for the report (Section 6)

All under `eval/results/`, readable without running our code.

| File | Content | State |
|---|---|---|
| `turns.jsonl` (git-ignored while developing; evaluation runs will be saved and committed) | One JSON object per turn: `timestamp`, `session_id`, `message`, `status`, `intent`, `intent_info`, `entities`, `template_id`, `cypher`, `params`, `rows`, `models` (each: `model`, `prompt`, `answer`, `error`, `latency_s`, `input_tokens`, `output_tokens`) | Written now |
| `intent_accuracy.csv`, `intent_confusion_rules.csv`, `intent_confusion_embedding.csv` | Intent comparison | After the test set is frozen |
| `llm_comparison.csv`, `prompting_zero_vs_few.csv`, `before_after.csv` | LLM evaluation | Later |

API keys and database credentials are never written to any of these files.
