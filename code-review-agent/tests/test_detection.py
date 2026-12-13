"""Accuracy check against labelled samples. Run: python -m tests.test_detection"""
from pathlib import Path

from agents.orchestrator import detect

EXPECTED = {
    "vulnerable.py": {"SEC01", "SEC02"},
    "Vulnerable.java": {"SEC01", "SEC02", "QLT07"},
    "smelly.py": {"SEC03", "SEC05", "SEC06", "QLT01", "QLT04", "QLT05", "QLT07"},
    "Smelly.java": {"SEC04", "SEC06", "QLT05", "QLT07", "QLT08", "QLT09"},
    "clean.py": set(),
}


def main():
    tp = fp = fn = 0
    for name, want in EXPECTED.items():
        path = Path("sample_code") / name
        got = {f.rule for f in detect(path.read_text(), "java" if path.suffix == ".java" else "python")}
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
        print(f"{name:18} missed={sorted(want - got)} extra={sorted(got - want)}")
    print(f"precision={tp / (tp + fp):.2f} recall={tp / (tp + fn):.2f}")
    assert not fp and not fn


if __name__ == "__main__":
    main()
