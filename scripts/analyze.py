from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chip_reliability.reliability import analyze_cases, sensitivity


def main() -> None:
    cases = pd.read_csv(ROOT / "results" / "thermal_cases.csv")
    cases["max_temperature_c"] = cases["max_temperature_k"] - 273.15
    results = analyze_cases(cases)
    results.to_csv(ROOT / "results" / "reliability_cases.csv", index=False)
    sens = sensitivity(cases)
    sens.to_csv(ROOT / "results" / "sensitivity.csv", index=False)

    fig_dir = ROOT / "results" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    ordered = results.sort_values("voltage_factor")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(ordered["voltage_factor"], ordered["max_temperature_c"], marker="o")
    ax.set_xlabel("Relative voltage")
    ax.set_ylabel("Maximum temperature (C)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_dir / "temperature_vs_voltage.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.semilogy(ordered["voltage_factor"], ordered["b10_life_h"], marker="o")
    ax.set_xlabel("Relative voltage")
    ax.set_ylabel("Weibull B10 life (h)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_dir / "b10_vs_voltage.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ordered.plot(
        x="voltage_factor",
        y="failure_probability_mission",
        marker="o",
        legend=False,
        ax=ax,
    )
    ax.set_xlabel("Relative voltage")
    ax.set_ylabel("Weibull failure probability at mission time")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(fig_dir / "failure_probability_vs_voltage.png", dpi=160)
    plt.close(fig)

    package_path = ROOT / "results" / "package_thermal_stress.csv"
    if package_path.exists():
        package = pd.read_csv(package_path)
        power = package[package["power_w"] > 0].sort_values("power_w")
        thermal = package[package["power_w"] == 0].sort_values("ambient_c")

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(power["power_w"], power["max_temperature_c"], marker="o")
        ax.set_xlabel("Power (W)")
        ax.set_ylabel("Maximum temperature (C)")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(fig_dir / "package_temperature_vs_power.png", dpi=160)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(power["power_w"], power["max_von_mises_mpa"], marker="o")
        ax.set_xlabel("Power (W)")
        ax.set_ylabel("Maximum von Mises stress (MPa)")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(fig_dir / "package_stress_vs_power.png", dpi=160)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(thermal["ambient_c"], thermal["max_von_mises_mpa"], marker="o")
        ax.set_xlabel("Uniform temperature (C)")
        ax.set_ylabel("Maximum von Mises stress (MPa)")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(fig_dir / "package_stress_vs_temperature.png", dpi=160)
        plt.close(fig)

        package_payload = {
            "geometry": "2D silicon die / solder / FR4 substrate, 20 mm thickness",
            "cases": len(package),
            "power_range_w": [float(package[package["power_w"] > 0]["power_w"].min()), float(package["power_w"].max())],
            "max_temperature_c_range": [
                float(package["max_temperature_c"].min()),
                float(package["max_temperature_c"].max()),
            ],
            "max_von_mises_mpa_range": [
                float(package["max_von_mises_mpa"].min()),
                float(package["max_von_mises_mpa"].max()),
            ],
        }
        (ROOT / "results" / "package_metrics.json").write_text(
            json.dumps(package_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    payload = {
        "model": "COMSOL chip_cooling tutorial model, study 1 (no radiation)",
        "cases": len(cases),
        "max_temperature_k": float(cases["max_temperature_k"].max()),
        "max_temperature_c": float(cases["max_temperature_c"].max()),
        "min_temperature_k": float(cases["min_temperature_k"].min()),
        "max_activation_factor": float(results["activation_factor"].max()),
        "min_b10_life_h": float(results["b10_life_h"].min()),
        "max_failure_probability_mission": float(
            results["failure_probability_mission"].max()
        ),
        "sensitivity": {
            "activation_energy_range": [0.5, 0.9],
            "weibull_beta_range": [1.5, 2.5],
            "worst_b10_range_h": [
                float(sens["worst_b10_h"].min()),
                float(sens["worst_b10_h"].max()),
            ],
        },
        "assumptions": {
            "reference_temperature_c": 85.0,
            "activation_energy_ev": 0.7,
            "weibull_beta": 2.0,
            "reference_eta_h": 10000.0,
            "mission_time_h": 8760.0,
        },
    }
    (ROOT / "results" / "metrics.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
