"""Pick the template inside an intent. Deterministic; the classifier only chooses the intent.

Each choice uses the entities available (`slots`) and cue words in the masked message.
`specific` is True when something in this text picked the template, False when it is the
intent's default. A follow-up with nothing specific keeps the previous template.
"""
import re

from acl_ms3.retrieval.templates import TEMPLATES, Template

METRICS = (("fastest_laps", r"\bfastest laps?\b"), ("poles", r"\bpoles?\b"),
           ("podiums", r"\bpodiums?\b"), ("points", r"\bpoints?\b"),
           ("starts", r"\bstarts?\b|\bstarted\b|\bappearances\b|\braced\b"),
           ("wins", r"\bwins?\b|\bwon\b|\bvictor\w+"))

TEAM_WORDS = r"\bteams?\b|\bconstructors?\b"
BY_SEASON = r"\b(?:each|every|per|by) (?:season|year)\b|\bseason by season\b|\byear by year\b"
RETIREMENTS = r"\bretir\w*|\bdnfs?\b|\bdid not finish\b|\bfail\w*"

# intent -> ordered (template id, cue words). The first matching cue wins.
CUES = {
    "driver_stats": (
        ("T_driver_status_breakdown", RETIREMENTS),
        ("T_driver_points_by_season", BY_SEASON),
        ("T_driver_results_list",
         r"\brace by race\b|\b(?:each|every) (?:race|grand prix)\b|\bresults\b|\bfinish\b.*\beach\b"),
    ),
    "constructor_stats": (
        ("T_constructor_status_breakdown", r"\bwhy\b|\breasons?\b|\bretir\w*|\bdnfs?\b|\bfailures?\b"),
        ("T_constructor_points_split", r"\bsplit\b|\bbetween its\b|\b(?:each|per|by) driver\b|\bshare\w*\b"),
        ("T_constructor_points_by_season", BY_SEASON),
    ),
    "qualifying_grid": (
        ("T_driver_q3", r"\bq3\b"),
        ("T_race_grid_gains", r"\bgain\w*|\bmade up\b|\bclimbed\b|\bplaces\b.*\bgrid\b"),
        ("T_driver_poles", r"\bfront row\b|\baverage (?:grid|starting)\b|\bhow many\b.*\bpoles?\b"),
    ),
    "season_overview": (
        ("T_team_changes", r"\b(?:chang|switch|swap|mov)\w*\b.*\bteams?\b|\bteam changes\b"),
        ("T_season_winners", r"\bwinners?\b|\bwho won (?:each|every)\b"),
        ("T_season_participants",
         r"\b(?:drivers|teams|constructors)\b.*\b(?:raced|compet\w+|participat\w+|took part|entered)\b"
         r"|\b(?:which|list|how many) (?:drivers|teams|constructors)\b"),
        ("T_season_calendar", r"\bcalendar\b|\brounds?\b|\bschedule\b|\bhow many races\b|\b(?:first|last) race\b"
                              r"|\blist\b.*\braces\b"),
        ("points", r"\bpoints?\b|\bleader\b|\bled\b|\bchampion\w*|\bstandings\b"),
    ),
    "driver_info": (
        ("T_driver_teams", r"\bteams?\b|\b(?:drive|drove|driven|raced|drives) for\b"),
        ("T_driver_career_span", r"\bdebut\w*|\bcareer span\b|\b(?:first|last) race\b|\bhow many seasons\b"),
        ("T_driver_profile", r"\bnationality\b|\bborn\b|\bbirth\w*|\bcode\b|\bnumber\b|\bprofile\b"
                             r"|\bwho is\b|\babout\b|\bfirst name\b|\bsurname\b|\bfrom\b"),
    ),
    "dataset_stats": (
        ("T_status_list", r"\bstatus\w*\b"),
        ("T_coverage_by_table", r"\bavailable\b|\bfrom which year\b|\bsince when\b|\bcoverage\b"
                                r"|\bhow far back\b"),
        ("T_seasons_covered", r"\bseasons?\b|\byears?\b"),
        ("T_counts", r"\bhow many\b|\bcounts?\b|\bnumber of\b|\brecords?\b"),
    ),
}


def metric_in(masked: str) -> str | None:
    return next((name for name, pattern in METRICS if re.search(pattern, masked)), None)


def _cue(intent: str, text: str) -> str | None:
    return next((tid for tid, pattern in CUES.get(intent, ()) if re.search(pattern, text)), None)


def choose(intent: str, text: str, slots: dict) -> tuple[str | None, bool]:
    """Returns (template id or None, specific)."""
    def has(*names):
        return any(name in slots for name in names)

    def said(pattern):
        return re.search(pattern, text) is not None

    venue = has("gp_name", "circuit_id")

    if intent in ("driver_stats", "constructor_stats"):
        found = _cue(intent, text)
        default = "T_driver_stats" if intent == "driver_stats" else "T_constructor_stats"
        return (found, True) if found else (default, False)

    if intent == "head_to_head":
        if has("constructor2_id"):
            return "T_h2h_constructors", True
        if said(r"\b(?:started|starting|starts) ahead\b|\bgrid\b|\bout ?qualif\w+|\bqualif\w+"):
            return "T_h2h_drivers_grid", True
        if has("constructor_id") or said(r"\bteammates?\b|\bshared\b|\bfinish\w* ahead\b|\bahead more\b"):
            return "T_h2h_teammates", True
        return "T_h2h_drivers_totals", False

    if intent == "race_result":
        if said(r"\bfastest lap\b"):
            return "T_race_fastest_lap", True
        if has("driver_id"):
            return "T_race_driver_result", True
        if has("constructor_id"):
            return "T_race_team_result", True
        if said(r"\bretir\w*|\bdnfs?\b|\bdid not finish\b"):
            return "T_race_retirements", True
        if said(r"\bwhen\b|\bwhat date\b|\bwhich round\b|\bwhat round\b|\bwhere\b|\bwhich (?:circuit|track)\b"
                r"|\bstart time\b"):
            return "T_race_details", True
        if said(r"\bwon\b|\bwinn\w+|\bwin\b|\bpodium\b|\btop\b|\bresults?\b|\bclassification\b"
                r"|\bfinish\w*|\bpoints?\b|\bscored\b"):
            return "T_race_classification", True
        return "T_race_classification", False

    if intent == "circuit_info":
        if has("country") and not has("circuit_id"):
            return "T_circuit_search", True
        if said(r"\bwho won\b|\bwinners?\b"):
            return "T_circuit_winners", True
        return "T_circuit_profile", False

    if intent == "qualifying_grid":
        found = _cue(intent, text)
        if found:
            return found, True
        if said(r"\bpoles?\b") and has("driver_id") and not venue:
            return "T_driver_poles", True
        if has("driver_id") and (venue or said(r"\bqualif\w+|\bq[12]\b")):
            return "T_driver_qualifying_race", True
        if has("driver_id"):
            return "T_driver_poles", False
        return "T_race_qualifying", False

    if intent == "pit_stops":
        if has("constructor_id"):
            return "T_team_pitstops_race", True
        if has("driver_id"):
            if not venue and has("year") and not said(r"\bwhen\b|\blaps?\b"):
                return "T_driver_pitstops_season", True
            return "T_driver_pitstops_race", True
        if said(r"\baverage\b|\bmean\b"):
            return "T_race_pitstop_average", True
        if said(r"\bfastest\b|\bquickest\b|\bshortest\b|\bslowest\b|\blongest\b"):
            return "T_race_pitstop_extremes", True
        if said(r"\bhow many\b|\beach driver\b|\bper driver\b|\btotal\b|\bwho (?:pitted|stopped) first\b"
                r"|\bfirst (?:pit )?stop\b"):
            return "T_race_pitstops", True
        return "T_race_pitstop_extremes", False

    if intent == "season_overview":
        found = _cue(intent, text)
        teams = said(TEAM_WORDS) or said(r"\bwhich team\b")
        if found == "points" or (found is None and has("round")):
            return ("T_season_constructor_points" if teams else "T_season_driver_points"), True
        return found, found is not None

    if intent == "driver_info":
        if not has("driver_id") and has("nationality", "year"):
            return "T_driver_search", True
        found = _cue(intent, text)
        return (found, True) if found else ("T_driver_profile", False)

    if intent == "constructor_info":
        if has("constructor2_id"):
            return "T_drivers_for_both", True
        if not has("constructor_id") and has("nationality"):
            return "T_constructor_search", True
        if said(r"\bwho (?:drove|raced|drives)\b|\b(?:which|how many|list)\b.*\bdrivers\b|\bdrivers (?:of|for|did)\b"):
            return "T_constructor_drivers", True
        return "T_constructor_profile", False

    if intent == "records_rankings":
        if said(TEAM_WORDS):
            return "T_rank_constructors", True
        return "T_rank_drivers", False

    if intent == "dataset_stats":
        found = _cue(intent, text)
        return (found, True) if found else (None, False)

    return None, False


def route(intent: str, masked: str, slots: dict) -> tuple[Template | None, str, bool]:
    """Returns (template or None, why not, specific)."""
    template_id, specific = choose(intent, masked, slots)
    if template_id is None:
        return None, f"I can't answer that kind of {intent.replace('_', ' ')} question yet.", False
    return TEMPLATES[template_id], "", specific
