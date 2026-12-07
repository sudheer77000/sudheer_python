# =============================================================================
# agents/math_helper/tools.py
# =============================================================================
# The REAL code behind each skill. These are plain Python functions.
# Gemini reads each function's name, arguments and docstring, then DECIDES
# which one to call for the user's question.
#
#   Skill "calculator"      -> calculate()
#   Skill "unit_converter"  -> convert_units()
# =============================================================================


def calculate(a: float, b: float, operation: str) -> dict:
    """Does basic arithmetic on two numbers.

    Args:
        a: The first number.
        b: The second number.
        operation: One of "add", "subtract", "multiply", "divide", "power".

    Returns:
        A dict with "status" ("success" or "error") and "result" or "error_message".
    """
    op = operation.strip().lower()
    if op == "add":
        result = a + b
    elif op == "subtract":
        result = a - b
    elif op == "multiply":
        result = a * b
    elif op == "divide":
        if b == 0:
            return {"status": "error", "error_message": "Cannot divide by zero."}
        result = a / b
    elif op == "power":
        result = a ** b
    else:
        return {"status": "error", "error_message": f"Unknown operation '{operation}'."}

    return {"status": "success", "result": round(result, 6)}


# Every supported conversion: (from_unit, to_unit) -> formula
_CONVERSIONS = {
    ("km", "miles"): lambda v: v * 0.621371,
    ("miles", "km"): lambda v: v / 0.621371,
    ("m", "ft"):     lambda v: v * 3.28084,
    ("ft", "m"):     lambda v: v / 3.28084,
    ("kg", "lb"):    lambda v: v * 2.20462,
    ("lb", "kg"):    lambda v: v / 2.20462,
    ("c", "f"):      lambda v: v * 9 / 5 + 32,
    ("f", "c"):      lambda v: (v - 32) * 5 / 9,
}

# Friendly names the model might use -> our short codes
_ALIASES = {
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "mile": "miles", "mi": "miles",
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "foot": "ft", "feet": "ft",
    "kilogram": "kg", "kilograms": "kg", "kgs": "kg",
    "pound": "lb", "pounds": "lb", "lbs": "lb",
    "celsius": "c", "°c": "c", "fahrenheit": "f", "°f": "f",
}


def convert_units(value: float, from_unit: str, to_unit: str) -> dict:
    """Converts a value between units of length, weight or temperature.

    Supported pairs: km <-> miles, m <-> ft, kg <-> lb, c <-> f (Celsius/Fahrenheit).

    Args:
        value: The number to convert.
        from_unit: The unit to convert from, e.g. "km", "kg", "c".
        to_unit: The unit to convert to, e.g. "miles", "lb", "f".

    Returns:
        A dict with "status" ("success" or "error") and "result" or "error_message".
    """
    src = _ALIASES.get(from_unit.strip().lower(), from_unit.strip().lower())
    dst = _ALIASES.get(to_unit.strip().lower(), to_unit.strip().lower())

    formula = _CONVERSIONS.get((src, dst))
    if formula is None:
        supported = ", ".join(f"{a}->{b}" for a, b in _CONVERSIONS)
        return {"status": "error",
                "error_message": f"Cannot convert {from_unit} to {to_unit}. Supported: {supported}"}

    return {"status": "success", "result": round(formula(value), 4), "unit": dst}
