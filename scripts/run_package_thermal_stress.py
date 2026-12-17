from __future__ import annotations

import time
from pathlib import Path

import jpype
import mph
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

CASES = [
    ("power_0p5", 0.5, 25.0),
    ("power_1p0", 1.0, 25.0),
    ("power_2p0", 2.0, 25.0),
    ("temp_25", 0.0, 25.0),
    ("temp_85", 0.0, 85.0),
    ("temp_125", 0.0, 125.0),
]


def build_model(client):
    """Build a 2D silicon/solder/FR4 package from scratch in COMSOL."""
    model = client.create()
    java = model.java
    java.component().create("comp1", True)
    component = java.component("comp1")
    component.geom().create("geom1", 2)
    geometry = component.geom("geom1")
    geometry.lengthUnit("mm")

    strings = jpype.JArray(jpype.JString)
    integer = jpype.JInt
    double = jpype.JDouble

    for tag, size, position in [
        ("r_substrate", ["20", "1"], ["0", "0"]),
        ("r_solder", ["10", "0.1"], ["5", "1"]),
        ("r_die", ["10", "0.5"], ["5", "1.1"]),
    ]:
        geometry.create(tag, "Rectangle")
        geometry.feature(tag).set("size", strings(size))
        geometry.feature(tag).set("pos", strings(position))
    geometry.run()

    def box(name, entity_dim, xmin, xmax, ymin, ymax):
        selection = component.selection().create(name, "Box")
        selection.set("entitydim", integer(entity_dim))
        for key, value in [
            ("xmin", xmin),
            ("xmax", xmax),
            ("ymin", ymin),
            ("ymax", ymax),
        ]:
            selection.set(key, double(value))
        selection.set("condition", "inside")

    box("sel_die", 2, 4.9, 15.1, 1.05, 1.65)
    box("sel_solder", 2, 4.9, 15.1, 0.98, 1.12)
    box("sel_substrate", 2, -1, 21, -1, 1.005)
    box("sel_bottom", 1, -0.1, 20.1, -0.05, 0.05)
    box("sel_top", 1, 4.9, 15.1, 1.55, 1.65)
    box("sel_left", 1, -0.05, 0.05, -0.1, 1.7)

    component.physics().create("ht", "HeatTransfer", "geom1")
    component.physics().create("solid", "SolidMechanics", "geom1")
    component.multiphysics().create("te1", "ThermalExpansion", 2)
    component.multiphysics("te1").set("Heat_physics", "ht")
    component.multiphysics("te1").set("Solid_physics", "solid")
    component.multiphysics("te1").selection().all()
    component.physics("ht").prop("PhysicalModelProperty").set("dz", "20[mm]")

    java.param().set("P0", "0[W]")
    java.param().set("T_amb", "293.15[K]")
    java.param().set("h_conv", "10[W/(m^2*K)]")

    materials = [
        (
            "mat_si",
            "130[W/(m*K)]",
            "2329[kg/m^3]",
            "700[J/(kg*K)]",
            "130[GPa]",
            "0.28",
            "2.6e-6[1/K]",
            "sel_die",
        ),
        (
            "mat_solder",
            "50[W/(m*K)]",
            "7400[kg/m^3]",
            "230[J/(kg*K)]",
            "45[GPa]",
            "0.35",
            "22e-6[1/K]",
            "sel_solder",
        ),
        (
            "mat_fr4",
            "0.3[W/(m*K)]",
            "1900[kg/m^3]",
            "1369[J/(kg*K)]",
            "22[GPa]",
            "0.15",
            "18e-6[1/K]",
            "sel_substrate",
        ),
    ]
    for tag, conductivity, density, capacity, modulus, poisson, alpha, selection in materials:
        material = component.material().create(tag, "Common")
        material.selection().named(selection)
        default = material.propertyGroup("def")
        default.set("thermalconductivity", conductivity)
        default.set("density", density)
        default.set("heatcapacity", capacity)
        default.set("thermalexpansioncoefficient", alpha)
        elastic = material.propertyGroup().create(
            "Enu", "Enu", "Young's modulus and Poisson's ratio"
        )
        elastic.set("E", modulus)
        elastic.set("nu", poisson)

    source = component.physics("ht").feature().create("hs1", "HeatSource", 2)
    source.selection().named("sel_die")
    source.set("heatSourceType", "HeatRate")
    source.set("P0", "P0")
    temperature = component.physics("ht").feature().create(
        "temp1", "TemperatureBoundary", 1
    )
    temperature.selection().named("sel_bottom")
    temperature.set("T0", "T_amb")
    flux = component.physics("ht").feature().create(
        "hf1", "HeatFluxBoundary", 1
    )
    flux.selection().named("sel_top")
    flux.set("HeatFluxType", "ConvectiveHeatFlux")
    flux.set("h", "h_conv")
    flux.set("Text", "T_amb")

    roller = component.physics("solid").feature().create("roll1", "Roller", 1)
    roller.selection().named("sel_bottom")
    symmetry = component.physics("solid").feature().create(
        "sym1", "SymmetrySolid", 1
    )
    symmetry.selection().named("sel_left")

    component.mesh().create("mesh1")
    component.mesh("mesh1").run()
    java.study().create("std1")
    java.study("std1").create("stat", "Stationary")
    return model


def main() -> None:
    client = mph.Client()
    rows = []
    try:
        model = build_model(client)
        for name, power, ambient_c in CASES:
            model.parameter("P0", f"{power:.4f}[W]")
            model.parameter("T_amb", f"{ambient_c + 273.15:.2f}[K]")
            start = time.time()
            model.solve()
            temperature = np.asarray(model.evaluate("comp1.T", unit="K"))
            stress = np.asarray(model.evaluate("solid.mises"))
            rows.append(
                {
                    "case": name,
                    "power_w": power,
                    "ambient_c": ambient_c,
                    "max_temperature_k": float(temperature.max()),
                    "max_temperature_c": float(temperature.max() - 273.15),
                    "max_von_mises_pa": float(stress.max()),
                    "max_von_mises_mpa": float(stress.max() / 1e6),
                    "solve_seconds": round(time.time() - start, 2),
                }
            )
            print(rows[-1], flush=True)
    finally:
        client.clear()

    output = ROOT / "results" / "package_thermal_stress.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False)
    print("saved", output)


if __name__ == "__main__":
    main()
