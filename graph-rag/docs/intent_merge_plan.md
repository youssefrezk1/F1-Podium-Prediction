# Intent merge plan (Phase 1: comparison and proposal)

Status: **approved with changes; Phase 2 started**. Nothing of the teammate's was deleted or moved.

## 0. Approved changes (these override anything below that disagrees)

1. **14 intents.** `dataset_stats` is kept, built later, trimmed to `T_counts`,
   `T_seasons_covered`, `T_coverage_by_table`, `T_status_list`. That makes 52 core templates
   and 7 intents new vs MS2 (the six in section 6 plus `dataset_stats`).
2. **Shared surnames:** keep drivers who raced in the named race, season or range; if more
   than one remains, ask with clickable choices; remember the user's pick for the session.
3. **No entities are cached from result rows.** A pronoun with no cached driver asks.
4. **Average pit stops:** classified finishers only, zero-stop finishers included, only
   races with pit-stop data (2011+). The answer states the definition.
5. **Build order:** one template per intent end to end first, then widen.
6. Short intent names and `_id` slots; pole counts use `grid = 1`; embedding classifier;
   layout in section 7; C4, C7, C8, C9 approved.
7. A teammate writes and freezes the test set before rules and examples are tuned.
8. **Ownership:** Youssef and the workbook author own Sections 1-3. Another teammate owns
   Sections 4, 5 and 6. Handoffs: see `pipeline_contract.md`.

**Build state:** all 52 core templates and the 3 pre-race templates are built and run on
Aura. "Later" items in section 5 are not built. `records_rankings` and the other intents
use the template ids in `retrieval/templates.py` (the season points template is split into
`T_season_driver_points` and `T_season_constructor_points`).

Sources: the MS3, MS2 and MS1 briefs and the F1 primer; this repo (commit `b1091db`,
author Youssef_Rezk); `ms3_intents_proposal_v2.xlsx` (all 8 sheets); `queries.txt` and the
CSVs in the separate `ACL-MS2` folder. Nothing was run against Aura.

## Cleanup: teammate's files awaiting approval

Nothing here has been removed. These were created by Youssef; remove only after he agrees.
Git history keeps them either way.

| Item | Used by the app? | Suggestion |
|---|---|---|
| `archive/early-drafts/` (10 files) | No. His rule baseline was adapted into `understanding/rules.py` | Remove. First give `evaluation/intent_questions.json` (50 candidate questions) to the test-set writer if they want it |
| `docs/intent-scope.md` | No. Superseded by this document | Remove |
| `README.md`, planning sections | Out of date (says there is no application) | Rewrite as a README for the current project |

## 1. What is in the repo

| Item | What it is | State |
|---|---|---|
| `README.md`, `docs/intent-scope.md` | 10 family names agreed; question types **not approved** | Planning only |
| `pyproject.toml`, `.env.example`, `.gitignore` | Python >= 3.12, no dependencies | Fine |
| `archive/early-drafts/intents.json` | 10 families, 34 operations, slots, regex rules, one example per operation (4 for prediction and out-of-scope) | Unapproved draft |
| `.../understanding/rules.py` | Rule classifier: returns family + operation, or asks to rephrase; basic follow-up handling | **Works**, narrow |
| `.../retrieval/__init__.py`, other `__init__.py` | Docstring only | Stub |
| `.../tests/test_rules.py` | 7 unit tests | **7/7 pass** (Python 3.13) |
| `.../evaluation/intent_questions.json` | 50 labelled questions, 5 per family | Marked "human review pending" |
| `.../PART1_SCOPE.md` | Design notes and requirement checklist | Draft. Its PDF path is broken |

**Not present:** Cypher, entity extraction, gazetteer, session cache, neural classifier,
LLM calls, logging, Neo4j connection code, data files.

### How well the rules generalise

The tests only check the sentences the rules were written from. As an extra check I ran the
rules on your workbook's example questions. This is **not** an accuracy measurement: the
scope is wider than his, and the intents with no equivalent in his set are left out.

| Questions | Correct | Asked to rephrase | Wrong intent |
|---:|---:|---:|---:|
| 123 | 41 (33%) | 76 | 6 |

Specific problems:
- "Who won the 2023 Austrian sprint?" and "Who won the Champions League?" are classified
  as `race_winner`. The first would answer with the Grand Prix winner.
- "Who won the most races at Monaco?" is also classified as `race_winner`.
- Out-of-scope is one regex covering four topics (recipe, weather, tyre compound, radio).
- Several patterns hard-code driver, team and circuit names (`hamilton|leclerc|...`).

I did not run his rules on his 50 evaluation questions. **I have now read them**, so I am no
longer a blind author for the new rules (see decision 8).

## 2. Cypher review

**There are no Cypher queries from your teammate** in the repo, on any remote branch (only
`Milestone3` exists), or in the main checkout. `PART1_SCOPE.md` says queries are not
implemented. Your workbook has template **names** only, no Cypher.

The only Cypher found is `ACL-MS2/queries.txt` (the five MS2 queries). All relationship
directions, property names and types match the schema. None is usable as a template as is,
because all values are literals.

| MS2 query | Schema correct? | Needed before reuse |
|---|---|---|
| Q1 2021 points and wins | Yes. A missing `position` is correctly not counted as a win | `$year`; add `LIMIT` |
| Q2 reliability 2014-2021 | Yes | `$year_from`, `$year_to`, minimum entries; add `LIMIT` |
| Q3 Hamilton v Bottas | Yes | `$driver_id`, `$driver2_id`. Aggregate per race first: shared drives can give two rows, so one race could count for both |
| Q4 Monaco before 2020 | Yes. Uses the typed `date` | Parameters; add `LIMIT` |
| Q5 primary-team changes | Yes. Tie-break matches the MS2 rule | Two year parameters; also return old and new team names |

Design notes in his drafts to settle before writing Cypher:
- "Use the dataset duration": display `duration`, but **order by `milliseconds`**.
- "Average stops includes zero-stop drivers": your PS-05 path uses PitStop only, so it
  excludes them. In the CSVs, 199 of 285 races with pit data have at least one
  result-listed driver with no stop, so the two definitions often differ.

## 3. Side-by-side comparison

| Yours (14) | His (10) | Match | Notes |
|---|---|---|---|
| `driver_stats` | `driver_performance` | Same | Yours has 17 question types, his 4 |
| `constructor_stats` | `constructor_performance` | Same | His 4 are all in yours |
| `head_to_head` | `head_to_head` | Same name, **different slots** | His: two drivers **and** constructor required. Yours: constructor optional, also team v team |
| `race_result` | `race_and_circuit_facts` | Part | He joins race and circuit |
| `circuit_info` | `race_and_circuit_facts` | Part | His `circuit_location`, `circuit_race_count` |
| `qualifying_grid` | `qualifying_and_grid` | Same | Pole definition differs (section 4) |
| `pit_stops` | `pit_stops_and_strategy` | Same | Average-stops definition differs |
| `season_overview` | `season_and_history` | Same | His 4 are all in yours |
| `driver_info` | `driver_profiles` | Same | His extra tenth family |
| `podium_prediction` | `podium_prediction` | Same | His requires driver and race (see 4) |
| `out_of_scope` | `out_of_scope` | Same | His policy: uncertainty alone is not out-of-scope. Keep |
| `constructor_info` | none | **Only yours** | |
| `records_rankings` | none | **Only yours** | |
| `dataset_stats` | none | **Only yours** | |

**Only in his work, as intents:** none. His narrower operations (shared-race points, wins
and podiums; classified-finish rate; stop count and stop laps; Q3 count; participant lists)
are all covered by your question types.

**Only in his work, worth keeping:** the decision statuses (classified / follow-up /
clarify), "two operations matched, so ask", the follow-up pattern, the scope notes, the
evaluation JSON format, the tests, and the rule that no default is applied silently.

### Structural difference

His rules predict **family + operation**. Your design predicts **intent**, then picks a
template. The brief defines an intent as a family, so both classifiers should be compared
on the intent label only. We then need a **template router**: plain rules that pick the
template from the entities present plus cue words. It must be tested separately, and its
mistakes counted under the "query" stage in the error analysis.

### Naming and slot conflicts

| Concept | Yours | His | Proposed |
|---|---|---|---|
| Intent labels | `driver_stats` | `driver_performance` | Yours (shorter; `_info` and `_stats` contrast clearly) |
| Driver | `driver`, `driver_2` | `driver_id`, `driver_one_id`, `driver_two_id` | `driver_id`, `driver2_id` |
| Team | `constructor`, `constructor_2` | `constructor_id` | `constructor_id`, `constructor2_id` |
| Circuit, race | `circuit`, `race` | `circuit_id`, `race_id` | `circuit_id`, `race_id` |
| One season | `season` | `year` | `year` |
| Range | `year_from`, `year_to` | `start_year`, `end_year` | `year_from`, `year_to` |
| Team changes | `season`, `season_2` | `from_year`, `to_year` | `year_from`, `year_to` |

`_id` names say that the slot holds a resolved graph ID, which is what goes into Cypher.
In the cache, setting `year` must clear the range, and the reverse.

### Pairs likely to confuse a classifier

| Pair | Example | Tie-break |
|---|---|---|
| driver_stats / head_to_head | "Compare Norris in 2022 and 2023" | head_to_head only with two entities of the same type |
| driver_stats / records_rankings | "Who has the most wins?" | No named driver or team, plus a superlative: rankings |
| records_rankings / season_overview | "Who scored most in 2016?" | One season: season_overview. Range or all-time: rankings |
| driver_stats / race_result | "Where did Albon finish at the 2020 Tuscan GP?" | A specific race: race_result |
| driver_stats / qualifying_grid | "Leclerc poles 2022" | Pole, grid or qualifying wording: qualifying_grid |
| race_result / season_overview | "Who won in 2019?" | See contradiction C4 |
| race_result / circuit_info | "Where was the 2020 Sakhir GP?" | Race named: race_result |
| driver_info / constructor_stats | "How many wins did Hamilton get with McLaren?" | A metric: driver_stats |
| constructor_info / driver_info | "Which teams did Pérez drive for?" | The entity asked **about** decides |
| podium_prediction / driver_stats | "Will Leclerc podium at Monaco?" / "Did Leclerc podium at Monaco?" | Tense and prediction words |

## 4. Contradictions and problems found

| ID | Problem | Evidence | Proposed fix |
|---|---|---|---|
| C1 | **Your sheet defines "pole" two ways.** QG-04 uses the Qualifying path; QG-05, QG-07 and RK-03 use `grid = 1`; his draft uses Qualifying position 1 | CSVs: 14 of 494 races with qualifying data differ. Lewis Hamilton: 104 by grid, 107 by qualifying. Verstappen: 40 / 43. Michael Schumacher: 68 / 36 (qualifying data starts 1994) | Decision 5 |
| C2 | **"Hamilton" maps to Lewis in your Entities sheet**, but the brief says to ask when a name matches several drivers | Duncan and Lewis Hamilton both exist. So do Jos and Max Verstappen, and Nico and Keke Rosberg (45 shared surnames). The brief's own examples use "Hamilton" | Decision 4 |
| C3 | **"New vs MS2 = 9" is optimistic** | It counts season_overview, which your own note says overlaps Q5 (its points table also overlaps Q1). records_rankings is a leaderboard like Q1 and Q4 | Count only the 6 with no overlap (section 6) |
| C4 | Follow-ups sheet: "Who won in 2019?" should ask which race | SO-08 (winner of every race in a season) answers it | Ask: "one Grand Prix, all races, or the points leader?" |
| C5 | Follow-up "he" = the **winner** from the previous answer | The brief says to cache the last identified entities. The winner comes from result rows, not the message | Cache a driver from results only when the result names exactly one; show it as "from results" |
| C6 | **City lookup is not enough** | "Barcelona" matches only two old circuits in `circuit_loc` (Montjuïc, Pedralbes), not the modern Barcelona-Catalunya circuit | Hand-written aliases; ask when several remain |
| C7 | Missing season: your sheet means "whole career"; his draft says never default silently | | Default to career **only** where the intent allows it, and say so in the answer. Otherwise ask |
| C8 | Prediction: his draft requires driver and race | Brief section 4: missing features get default values, shown in grey | Always route; pre-fill what was extracted |
| C9 | Brief asks for a "championship points leader" | Standings are not in the graph; "official standings" is out of scope in your sheet | Answer with summed GP points and the caveat. "Official standings" gets the refusal |
| C10 | **Team roles disagree** | Brief: member 1 = intents and entities; 2 = Cypher, **Section 4**, QA test set, error analysis; 3 = LLM; 4 = session cache, logging, UI. You: you + teammate own Sections 1-3. His README: a teammate owns the LLM layer | Decision 1 |
| C11 | "At least six of the ten new" | The ten includes out-of-scope and prediction; unclear whether they can count as new | Meet 6 with retrieval intents only |
| C12 | His `intent-scope.md` asks for owner approval before code or commands | Your workflow also stops here | Agree with him before Phase 2 |

Coverage checked in the CSVs: qualifying from **1994**, Q2 from **2005**, Q3 from **2006**,
pit stops from **2011**, fastest-lap rank from **2004**. No (year, Grand Prix name) pair
repeats, so name + year identifies a race. Circuit + year is ambiguous 4 times. "Lotus"
matches many constructor rows; an exact full-name match should win (so "McLaren" is not
ambiguous with "McLaren-Ford"), but "Lotus" should still ask.

Still unverified: that Aura matches the CSVs. Two templates need MS1 material that I have
not seen: the mechanical-failure status list and the nationality-to-country map.

## 5. Proposed merged intent list: 13 intents

Hops = relationships crossed in the longest core template. "Req." is the minimum for the
intent; a template can require more. **Core** is built first, **later** only if time allows.

| # | Intent | Brief category | Required | Optional | Core templates | Later | Hops | New vs MS2 | Source |
|--:|---|---|---|---|---|---|--:|---|---|
| 1 | `driver_stats` | Driver performance | driver | year / range, circuit, team | `T_driver_stats`, `T_driver_status_breakdown`, `T_driver_results_list`, `T_driver_points_by_season` | | 3 | No (Q1, Q4) | Merged |
| 2 | `constructor_stats` | Constructor performance | team | year / range, circuit | `T_constructor_stats` (incl. classified rate), `T_constructor_status_breakdown`, `T_constructor_points_split`, `T_constructor_points_by_season` | `T_constructor_one_twos`, mechanical-only filter | 3 | No (Q2) | Merged |
| 3 | `head_to_head` | Head-to-head | 2 drivers **or** 2 teams | shared team, year / range, circuit | `T_h2h_teammates` (ahead, points, wins, podiums in shared races), `T_h2h_drivers_totals`, `T_h2h_drivers_grid`, `T_h2h_constructors` | | 3 | No (Q3) | Merged: his shared-race operations + your wider pairs |
| 4 | `race_result` | Race and circuit facts | race (GP or circuit, + year) | driver, team, top N | `T_race_classification`, `T_race_driver_result`, `T_race_team_result`, `T_race_retirements`, `T_race_fastest_lap`, `T_race_details` | | 2 | **Yes** | Merged |
| 5 | `circuit_info` | Race and circuit facts | circuit **or** country / city | year / range | `T_circuit_profile` (incl. races held), `T_circuit_winners`, `T_circuit_search` | altitude and coordinate ranges | 3 | **Yes** | Merged |
| 6 | `qualifying_grid` | Qualifying and grid | race **or** driver | year / range, top N | `T_race_qualifying`, `T_driver_qualifying_race`, `T_driver_poles`, `T_driver_q3`, `T_race_grid_gains` | `T_race_grid_vs_quali`, `T_pole_conversion` | 3 | **Yes** | Merged |
| 7 | `pit_stops` | Pit stops and strategy | race **or** driver + year | team | `T_race_pitstop_extremes`, `T_race_pitstops`, `T_race_pitstop_average`, `T_driver_pitstops_race`, `T_driver_pitstops_season`, `T_team_pitstops_race` | `T_season_pitstop_races`, busiest laps | 4 | **Yes** | Merged |
| 8 | `season_overview` | Season and history | year **or** range / two years / GP name | round | `T_season_calendar`, `T_season_driver_points`, `T_season_constructor_points`, `T_season_winners`, `T_season_participants`, `T_team_changes` | `T_gp_years`, `T_races_by_date` | 3 | Partly (Q1, Q5): **not counted** | Merged |
| 9 | `driver_info` | Extra (the required tenth) | driver **or** nationality / code | | `T_driver_profile`, `T_driver_search`, `T_driver_teams`, `T_driver_career_span` | `T_driver_age_at_race` | 2 | **Yes** | Merged |
| 10 | `constructor_info` | Extra | team **or** nationality | year, second team | `T_constructor_profile` (incl. first and last season), `T_constructor_drivers`, `T_constructor_search`, `T_drivers_for_both` | | 4 | **Yes** | Yours |
| 11 | `records_rankings` | Season and history | metric (fixed list) | range, circuit, nationality, top N | `T_rank_drivers`, `T_rank_constructors` | youngest / oldest, best season, MS1 DE questions | 3 | Partly: **not counted** | Yours, trimmed |
| 12 | `podium_prediction` | Required | none to route | driver, race, grid | none (prediction view) | | 0 | n/a | Merged |
| 13 | `out_of_scope` | Required | none | | none (fixed refusal) | | 0 | n/a | Merged |

**48 core templates** (4+4+4+6+3+5+6+6+4+4+2), each needing a real-data test and an
empty-result test. Your sheet has 69. If time is short, cut question types before testing.

**Dropped as an intent: `dataset_stats`** (13 question types, 8 templates). It asks about
the database, not about F1, matches no brief category, and adds a vague label. Cost: "How
many races are in the database?" would be refused as unsupported, and `DB-04` coverage
checks become a one-off script.

**`records_rankings` is kept but trimmed.** "Who has the most wins at Monaco?" is a natural
question, the graph can answer it, and calling it out-of-scope would be false.

### Four genuinely different questions per intent

| Intent | Four different questions (workbook IDs) |
|---|---|
| driver_stats | season points (DS-01); retirements and reasons (DS-07); average finish at a circuit (DS-12); points per season (DS-17) |
| constructor_stats | season points (CS-01); reliability over a range (CS-04); retirement reasons (CS-06); points split (CS-11) |
| head_to_head | finished ahead as teammates (HH-01); career comparison (HH-04); started ahead (HH-05); team v team (HH-07) |
| race_result | winner (RR-01); one driver's result (RR-04); retirements (RR-05); fastest lap (RR-06) |
| circuit_info | location (CF-01); circuits in a country (CF-04); races held (CF-07); winners by year (CF-09) |
| qualifying_grid | pole sitter (QG-01); a driver's Q times (QG-03); Q3 count (QG-06); biggest gainer (QG-08) |
| pit_stops | fastest stop (PS-01); a driver's stops (PS-04); average stops (PS-05); a team's stops (PS-08) |
| season_overview | calendar (SO-02); points leader (SO-05); drivers in a season (SO-10); team changes (SO-12) |
| driver_info | nationality (DI-01); teams driven for (DI-06); career span (DI-07); search by nationality (DI-09) |
| constructor_info | nationality (CI-01); search by nationality (CI-03); drivers in a season (CI-06); drove for both (CI-08) |
| records_rankings | most wins ever (RK-01); most poles (RK-03); most wins at a circuit (RK-07); top teams (RK-08) |
| podium_prediction | PR-01 to PR-04. They differ mainly in what is pre-filled |
| out_of_scope | sprint, official standings, tyres, non-F1 |

## 6. Requirement recheck for the merged list

| Rule (Section 2 and 1a) | Target | Merged | Result |
|---|---|---|---|
| Total intents | >= 10 | 13 | Pass |
| Out-of-scope and prediction intents | both | both | Pass |
| All seven brief categories | 7 | 7 | Pass |
| Intents crossing 2+ hops | >= 3 | 11 | Pass |
| Intents taking more than one entity | >= 2 | head_to_head always; race_result, qualifying_grid, pit_stops and constructor_info have two-entity templates | Pass |
| New vs MS2, no overlap | >= 6 | exactly 6: race_result, circuit_info, qualifying_grid, pit_stops, driver_info, constructor_info | Pass, **no spare**. Do not merge any of these six |
| 4 different questions per intent | each | table above | Pass on paper; verified only once templates and router exist |
| Test set | >= 50, >= 4 per intent | 13 labels; aim for about 65 | To do |

**Reusing his 50 evaluation questions:** relabel to the new names. After the split,
race_result has 3 (INT-016, 017, 020) and circuit_info 2 (INT-018, 019). constructor_info
and records_rankings have none. At least 11 new questions are needed (1 + 2 + 4 + 4).

## 7. Design proposals for Phase 2

**Neural classifier: embedding similarity** (his drafts already chose it). It runs locally,
costs nothing, gives the same output each run, and cannot fail with an API error. Start
with a small sentence-embedding model such as `all-MiniLM-L6-v2` or `bge-small-en-v1.5`,
and choose on a development set. Calibrate the minimum score and margin there, never on the
test set.

**Out-of-scope with embeddings.** Similarity alone must not decide it. Proposal: label a
message out-of-scope only with separate evidence: (a) an unsupported-topic cue (sprint,
tyre, weather, salary...), or (b) no F1 entity, no F1 word and no follow-up shape.
Otherwise ask to rephrase. Report the confusion matrix with and without this gate, and say
that the gate shares word lists with the rule classifier.

**Layout** (keeps his `src/acl_ms3` package; `archive/` stays untouched):

```text
src/acl_ms3/
  understanding/  rules.py, embeddings.py, entities.py, gazetteer.py, session.py
  retrieval/      templates.py, router.py, neo4j_client.py
  llm/            prompts.py, providers.py, fallback.py
  pipeline.py     the one function the Streamlit app calls
  logging.py      one JSON line per turn and per model call
data/             intent_examples.json, aliases.json
eval/             intent_test.json, run_intent_eval.py, run_llm_eval.py
tests/
app/              Streamlit (other teammate)
```

`rules.py` and the tests would be **copied** from the archive and then changed. The regex
lists with hard-coded names would be replaced by patterns over entity placeholders such as
`<driver>`.

**Environment:** the default `python` here is 3.9, but the project needs 3.12+ (3.13 is
installed). `.env` with the Aura credentials is only in `ACL-MS2`; you would copy it into
this checkout (it is git-ignored).

## 8. Decisions needed from you

| # | Decision | Recommendation |
|--:|---|---|
| 1 | Which sections do you and Youssef own, and who does session cache, Section 4, LLM layer and logging (C10)? | Confirm with the team before Phase 2 |
| 2 | Approve 13 intents (drop `dataset_stats`, trim `records_rankings`)? | Yes |
| 3 | Intent and slot names (section 3) | Short intent names, `_id` slots |
| 4 | Shared surnames (C2) | Keep only drivers who raced in the named race, season or range; if more than one remains, or no time is given, ask. No "famous driver" default. So "Hamilton in 2019" resolves, "How many wins does Hamilton have?" asks |
| 5 | Meaning of "pole" (C1) | `grid = 1` for every count (all eras, one number), stated in the answer. Qualifying position and times for "who qualified first" and Q1/Q2/Q3, using grid only when a race has no qualifying data, and saying so |
| 6 | Neural classifier | Embedding similarity |
| 7 | Average pit stops | Include zero-stop drivers among result-listed drivers, and state it |
| 8 | Who writes the test questions? | A teammate who writes no classifier examples adds and reviews them; freeze the set before rules are written. I have read the current 50, so I should not write new ones |
| 9 | Folder layout | Section 7 |

Also confirm C4, C5, C7, C8 and C9, or say what you want instead.
