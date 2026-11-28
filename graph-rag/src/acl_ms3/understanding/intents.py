"""The label set, shared by both classifiers, and the shared decision rules."""
import re
from dataclasses import dataclass, field

LABELS = (
    "driver_stats", "constructor_stats", "head_to_head", "race_result", "circuit_info",
    "qualifying_grid", "pit_stops", "season_overview", "driver_info", "constructor_info",
    "records_rankings", "dataset_stats", "podium_prediction", "out_of_scope",
)

# Topics the graph cannot answer. "engine failure" must stay in scope.
OUT_OF_SCOPE_CUES = re.compile(
    r"\bsprint|\bofficial\b.*\bstandings\b|\bstandings\b.*\bofficial\b|\blap time on lap\b"
    r"|\bfp[123]\b|\bpractice\b|\bty(?:re|ire)s?\b|\bcompounds?\b|\bweather\b|\brain\w*\b|\bwas .* wet\b"
    r"|\bsafety cars?\b|\bred flags?\b|\bwhy\b.*\bpenalt|\bwhich engine\b|\bengine supplier\b"
    r"|\bteam principal\b|\bsalar\w+|\bearns?\b|\bcontract\w*|\bnews\b|\bradio\b"
    r"|\bhow long is\b|\blap length\b|\bgreatest\b|\bin your opinion\b|\bdo you think\b|\brecipes?\b")

# Only F1-specific wording: "who won" or "points" alone is not evidence of Formula 1.
F1_WORDS = re.compile(
    r"\b(?:f1|formula|grand prix|gp|race[sd]?|racing|drivers?|constructors?|teams?|circuits?|tracks?"
    r"|seasons?|championships?|podiums?|poles?|qualif\w*|grid|pit ?stops?|pitted|laps?"
    r"|retirements?|dnfs?|database|dataset|knowledge graph)\b")

_ELLIPTICAL_START = re.compile(r"^(?:and|what about|how about|same for|also)\b")
_FILLER = {"in", "at", "for", "the", "and", "what", "about", "how", "same", "also", "of", "with", "then"}


@dataclass
class Decision:
    intent: str | None
    status: str                    # classified | follow_up | gate | unsure
    method: str                    # rules | embedding
    reason: str
    scores: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"method": self.method, "status": self.status, "reason": self.reason,
                "scores": self.scores}


def is_elliptical(masked: str) -> bool:
    """'And in 2020?', 'What about Norris?', '2021?': only entities and filler words."""
    if _ELLIPTICAL_START.search(masked):
        return True
    words = masked.split()
    return bool(words) and all(w.startswith("<") or w in _FILLER for w in words)


def outside_f1(extraction) -> bool:
    """Gate evidence that does not depend on similarity: no F1 entity, no F1 word, no pronoun."""
    return (not extraction.has_entity and not extraction.pronoun
            and not F1_WORDS.search(extraction.masked))
