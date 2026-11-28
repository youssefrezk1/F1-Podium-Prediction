"""Grounded-answer prompt: persona, context, task."""
import json

PERSONA = ("You are a careful Formula 1 data analyst. You explain records from a knowledge graph "
           "to fans in plain, conversational English, and you never go beyond the records you are given.")

TASK = """Task:
1. Answer the question using only the context above. Do not use your own knowledge of Formula 1.
2. Quote numbers and names exactly as they appear in the rows.
3. Do not add any count, name, date or fact that is not in the context. Do not count or total rows yourself.
4. If the rows do not contain what the question asks, say that the context is insufficient.
5. End with one short sentence stating the scope of the figures (what the data covers and excludes).
Keep the answer short."""


def build(question: str, intent: str, entities: dict, rows: list[dict], scope: str) -> list[dict]:
    """entities: {slot: {"label": ...}}. Returns chat messages."""
    shown = {slot: info["label"] for slot, info in entities.items()}
    context = (
        f"Context:\nQuestion: {question}\nDetected intent: {intent}\n"
        f"Entities: {json.dumps(shown, ensure_ascii=False)}\n"
        f"Rows retrieved from the knowledge graph:\n{json.dumps(rows, ensure_ascii=False, default=str)}\n"
        f"Scope of the data: {scope}"
    )
    return [{"role": "system", "content": PERSONA},
            {"role": "user", "content": f"{context}\n\n{TASK}"}]


def as_text(messages: list[dict]) -> str:
    return "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages)
