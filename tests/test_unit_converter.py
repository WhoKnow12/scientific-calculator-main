"""Tests for core/unit_converter.py (Member 5): factors, temperature and absolute zero."""
import itertools

import pytest

from core.exceptions import MathDomainError
from core.unit_converter import UnitConverter


@pytest.fixture
def conv():
    return UnitConverter()


def test_categories(conv):
    assert conv.categories == ["Length", "Mass", "Volume", "Area", "Speed", "Temperature"]


def test_temperature_units(conv):
    assert conv.units("Temperature") == ["°C", "°F", "K"]


@pytest.mark.parametrize("value, category, src, dst, expected", [
    (5, "Length", "in", "cm", 12.7),
    (1, "Length", "mi", "km", 1.609344),
    (1, "Mass", "lb", "kg", 0.45359237),
    (1, "Volume", "gal", "L", 3.785411784),
    (1, "Area", "acre", "m²", 4046.8564224),
    (100, "Speed", "km/h", "mph", 62.1371192237),
    (1, "Speed", "knot", "km/h", 1.852),
    (98.6, "Temperature", "°F", "°C", 37),
    (100, "Temperature", "°C", "°F", 212),
    (0, "Temperature", "K", "°C", -273.15),
    (-40, "Temperature", "°C", "°F", -40),
])
def test_known_values(conv, value, category, src, dst, expected):
    assert conv.convert(value, category, src, dst) == pytest.approx(expected)


@pytest.mark.parametrize("category", ["Length", "Mass", "Volume", "Area", "Speed", "Temperature"])
def test_every_pair_converts_there_and_back(conv, category):
    for src, dst in itertools.permutations(conv.units(category), 2):
        there = conv.convert(25.0, category, src, dst)
        assert conv.convert(there, category, dst, src) == pytest.approx(25.0)


def test_same_unit_is_unchanged(conv):
    assert conv.convert(7, "Mass", "kg", "kg") == 7


@pytest.mark.parametrize("value, unit", [(-1, "K"), (-274, "°C"), (-500, "°F")])
def test_below_absolute_zero(conv, value, unit):
    with pytest.raises(MathDomainError, match="absolute zero"):
        conv.convert(value, "Temperature", unit, "°C")
