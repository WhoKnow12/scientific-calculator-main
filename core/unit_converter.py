"""Metric <-> US customary ("freedom units") conversion logic (Member 5). No PyQt imports."""
from core.exceptions import MathDomainError

# Category -> {unit label: size of that unit in the category's base unit}.
# Converting is then just "multiply into the base unit, divide out of it".
# (bases: metre, kilogram, litre, square metre, metre per second)
_FACTORS = {
    "Length": {
        "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,                 # metric
        "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,        # US customary
    },
    "Mass": {
        "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,                  # metric
        "oz": 0.028349523125, "lb": 0.45359237, "US ton": 907.18474,     # US customary
    },
    "Volume": {
        "mL": 0.001, "L": 1.0, "m³": 1000.0,                             # metric
        "fl oz": 0.0295735295625, "cup": 0.2365882365, "pt": 0.473176473,
        "qt": 0.946352946, "gal": 3.785411784,                           # US customary
    },
    "Area": {
        "cm²": 1e-4, "m²": 1.0, "ha": 10000.0, "km²": 1e6,               # metric
        "in²": 0.00064516, "ft²": 0.09290304, "yd²": 0.83612736,
        "acre": 4046.8564224, "mi²": 2589988.110336,                     # US customary
    },
    "Speed": {
        "m/s": 1.0, "km/h": 1 / 3.6,                                     # metric
        "ft/s": 0.3048, "mph": 0.44704, "knot": 1852 / 3600,             # US / nautical
    },
}
# Temperature is special: its scales have different zero points, so a factor is not enough.
TEMPERATURE = "Temperature"
_TEMPERATURE_UNITS = ("°C", "°F", "K")
_ABSOLUTE_ZERO_C = -273.15


class UnitConverter:
    """Converts a number between two units of the same category."""

    @property
    def categories(self):
        """Category names in the order they should be shown."""
        return list(_FACTORS) + [TEMPERATURE]

    def units(self, category):
        """Unit labels of a category (metric units first, then US customary)."""
        return list(_TEMPERATURE_UNITS if category == TEMPERATURE else _FACTORS[category])

    def convert(self, value, category, from_unit, to_unit):
        """Return ``value`` expressed in ``to_unit`` (both units belong to ``category``)."""
        if category == TEMPERATURE:
            return self._convert_temperature(value, from_unit, to_unit)
        factors = _FACTORS[category]
        return value * factors[from_unit] / factors[to_unit]   # via the base unit

    @staticmethod
    def _convert_temperature(value, from_unit, to_unit):
        """Temperatures have offsets, so go through Celsius."""
        # Step 1: whatever came in -> Celsius.
        celsius = {"°C": value, "K": value + _ABSOLUTE_ZERO_C,
                   "°F": (value - 32) * 5 / 9}[from_unit]
        # Nothing can be colder than absolute zero (a tiny tolerance absorbs rounding).
        if celsius < _ABSOLUTE_ZERO_C - 1e-9:
            raise MathDomainError("Temperature is below absolute zero")
        # Step 2: Celsius -> the requested unit.
        return {"°C": celsius, "K": celsius - _ABSOLUTE_ZERO_C,
                "°F": celsius * 9 / 5 + 32}[to_unit]
