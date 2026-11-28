"""Pick the template for an intent. Deterministic; the classifier only chooses the intent.

First slice: one template per intent. If the question asks for something that template
cannot answer, say it is not supported yet instead of returning unrelated rows.
"""
import re

from acl_ms3.retrieval.templates import TEMPLATES, Template

# intent -> (template id, words that must appear for the template to fit; None = always fits)
ROUTES = {
    "driver_stats": ("T_driver_stats", None),
    "constructor_stats": ("T_constructor_stats", None),
    "head_to_head": ("T_h2h_teammates", None),
    "race_result": ("T_race_classification",
                    r"\bwon\b|\bwinn\w+|\bwin\b|\bpodium\b|\btop\b|\bresults?\b|\bclassification\b|\bfinish\w*"),
    "circuit_info": ("T_circuit_profile", None),
    "qualifying_grid": ("T_race_grid_gains", r"\bgain\w*|\bmade up\b|\bclimbed\b"),
    "pit_stops": ("T_race_pitstop_extremes",
                  r"\bfastest\b|\bquickest\b|\bshortest\b|\bslowest\b|\blongest\b"),
    "season_overview": ("T_season_driver_points", r"\bpoints?\b|\bleader\b|\bled\b|\bchampion\w*"),
    "driver_info": ("T_driver_profile",
                    r"\bnationality\b|\bborn\b|\bbirth\w*|\bcode\b|\bnumber\b|\bprofile\b|\bwho is\b"
                    r"|\babout\b|\bfirst name\b|\bsurname\b|\bfrom\b"),
    "constructor_info": ("T_constructor_profile",
                         r"\bnationality\b|\bprofile\b|\babout\b|\bfirst\b|\blast\b|\bdebut\w*|\bcountry\b|\bfrom\b"),
    "records_rankings": ("T_rank_drivers", None),
    "dataset_stats": ("T_seasons_covered", r"\bseasons?\b|\byears?\b"),
}

METRICS = (("fastest_laps", r"\bfastest laps?\b"), ("poles", r"\bpoles?\b"),
           ("podiums", r"\bpodiums?\b"), ("points", r"\bpoints?\b"),
           ("starts", r"\bstarts?\b|\bstarted\b|\bappearances\b|\braced\b"),
           ("wins", r"\bwins?\b|\bwon\b|\bvictor\w+"))


def metric_in(masked: str) -> str | None:
    return next((name for name, pattern in METRICS if re.search(pattern, masked)), None)


def route(intent: str, masked: str, follow_up: bool, slots: dict) -> tuple[Template | None, str]:
    """Returns (template, "") or (None, why it is not supported yet)."""
    if intent == "head_to_head" and slots.get("constructor2_id"):
        return None, "Team-against-team comparisons are not built yet."
    if intent == "records_rankings" and re.search(r"\bteams?\b|\bconstructors?\b", masked):
        return None, "Team rankings are not built yet."
    if intent == "season_overview" and (slots.get("year_from") or
                                        re.search(r"\bteams?\b|\bconstructors?\b", masked)):
        return None, "I can only give one season's drivers' points so far."
    template_id, cue = ROUTES[intent]
    # An elliptical follow-up repeats the previous question, so its cue words are absent.
    if cue and not follow_up and not re.search(cue, masked):
        return None, f"That kind of {intent.replace('_', ' ')} question is not built yet."
    return TEMPLATES[template_id], ""
