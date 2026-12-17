from __future__ import annotations

import argparse
import time
from pathlib import Path

import mph
import numpy as np


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    args = parser.parse_args()

    client = mph.Client()
    try:
        model = client.load(str(Path(args.model)))
        start = time.time()
        model.solve("完整模型：载荷历程")
        load_seconds = time.time() - start
        start = time.time()
        model.solve("完整模型：疲劳评估")
        fatigue_seconds = time.time() - start
        values = np.asarray(
            model.java.result().evaluationGroup("eg1").getReal(), dtype=float
        )
        output = ROOT / "results" / "solder_fatigue_eval.csv"
        output.parent.mkdir(parents=True, exist_ok=True)
        np.savetxt(output, values, delimiter=",")
        print(
            {
                "load_seconds": round(load_seconds, 1),
                "fatigue_seconds": round(fatigue_seconds, 1),
                "evaluation_group_columns": values.tolist(),
                "output": str(output),
            }
        )
    finally:
        client.clear()


if __name__ == "__main__":
    main()
