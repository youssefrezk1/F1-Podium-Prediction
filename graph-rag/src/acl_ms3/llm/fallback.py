"""Direct reading of the retrieved rows, used when a model call fails."""


def describe(rows: list[dict], scope: str) -> str:
    lines = ["From the knowledge graph:"]
    for row in rows:
        lines.append("- " + "; ".join(f"{k.replace('_', ' ')}: {'not recorded' if v is None else v}"
                                      for k, v in row.items()))
    if scope:
        lines.append(f"Scope: {scope}")
    return "\n".join(lines)
