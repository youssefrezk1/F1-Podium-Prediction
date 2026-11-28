"""Inspectable family/operation baseline; no entity extraction or query execution."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re

CATALOG = json.loads((Path(__file__).resolve().parents[3] / 'intents.json').read_text())
LABELS = frozenset(item['label'] for item in CATALOG)
OPERATIONS = {item['label']: frozenset(op['name'] for op in item['operations']) for item in CATALOG}
FOLLOW_UP = r"(?:and\b|what about\b|how about\b|\d{4}\s*[?.!]*$)"

@dataclass(frozen=True)
class IntentDecision:
    status: str
    intent: str | None
    operation: str | None
    reason: str
    candidates: tuple[str, ...] = ()

def classify(text: str, cached_intent: str | None = None,
             cached_operation: str | None = None) -> IntentDecision:
    """Return a family and operation, or ask for clarification.

    ponytail: finite lexical vocabulary; add entity validation and compare with
    embeddings before selecting the deployed classifier.
    """
    if not isinstance(text, str):
        raise TypeError('The question must be text.')
    if cached_intent is not None and cached_intent not in LABELS:
        raise ValueError('Unknown cached intent.')
    if cached_operation is not None and cached_operation not in OPERATIONS.get(cached_intent, ()):
        raise ValueError('The cached operation does not belong to the cached intent.')
    normalized = re.sub(r'\s+', ' ', text.casefold().replace('’', "'")).strip()
    if not normalized:
        return IntentDecision('clarify', None, None, 'Please enter a question.')
    matches = [(item['label'], op['name']) for item in CATALOG for op in item['operations']
               if any(all(re.search(pattern, normalized) for pattern in group)
                      for group in op['pattern_groups'])]
    families = {family for family, _ in matches}
    if 'out_of_scope' in families:
        if len(families) > 1:
            return IntentDecision('clarify', None, None, 'The request mixes supported and unsupported topics.',
                                  tuple(f'{f}.{o}' for f, o in matches))
    elif 'podium_prediction' in families:
        matches = [(f, o) for f, o in matches if (f, o) not in {
            ('driver_performance', 'season_podiums'), ('race_and_circuit_facts', 'race_podium')}]
    elif 'head_to_head' in families:
        matches = [(f, o) for f, o in matches if f not in {'driver_performance', 'constructor_performance'}]
    elif 'constructor_performance' in families:
        matches = [(f, o) for f, o in matches if f != 'driver_performance']
    candidates = tuple(f'{f}.{o}' for f, o in matches)
    if len(matches) == 1:
        family, operation = matches[0]
        return IntentDecision('classified', family, operation, 'Matched a catalog operation rule.', candidates)
    if len(matches) > 1:
        families = {f for f, _ in matches}
        family = next(iter(families)) if len(families) == 1 else None
        return IntentDecision('clarify', family, None, 'Multiple operations matched; please ask one at a time.', candidates)
    if cached_intent and cached_intent != 'out_of_scope' and re.match(FOLLOW_UP, normalized):
        return IntentDecision('follow_up', cached_intent, cached_operation,
                              'Reuse cached context; validate new entities before retrieval.')
    return IntentDecision('clarify', None, None, 'No clear supported operation matched. Please rephrase.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question')
    parser.add_argument('--cached-intent', choices=sorted(LABELS))
    parser.add_argument('--cached-operation')
    args = parser.parse_args()
    print(json.dumps(asdict(classify(args.question, args.cached_intent, args.cached_operation)), indent=2))
