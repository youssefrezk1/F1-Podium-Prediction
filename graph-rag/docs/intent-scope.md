# Intent scope — pending question-type review

The family names below are agreed. Their supported question types are not yet
approved. The examples describe possible scope, not implemented functionality.

| Intent family | Internal label | Meaning |
|---|---|---|
| Driver performance | `driver_performance` | Historical results and performance of an individual driver. |
| Constructor performance | `constructor_performance` | Historical constructor results and explicitly defined reliability statistics. |
| Head-to-head | `head_to_head` | Explicitly defined comparisons between drivers or constructors. |
| Race and circuit facts | `race_and_circuit_facts` | Recorded race outcomes, event details, and circuit facts. |
| Qualifying and grid | `qualifying_and_grid` | Qualifying records, grid positions, and defined comparisons with race outcomes. |
| Pit stops and strategy | `pit_stops_and_strategy` | Recorded stop counts, laps, and durations; no tyre-compound inference. |
| Season and history | `season_and_history` | Recorded season calendars, participation, historical totals, and team changes. |
| Driver profiles | `driver_profiles` | Driver biography and attribute lookup; the additional intent family. |
| Podium prediction | `podium_prediction` | Recognize prediction requests and route extracted details to the prediction module. |
| Out of scope | `out_of_scope` | Unsupported requests; uncertain classification alone is not proof of unsupported scope. |

## Define each supported question type

For each approved type, record:

- A clear description and representative natural-language question.
- Information supplied by the user, required information, and optional filters.
- Named output values and their scope.
- Nodes/relationships needed, verified against the Milestone 2 graph.
- Behavior for missing inputs, ambiguous matches, missing data, and follow-ups.
- Applicable counting and historical-data conventions.

One family can contain question types with different required inputs. For
example, a season podium count needs a driver and season; a circuit win count
also needs a circuit and an agreed time scope. Do not invent defaults silently.

## Review requirements before implementation

The brief explicitly counts seven named families plus out-of-scope, prediction,
and one additional family as ten. We follow that count. Its broader wording about
ten retrieval types is inconsistent; retain any later TA clarification.

The final scope must demonstrate:

- All seven named subject categories covered.
- At least four distinct question cases per intent, not just four paraphrases.
- At least three factual types using two or more graph hops.
- At least two types requiring multiple entities.
- At least six genuinely new question types relative to the five MS2 verification
  queries; renaming an old query is not sufficient.

Part 1 will ultimately need:

- Rule-based classification and one neural approach on the same label set.
- For embeddings: cosine similarity, precomputed examples, a calibrated minimum
  score and margin between distinct best and second-best intent families.
- Clarification for uncertainty, missing required inputs, and ambiguous names.
- Entity resolution for drivers, constructors, circuits, races, seasons/ranges,
  including aliases and circuit cities.
- Session context that preserves intent, requested statistic, entities, and
  pending clarification, replacing only newly specified details.
- Out-of-scope requests that do not clear the previous valid context.
- A visible entity cache in the later interface.
- At least 50 labelled evaluation questions, at least four per intent, separate
  from development examples; accuracy, confusion matrices, and a justified
  deployed-classifier choice. Formal evaluation preparation is deferred until
  after the first implementation, as requested.

No requirement above is claimed complete solely because it appears in this plan.
Review one family at a time, starting with Driver performance. Borrow selected
ideas from the teammate's workbook; keep optional capabilities on a later list.
