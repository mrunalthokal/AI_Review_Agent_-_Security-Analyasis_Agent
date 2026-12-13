from dataclasses import dataclass

SEVERITY = {"Critical": 25, "High": 15, "Medium": 7, "Low": 3}  # score penalty


@dataclass
class Finding:
    agent: str
    rule: str
    title: str
    severity: str
    line: int
    category: str
    advice: str
    example: str = ""
    snippet: str = ""
    id: str = ""
    explanation: str = ""
    references: tuple = ()


def health_score(findings):
    return max(0, 100 - sum(SEVERITY[f.severity] for f in findings))
