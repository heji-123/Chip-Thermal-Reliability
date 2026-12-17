from __future__ import annotations

import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chip_reliability.reliability import (
    arrhenius_factor,
    weibull_b10,
    weibull_cdf,
)


def test_arrhenius_reference_is_one():
    assert math.isclose(arrhenius_factor(358.15), 1.0, rel_tol=1e-12)


def test_arrhenius_hotter_shortens_life():
    assert arrhenius_factor(373.15) > 1.0


def test_weibull_b10_and_cdf():
    b10 = weibull_b10(10000, 2.0)
    assert 0 < b10 < 10000
    assert math.isclose(weibull_cdf(b10, 10000, 2.0), 0.1, rel_tol=1e-12)
