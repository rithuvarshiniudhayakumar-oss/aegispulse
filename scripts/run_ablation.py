"""Ablation: root-cause top-1 accuracy with and without the timing signal."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from incident.engine import IncidentEngine  # noqa: E402
from simulator.failures import SCENARIOS  # noqa: E402
from storage.database import Database  # noqa: E402


def main(n_seeds=30):
    seeds = [2000 + s for s in range(n_seeds)]  # different from the benchmark seeds
    rows = ["| Scenario | Structure only | Structure + timing |", "|---|---|---|"]
    with tempfile.TemporaryDirectory() as tmp:
        engine = IncidentEngine(Database(f"{tmp}/ablation.db"))
        for name, failure in SCENARIOS.items():
            if failure.root is None:
                continue
            without = sum(engine.analyze(name, seed=s, use_timing=False)["root_cause"] == failure.root
                          for s in seeds)
            with_t = sum(engine.analyze(name, seed=s, use_timing=True)["root_cause"] == failure.root
                         for s in seeds)
            rows.append(f"| {name} | {without / n_seeds:.3f} | {with_t / n_seeds:.3f} |")
    table = f"Root-cause top-1 accuracy over {n_seeds} seeds per scenario.\n\n" + "\n".join(rows)
        (ROOT / "docs" / "ablation.md").write_text(table + "\n", encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()