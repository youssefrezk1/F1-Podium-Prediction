# Handoff: what is done and what is left

As of 29 November 2026. **Deadline: 10 December 2026, 23:59.**
Status words: **Done**, **Partly** (built, but something required is missing), **To do**.
Section numbers are those of the Milestone 3 brief.

## 1. Start here

1. Get the code (see "Branches" below), then follow the setup in [../README.md](../README.md).
2. **Database:** the free Aura tier we used has ended (29 November). Suggested replacement,
   not yet decided or tried: a local Neo4j 5 or newer on each computer (see below). Use
   your own Groq key, and never share keys or passwords through git.
3. Run `uv run pytest -q`. The last full run, on Aura, passed 252 tests.
4. Read [pipeline_contract.md](pipeline_contract.md) (how to call the code) and section 0
   of [intent_merge_plan.md](intent_merge_plan.md) (agreed decisions).

### Local database

It is built with the Milestone 2 script, so the schema and IDs stay the same.

1. Install Neo4j (for example Neo4j Desktop), create a database and start it.
2. In the Milestone 2 folder, put the local `URI` (usually `neo4j://localhost:7687`),
   `USERNAME` and `PASSWORD` in `config.txt`. `Create_kg.py` reads `config.txt` before
   `.env`.
3. Run `uv run python Create_kg.py` there. It should report 51,113 nodes and 163,510
   relationships.
4. In this project's `.env`, set `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD` to the
   local values, and `NEO4J_DATABASE=neo4j`.

No code change should be needed, and `data/gazetteer.json` stays valid for a graph built
from the same CSVs.

### Branches

The work is on `claude/f1-intent-entity-extraction-ae95e9`. The submission branch is
`Milestone3`, which does **not** contain this work yet. This file alone is not enough: you
need the code too. Check on GitHub that you can see the branch, with `docs/handoff.md` in
it, before starting.

### Owners

| Who | Sections |
|---|---|
| Kareem and Youssef Rezk | 1, 2 and 3: intents and entities, graph retrieval, LLM layer |
| Mohamed and Hamza | 4, 5 and 6: prediction explainer, user interface, experiments and report |

"Our side" in this file means Sections 1 to 3. Section 6 covers the QA test set, the
explanation cases, the error analysis and the report. The evaluation **numbers for our
parts** (intent comparison, model comparison, zero-shot versus few-shot, before and after)
are produced by Sections 1 to 3 as plain files in `eval/results/` for the report.

The brief's own task table divides the work differently, and each member is assessed mainly
on the part they own, so everyone should be able to say which part is theirs.

## 2. Status by requirement

### 1a. Intent classification (owners: Kareem and Youssef)

| Requirement | Status | Notes |
|---|---|---|
| Rule-based classifier with paraphrase patterns | Partly | Works; initial rules, not tuned. `understanding/rules.py` |
| Neural classifier (embedding similarity) | Partly | Works. **Score 0.70 and margin 0.02 are uncalibrated guesses** |
| Minimum score and margin, else ask to rephrase | Done | |
| Follow-up with no new intent keeps the cached intent | Done | After a failed question, asks for the full question |
| Never out of scope by similarity alone | Done | Needs a topic word, or no sign of Formula 1 |
| Test set: 50+ questions, 4+ per intent (14 intents, so 56+) | **To do** | See below |
| Accuracy and confusion matrix for both | **To do** | No evaluation script yet |
| Justify the deployed classifier | **To do** | `rules` is only the temporary default |

**Order matters:** (1) someone who writes no classifier examples writes the test set and
freezes it; (2) tune rules, examples and thresholds on **separate** development questions;
(3) run both on the frozen set. The writer should not read `rules.py`,
`data/intent_examples.json` or `tests/test_question_types.py`.

Earlier draft of 50 questions (old 10 labels, needs relabelling and more questions; the
code's author has read it):

```powershell
git show b1091db:archive/early-drafts/evaluation/intent_questions.json
```

Development check, **not an accuracy result** (questions overlap what the classifiers were
built from): of 62 questions, rules got 54 right, 5 wrong, 3 rephrase; embedding got 48
right, 4 wrong, 10 rephrase. Known rule misses: "split between its drivers", comparing two
drivers' careers, "places did X gain", "stops did each driver make", "average number of
stops", "list the races in order", "who won each race in <year>", "born in <year>".
The embedding classifier is also not fully independent: it shares the out-of-scope checks
and uses the rules to see whether a follow-up names a new intent. Say so in the report.

### 1b. Entity extraction and cache

| Requirement | Status | Notes |
|---|---|---|
| Drivers, constructors, circuits, races, seasons and ranges | Done | Name list built from the graph |
| Full name or surname, team aliases, circuit name or city | Done | Nicknames in `data/aliases.json` |
| Missing or ambiguous entity: ask | Done | Choices returned for buttons; surname pick remembered |
| Follow-ups replace only the named slot | Done | The brief's examples are tested |
| Out-of-domain question keeps the cache | Done | |
| Show the cache in the interface | Partly | `result.cache` is ready; the UI must show it |

Behaviour to know: "wins did Hamilton have at Silverstone before 2020" asks Lewis or
Duncan once. No spelling correction. A first name alone works only if it is an alias.
Names taken from results are never cached.

### 2. Graph retrieval

| Requirement | Status | Notes |
|---|---|---|
| 10+ intents, all seven categories | Done | 14 intents |
| 3+ intents crossing two or more hops | Done | 11 |
| 2+ intents taking more than one entity | Done | head-to-head, race result, qualifying, pit stops, constructor info |
| 6+ new versus the Milestone 2 queries | Done | 7: race result, circuit, qualifying, pit stops, driver info, constructor info, dataset |
| Out-of-scope and podium-prediction intents | Done | |
| Each intent handles 4 different questions | Done for retrieval | Tested with the **correct intent supplied**; classifiers can still miss them |
| Parameterised templates, no user text in Cypher | Done | Query text is assembled only from fixed pieces in the code |
| M2 directions, named columns, ends with LIMIT or aggregation | Done | Checked by tests |
| No rows: say no data, no model call | Done | |

52 chat templates plus 3 pre-race ones, all run on Aura. Empty-result tests cover all but
the two whole-database summaries. Selected results were compared with the CSVs and the
Milestone 2 queries using temporary scripts that are **not in the repository**.
Not built (optional): one-two finishes, mechanical-failure filter, grid versus qualifying,
pole conversion, busiest pit laps, season pit totals, years a Grand Prix was held, races
by date, driver age at a race, youngest and oldest winners.
`data/mechanical_statuses.json` and `data/nationality_countries.json` (from Milestone 1)
are not used by any query yet.

### 3a. Grounded answers

| Requirement | Status | Notes |
|---|---|---|
| Prompt: persona, context, task | Done | `llm/prompts.py` |
| Follow-ups use the entity cache | Done | |
| Three or more models connected | Done | `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` on Groq |
| Compare them on the same prompts and rows | **To do** | |
| Zero-shot versus few-shot | **To do** | **Few-shot is not implemented** |
| API key kept out of the repository | Done | |
| Failure: only "API connection error", then read the rows | Done | Tested with a simulated failure |

Seen in 18 live answers (observations, not scores): gpt-oss-120b added "about 83%" for
0.8313, and for 2016 points mentioned a round limit nobody asked for (probably caused by
the wording of that template's scope note); gpt-oss-20b once dropped the old and new teams;
Qwen sometimes echoed column names such as `Driver_1_Ahead`. **Do not fix these before the
first evaluation run is saved**: one can be the before-and-after improvement.

Qwen was listed as Preview, so run comparisons early. Groq's rate-limit page showed 30
requests and 8,000 tokens per minute, 1,000 requests and 200,000 tokens per day for these
models; the plan those apply to was unclear. Check your account, and make the evaluation
script pause and resume.

### 3b. What the chat compares

| Requirement | Status | Notes |
|---|---|---|
| Two chosen models answer the same rows | Done in code | `handle(..., models=[a, b])` |
| Side-by-side display | **To do** | UI |
| Log every turn with all listed fields | Done | `eval/results/turns.jsonl` (git-ignored; save and commit evaluation runs) |

### 4. Podium prediction explainer (owners: Mohamed and Hamza)

| Item | Status |
|---|---|
| Chat routes to prediction and returns `driver_id`, `race_id`, `grid` | Done |
| Three `$before_date` graph-fact templates (see the contract) | Done |
| Load the saved Milestone 1 model and preprocessing, no retraining | To do |
| Compute pre-race features with Milestone 1 leakage rules | To do |
| Manual input: types, justified ranges, help text, refuse bad values | To do |
| Probability and class with the Milestone 1 threshold | To do |
| Live SHAP and/or LIME with the Milestone 1 setup | To do |
| Explanation prompt and its rules (no causal claims, nothing invented) | To do |

`llm/providers.chat(model, messages)` can be reused for the explanation. Handle
`ApiError`.

### 5. User interface (owners: Mohamed and Hamza)

All of the Streamlit app is **to do**: chat history with clarifications, two-model
comparison, retrieval trace, refusal without trace, cache display, and the prediction view
(grey defaults, Predict button, probability, class, actual finish, local explanation plot).

**Gap on our side:** the brief asks for a drawn subgraph plus node, edge and relationship
tables when results are graphical. Only **14 of 52** templates return graph data. Totals
and averages do not need it, but some list results probably do (for example race-by-race
results, season winners, team changes, a driver's teams, drivers for both teams, circuit
search). `T_circuit_winners` also draws only 10 of its up to 30 rows. Owners: Kareem and Youssef.

### 6. Experiments and report

| Item | Status | Owners |
|---|---|---|
| Architecture diagram | To do | Mohamed and Hamza |
| Table of intents, entities, example phrasing and template result | To do | Mohamed and Hamza, with our data |
| Intent accuracy and confusion matrices; deployed choice | To do | Kareem and Youssef |
| LLM metrics: correctness, faithfulness, out-of-scope refusal, mean latency, mean input and output tokens | To do | Kareem and Youssef |
| LLM metric: explanation fidelity | To do | Mohamed and Hamza |
| Script that prints qualitative-sheet items; two raters score fluency 1-5 and flag causal language | To do | Kareem and Youssef |
| Zero-shot versus few-shot; weakest metric before and after | To do | Kareem and Youssef |
| Error analysis by stage: intent, entity, query, misread rows, hallucination | To do | Mohamed and Hamza |
| Improvements and remaining limitations | To do | Mohamed and Hamza |
| QA test set, 30+ items with ambiguous names, follow-ups, out-of-scope, empty results; gold facts = correct template's output at run time | To do | Mohamed and Hamza |
| 5+ explanation cases, with a predicted podium and a predicted non-podium | To do | Mohamed and Hamza |

Ask the TA: the brief says the qualitative sheet has 4 questions per intent "40 in total",
which assumes 10 intents. We have 14.

Real material for "improvements": follow-ups attaching to an older question after a failed
one (fixed); shared 1950s wins double-counted in season points tables (fixed);
"Barcelona" matching only two old circuits by city (fixed with an alias); shared surnames.

### Submission

| Item | Status |
|---|---|
| Work on branch `Milestone3`, submitted through the form in the brief | **To do** |
| Repository private until the first 5 minutes of the evaluation | Check |
| Preprocessing, templates, LLM layer | Partly |
| Prediction module, interface, evaluation scripts, test sets | To do |
| README: how to run the app and the report | Partly |
| README: schema unchanged, refused questions | Done |
| README: how pre-race features are computed | To do |

## 3. Suggested order

1. Push the branch; set up the database.
2. Start now, in parallel: the frozen intent test set, the QA test set, the Streamlit app
   (the contract is enough) and the prediction module.
3. LLM evaluation script (with few-shot, pausing and resuming); save the first run.
4. Tune the classifiers on development questions; run the frozen intent test once.
5. Improve the weakest metric and rerun.
6. Add missing subgraph data; connect the app and prediction.
7. Report, README, merge to `Milestone3`, check from a fresh clone.

Every member must also be able to explain how a question flows through the whole pipeline;
the README section "How a question is handled" is the short version.
