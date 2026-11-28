# Part 1 scope and requirements

Source: Milestone 3 assignment, Sections 1.a, 1.b, and 2.a, pages 2–4.
The PDF is located at `../GUC_573_70_74713_2026-11-19T18_49_33.pdf`.

## Intent, operation, and question case

An intent is a family. An operation is an explicitly supported action inside it.
A question case is a particular request. Four different questions do not require
four different operations. We choose four operations per factual family to make
the supported scope explicit; this exceeds the minimum interpretation and creates
32 planned factual retrieval operations. Only their lexical routing is implemented.
Queries, entity extraction, and answers are not implemented by this catalog.

Prediction is one routing operation with four distinct requests. Out-of-scope is
one refusal operation with four different unsupported requests. Neither needs four
invented sub-capabilities. Database IDs in required slots are internal resolutions,
not user-facing inputs or outputs. Users supply names, codes, dates, or race details.

## Families and node types

| Family | Operations | Nodes across its operations |
|---|---|---|
| Driver performance | season_points; season_wins; season_podiums; circuit_average_finish | Circuit, Driver, Race, Result, Season |
| Constructor performance | season_points; season_wins; season_podiums; classified_finish_rate | Constructor, Race, Result, Season, Status |
| Head-to-head | finishing_order; shared_race_points; shared_race_wins; shared_race_podiums | Constructor, Driver, Race, Result |
| Race and circuit facts | race_winner; race_podium; circuit_location; circuit_race_count | Circuit, Driver, Race, Result |
| Qualifying and grid | season_qualifying_firsts; race_grid_gains; season_recorded_q3; race_qualifying_position | Driver, Qualifying, Race, Result, Season |
| Pit stops and strategy | race_fastest_stop; driver_race_stop_count; driver_race_stop_laps; race_average_stops | Driver, PitStop, Race, Result |
| Season and history | season_driver_list; season_constructor_list; season_gp_points_leader; team_changes | Constructor, Driver, Race, Result, Season |
| Driver profiles | nationality; birth_date; driver_code; recorded_number | Driver |
| Podium prediction | request_prediction | Driver, Race |
| Out of scope | refuse_unsupported | None |

## Operation-level question cases and inputs

### Driver performance

Historical performance of one driver.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| season_points | driver_id, year | Driver, Result, Race, Season | How many Grand Prix points did Hamilton score in 2020? |
| season_wins | driver_id, year | Driver, Result, Race, Season | How many wins did Leclerc record in 2022? |
| season_podiums | driver_id, year | Driver, Result, Race, Season | Count Norris's top-three finishes in 2023. |
| circuit_average_finish | driver_id, circuit_id, start_year, end_year | Driver, Result, Race, Circuit | What was Alonso's average finish at Monaco between 2010 and 2020? |

Scope conventions:

- season_points: Excludes sprint points; not automatically official championship points.
- circuit_average_finish: Define start eligibility and historical multi-entry consolidation before retrieval.
### Constructor performance

Historical performance of a constructor.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| season_points | constructor_id, year | Constructor, Result, Race, Season | How many Grand Prix points did Ferrari score in 2022? |
| season_wins | constructor_id, year | Constructor, Result, Race, Season | How many wins did McLaren record in 2021? |
| season_podiums | constructor_id, year | Constructor, Result, Race, Season | How many podiums did Mercedes record in 2020? |
| classified_finish_rate | constructor_id, start_year, end_year | Constructor, Result, Status, Race, Season | How reliable was Williams between 2014 and 2021? |

Scope conventions:

- season_points: Excludes sprint points and does not reconstruct official standings adjustments.
- classified_finish_rate: Reuse the MS2 Finished-or-+ status convention; do not call this mechanical-failure rate.
### Head-to-head

Compare two drivers in races shared at the same constructor.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| finishing_order | driver_one_id, driver_two_id, constructor_id | Driver, Result, Constructor, Race | Who finished ahead more often, Norris or Ricciardo at McLaren? |
| shared_race_points | driver_one_id, driver_two_id, constructor_id | Driver, Result, Constructor, Race | Compare Hamilton and Bottas on points in shared races at Mercedes. |
| shared_race_wins | driver_one_id, driver_two_id, constructor_id | Driver, Result, Constructor, Race | Compare Leclerc and Sainz on wins in shared races at Ferrari. |
| shared_race_podiums | driver_one_id, driver_two_id, constructor_id | Driver, Result, Constructor, Race | Compare Vettel and Webber on podiums in shared races at Red Bull. |
### Race and circuit facts

Race classifications and circuit records.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| race_winner | race_id | Race, Result, Driver | Who won the 2019 German Grand Prix? |
| race_podium | race_id | Race, Result, Driver | Show the top three at the 2022 British Grand Prix. |
| circuit_location | circuit_id | Circuit | In which country and city is Silverstone? |
| circuit_race_count | circuit_id, start_year, end_year | Circuit, Race | How many races were held at Monza between 2010 and 2020? |
### Qualifying and grid

Qualifying outcomes and starting-grid comparisons.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| season_qualifying_firsts | driver_id, year | Driver, Qualifying, Race, Season | How many poles did Leclerc take in 2022? |
| race_grid_gains | race_id | Race, Result, Driver | Which driver gained the most places at the 2021 Italian Grand Prix? |
| season_recorded_q3 | driver_id, year | Driver, Qualifying, Race, Season | How many recorded Q3 times did Norris have in 2023? |
| race_qualifying_position | driver_id, race_id | Driver, Qualifying, Race | Where did Hamilton qualify at the 2020 British Grand Prix? |

Scope conventions:

- season_qualifying_firsts: Qualifying position one is not guaranteed to equal the final starting grid pole.
- race_grid_gains: Exclude unnumbered grid slots and define eligibility before ranking.
- season_recorded_q3: Recorded-Q3 coverage is not a verified count of all Q3 appearances.
### Pit stops and strategy

Statistics from recorded pit stops; no tyre-compound inference.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| race_fastest_stop | race_id | PitStop, Race, Driver | What was the fastest pit stop at the 2023 Qatar Grand Prix? |
| driver_race_stop_count | driver_id, race_id | PitStop, Driver, Race | How many pit stops did Norris make at the 2023 British Grand Prix? |
| driver_race_stop_laps | driver_id, race_id | PitStop, Driver, Race | On which laps did Alonso pit at the 2023 Monaco Grand Prix? |
| race_average_stops | race_id | PitStop, Driver, Race, Result | What was the average number of pit stops per driver at the 2022 Italian Grand Prix? |

Scope conventions:

- race_fastest_stop: Use the dataset duration, not an assumed stationary service time.
- race_average_stops: Include zero-stop drivers from distinct result-listed drivers; state this population.
### Season and history

Season participation, historical totals, and team movement.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| season_driver_list | year | Season, Race, Result, Driver | Which drivers participated in the 2022 season? |
| season_constructor_list | year | Season, Race, Result, Constructor | Which constructors competed in the 2021 season? |
| season_gp_points_leader | year | Season, Race, Result, Driver | Who led the recorded Grand Prix points totals in 2020? |
| team_changes | from_year, to_year | Season, Race, Result, Driver, Constructor | Which drivers changed teams between 2020 and 2021? |

Scope conventions:

- season_driver_list: Participation means result-listed; it is not a verified start count.
- season_gp_points_leader: Excludes sprint points and official standings adjustments; do not claim an official champion.
- team_changes: Primary constructor = most entries; deterministic tie break required.
### Driver profiles

The additional family: driver biographical metadata.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| nationality | driver_id | Driver | What is Hamilton's nationality? |
| birth_date | driver_id | Driver | When was Leclerc born? |
| driver_code | Either resolved driver_id or supplied driver_code | Driver | Which driver has the code HAM? |
| recorded_number | driver_id | Driver | What is Norris's recorded number? |

Scope conventions:

- driver_code: Exactly one lookup mode is needed; ask if the name or code is absent or ambiguous.
- recorded_number: This is driver metadata, not historical event numbers.
### Podium prediction

Recognize and route; the teammate supplies model execution.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| request_prediction | driver_id, race_id | Driver, Race | Predict Norris at the 2024 Miami Grand Prix. |

Four distinct development requests:

- Predict Norris at the 2024 Miami Grand Prix.
- What are Leclerc's podium chances at the 2023 Monaco Grand Prix?
- Will Hamilton finish in the top three at the 2024 British Grand Prix?
- Predict Alonso at the 2023 Dutch Grand Prix starting fifth.

Scope conventions:

- request_prediction: Driver/race support historical lookup; manual feature entry can be handled by the prediction module. Do not invent unspecified features.
### Out of scope

Unsupported topics; uncertainty alone is not proof of out-of-scope.

| Operation | Required internal slots | Nodes | Development question |
|---|---|---|---|
| refuse_unsupported | None | None | Give me a cake recipe. |

Four distinct development requests:

- Give me a cake recipe.
- What is the weather forecast for tomorrow?
- Which tyre compound did Norris use in the 2023 British Grand Prix?
- Play Hamilton's radio messages from the 2021 British Grand Prix.

## Section 1.a checklist

| Requirement | Current evidence / work remaining |
|---|---|
| Same labels for both approaches | Ten family labels defined in intents.json; neural classifier pending. |
| Rule-based keywords, patterns, paraphrases | Family/operation baseline runs; broader paraphrase coverage pending. |
| One neural approach | Embedding similarity selected; implementation/model choice pending. |
| Embed examples once; cosine similarity | Pending embedding implementation. |
| Minimum score and best/second-best intent margin | Pending development calibration; compare distinct family labels. |
| Uncertain classification asks for rephrasing | Baseline returns clarify; neural behavior pending. |
| Follow-up retains cached intent if no new intent | Baseline accepts cached family and operation; full session handling pending. |
| Do not reject as out-of-scope by similarity alone | Required policy; neural implementation pending. Unknown rule wording currently clarifies. |
| At least 50 labelled questions, at least four per intent | 50 candidate cases, five per family, in evaluation/intent_questions.json; human review pending. |
| Different wording from classifier examples | Separate development examples and evaluation file; no exact duplicates. Do not tune on evaluation cases. |
| Accuracy and confusion matrix for each approach | Pending both implementations and evaluation runner. |
| Justify deployed classifier | Pending comparison; no winner selected. |
| Include out-of-scope and podium prediction | Both present; prediction recognition only, no scoring. |

## Section 1.b checklist

| Requirement | Current evidence / work remaining |
|---|---|
| Drivers, constructors, circuits, races, years/ranges | Required slots defined per operation; entity extractor pending. |
| Driver full names and surnames | Resolver pending; ambiguous surnames must ask. |
| Team short names and compact aliases | Resolver pending, including redbull and mercedes amg. Lexical name patterns are not entity resolution. |
| Circuit names and cities | Resolver pending; resolve multiple matches without guessing. |
| Grand Prix name plus year resolves a race | Resolver pending; validate uniqueness and coverage. |
| Missing or ambiguous required entity | Planned clarify response; implementation pending. Do not execute retrieval first. |
| Session entity cache | Pending; preserve family, operation, entities, and clarification separately. |
| Update only explicitly changed slots | Pending, including year-only and driver-only follow-ups. |
| Pronouns reuse driver context | Family rule recognizes some pronouns; actual resolution pending. |
| Out-of-domain does not clear cache | Classifier does not mutate state; session implementation must preserve cache. |
| Show cache in interface | Integration requirement for the UI teammate; not implemented here. |

## Section 2.a dependencies for this contract

Use the PDF's explicit ten-total interpretation: seven named families, added
driver_profiles, prediction, and out_of_scope. The document also contains broader
wording about ten retrieval types; retain any future TA clarification.

Three planned multi-hop families: driver performance (Result → Race → Season or
Circuit), constructor performance (Result → Race → Season), qualifying and grid
(Qualifying → Race → Season). Several others also qualify when templates exist.
Multi-entity families include driver performance (driver/year), head-to-head
(two drivers/constructor), and qualifying (driver/race).

Novelty must be demonstrated by operations, not by renaming old queries. Candidate
new coverage exists in seven factual families:

| Family | New operation relative to MS2 verification queries |
|---|---|
| Driver performance | Season podium count |
| Constructor performance | Constructor season wins or podiums |
| Head-to-head | Shared-race points/wins/podium comparison beyond finishing order |
| Race and circuit facts | Race podium and circuit location |
| Qualifying and grid | Qualifying firsts, recorded Q3, grid gains |
| Pit stops and strategy | Fastest recorded stop and stop counts |
| Driver profiles | Biographical lookup |

This is a design coverage map, not evidence that retrieval is finished. Query
templates must later preserve the MS2 schema/directions, use parameters, return
named bounded results, and distinguish no data from zero. Actual query execution
and test results are needed before claiming the retrieval requirements are met.

## Evaluation boundaries

Catalog questions are development examples. Unit tests check those and boundary
behavior; they are not held-out accuracy measurements. The separate 50-question
candidate set has five requests per label, covers all planned operations, and
includes unsupported F1 and non-F1 topics. Review labels before freezing it.
Add context-bearing dialogue cases for follow-ups, missing/ambiguous entities, and
cache preservation separately. A sentence-only classifier benchmark cannot verify
those behaviors. The later 30-item QA and five prediction cases belong to wider
integration evaluation, not evidence that this Part 1 implementation is complete.

## Next implementation order

1. Review the family/operation contract and candidate evaluation labels.
2. Implement entity lookup, aliases, required-slot validation, and clarification.
3. Implement per-session context merging and conversational checks.
4. Implement embeddings and calibrate score/margin on development data.
5. Freeze the evaluation cases, compare both methods, report confusion matrices
   and accuracy, and justify the deployed method.
6. Hand family, operation, entities, and status to retrieval or prediction integration.
