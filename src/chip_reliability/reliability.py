from __future__ import annotations

import math

import pandas as pd


KB_EV = 8.617333262e-5


def arrhenius_factor(
    temperature_k: float,
    reference_temperature_k: float = 358.15,
    activation_energy_ev: float = 0.7,
) -> float:
    """Arrhenius acceleration relative to a reference temperature."""
    return math.exp(
        activation_energy_ev / KB_EV
        * (1.0 / reference_temperature_k - 1.0 / temperature_k)
    )


def weibull_cdf(time_h: float, eta_h: float, beta: float) -> float:
    if eta_h <= 0 or beta <= 0:
        raise ValueError("eta and beta must be positive")
    if time_h <= 0:
        return 0.0
    return 1.0 - math.exp(-((time_h / eta_h) ** beta))


def weibull_b10(eta_h: float, beta: float) -> float:
    return eta_h * (-math.log(0.9)) ** (1.0 / beta)


def analyze_cases(
    cases: pd.DataFrame,
    reference_temperature_c: float = 85.0,
    activation_energy_ev: float = 0.7,
    beta: float = 2.0,
    reference_eta_h: float = 10000.0,
    mission_time_h: float = 8760.0,
    ambient_temperature_k: float = 293.15,
) -> pd.DataFrame:
    """Attach Arrhenius and Weibull metrics to COMSOL thermal cases."""
    rows = []
    reference_k = reference_temperature_c + 273.15
    for _, case in cases.iterrows():
        tmax_k = float(case["max_temperature_k"])
        acceleration = arrhenius_factor(
            tmax_k, reference_k, activation_energy_ev
        )
        eta = reference_eta_h / acceleration
        rows.append(
            {
                **case.to_dict(),
                "activation_factor": acceleration,
                "relative_life": 1.0 / acceleration,
                "characteristic_life_h": eta,
                "b10_life_h": weibull_b10(eta, beta),
                "failure_probability_mission": weibull_cdf(
                    mission_time_h, eta, beta
                ),
                "thermal_resistance_k_per_w": (
                    tmax_k - ambient_temperature_k
                ) / float(case["power_w"]),
            }
        )
    return pd.DataFrame(rows).sort_values("failure_probability_mission", ascending=False)


def sensitivity(
    cases: pd.DataFrame,
    activation_energies: tuple[float, ...] = (0.5, 0.7, 0.9),
    betas: tuple[float, ...] = (1.5, 2.0, 2.5),
) -> pd.DataFrame:
    rows = []
    for ea in activation_energies:
        for beta in betas:
            result = analyze_cases(
                cases,
                activation_energy_ev=ea,
                beta=beta,
            )
            rows.append(
                {
                    "activation_energy_ev": ea,
                    "weibull_beta": beta,
                    "max_temperature_k": float(result["max_temperature_k"].max()),
                    "worst_b10_h": float(result["b10_life_h"].min()),
                    "worst_failure_probability": float(
                        result["failure_probability_mission"].max()
                    ),
                }
            )
    return pd.DataFrame(rows)
