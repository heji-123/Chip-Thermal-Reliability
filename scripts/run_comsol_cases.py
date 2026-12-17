from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

CASES = [
    ("V0.90", 0.90, 0.10),
    ("V1.00", 1.00, 0.10),
    ("V1.10", 1.10, 0.10),
    ("V1.20", 1.20, 0.10),
    ("cooling_low", 1.00, 0.05),
    ("cooling_high", 1.00, 0.20),
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--model",
        required=True,
        help="Path to the COMSOL chip_cooling.mph model",
    )
    parser.add_argument("--nominal-power", type=float, default=10.0)
    parser.add_argument("--nominal-flow", type=float, default=0.10)
    args = parser.parse_args()

    import mph

    client = mph.Client()
    model = client.load(str(Path(args.model)))
    rows = []
    try:
        for name, voltage_factor, flow in CASES:
            power = args.nominal_power * voltage_factor**2
            model.parameter("P0", f"{power:.4f}[W]")
            model.parameter("U0", f"{flow:.4f}[m/s]")
            start = time.time()
            model.solve("研究 1：无辐射")
            temperature = np.asarray(model.evaluate("comp1.T", unit="K"))
            rows.append(
                {
                    "case": name,
                    "voltage_factor": voltage_factor,
                    "power_w": power,
                    "flow_mps": flow,
                    "max_temperature_k": float(temperature.max()),
                    "min_temperature_k": float(temperature.min()),
                    "mean_temperature_k": float(temperature.mean()),
                    "solve_seconds": round(time.time() - start, 2),
                }
            )
            print(rows[-1], flush=True)
    finally:
        client.clear()

    output = ROOT / "results" / "thermal_cases.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False)
    print("saved", output)


if __name__ == "__main__":
    main()
