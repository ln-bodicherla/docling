# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

"""Plain-text rendering of the siunitx number, unit and quantity macros."""

from __future__ import annotations

import re
from typing import Any

# Argument specs of the siunitx commands, as pylatexenc reads them.
SIUNITX_MACRO_SPECS: dict[str, str] = {
    "num": "[{",
    "numlist": "[{",
    "numrange": "[{{",
    "numproduct": "[{",
    "ang": "[{",
    "unit": "[{",
    "si": "[{",
    "qty": "[{{",
    "SI": "[{[{",
    "qtylist": "[{{",
    "SIlist": "[{{",
    "qtyrange": "[{{{",
    "SIrange": "[{{{",
    "qtyproduct": "[{{",
    "tablenum": "[{",
}

MACROS_SIUNITX: frozenset[str] = frozenset(SIUNITX_MACRO_SPECS)

_PREFIXES: dict[str, str] = {
    "quecto": "q",
    "ronto": "r",
    "yocto": "y",
    "zepto": "z",
    "atto": "a",
    "femto": "f",
    "pico": "p",
    "nano": "n",
    "micro": "\u00b5",
    "milli": "m",
    "centi": "c",
    "deci": "d",
    "deca": "da",
    "deka": "da",
    "hecto": "h",
    "kilo": "k",
    "mega": "M",
    "giga": "G",
    "tera": "T",
    "peta": "P",
    "exa": "E",
    "zetta": "Z",
    "yotta": "Y",
    "ronna": "R",
    "quetta": "Q",
    "kibi": "Ki",
    "mebi": "Mi",
    "gibi": "Gi",
    "tebi": "Ti",
}

_UNITS: dict[str, str] = {
    "ampere": "A",
    "candela": "cd",
    "kelvin": "K",
    "kilogram": "kg",
    "gram": "g",
    "metre": "m",
    "meter": "m",
    "mole": "mol",
    "second": "s",
    "becquerel": "Bq",
    "degreeCelsius": "\u00b0C",
    "coulomb": "C",
    "farad": "F",
    "gray": "Gy",
    "hertz": "Hz",
    "henry": "H",
    "joule": "J",
    "katal": "kat",
    "lumen": "lm",
    "lux": "lx",
    "newton": "N",
    "ohm": "\u03a9",
    "pascal": "Pa",
    "radian": "rad",
    "siemens": "S",
    "sievert": "Sv",
    "steradian": "sr",
    "tesla": "T",
    "volt": "V",
    "watt": "W",
    "weber": "Wb",
    "astronomicalunit": "au",
    "bel": "B",
    "dalton": "Da",
    "day": "d",
    "decibel": "dB",
    "degree": "\u00b0",
    "electronvolt": "eV",
    "hectare": "ha",
    "hour": "h",
    "litre": "L",
    "liter": "L",
    "arcminute": "\u2032",
    "minute": "min",
    "arcsecond": "\u2033",
    "neper": "Np",
    "tonne": "t",
    "angstrom": "\u00c5",
    "bar": "bar",
    "barn": "b",
    "bohr": "a\u2080",
    "hartree": "E\u2095",
    "knot": "kn",
    "mmHg": "mmHg",
    "nauticalmile": "M",
    "percent": "%",
    "byte": "B",
    "bit": "bit",
}

_SUPERSCRIPTS = str.maketrans(
    "0123456789-+",
    "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b\u207a",
)

_UNIT_TOKEN = re.compile(r"\\([A-Za-z]+)\s*(?:\{([^{}]*)\})?|([^\\]+)")


def _superscript(power: str) -> str:
    power = power.strip()
    if re.fullmatch(r"[-+]?\d+", power):
        return power.translate(_SUPERSCRIPTS)
    return f"^{power}"


def _literal_unit(text: str) -> str:
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"\^\s*([-+]?\d+)", lambda m: _superscript(m.group(1)), text)
    text = text.replace("~", " ").replace(".", " ")
    return re.sub(r"\s+", " ", text).strip()


def unit_to_text(latex: str) -> str:
    """Render a siunitx unit, written with macros or as literal text."""
    if "\\" not in latex:
        return _literal_unit(latex)

    units: list[str] = []
    prefix = ""
    pending_power = ""
    inverse = False
    for match in _UNIT_TOKEN.finditer(latex):
        name, group, literal = match.groups()
        if literal is not None:
            literal = _literal_unit(literal)
            if literal:
                units.append(literal)
            continue
        if name in _PREFIXES:
            prefix += _PREFIXES[name]
        elif name in _UNITS:
            power = pending_power
            if inverse:
                power = f"-{power or '1'}"
            units.append(prefix + _UNITS[name] + (_superscript(power) if power else ""))
            prefix = ""
            pending_power = ""
            inverse = False
        elif name == "per":
            inverse = True
        elif name == "square":
            pending_power = "2"
        elif name == "cubic":
            pending_power = "3"
        elif name == "raiseto" and group is not None:
            pending_power = group
        elif name in ("squared", "cubed", "tothe") and units:
            power = {"squared": "2", "cubed": "3"}.get(name, group or "")
            if power:
                last = units[-1]
                if last and last[-1] in "\u207b\u00b9":
                    # \per\second\squared: the inverse applies to the whole power.
                    last = last.rstrip("\u207b\u00b9")
                    power = f"-{power}"
                units[-1] = last + _superscript(power)
    return " ".join(units)


def number_to_text(latex: str) -> str:
    """Render a siunitx number: an exponent becomes a power of ten."""
    text = latex.replace("{", "").replace("}", "").replace("+-", "\u00b1")
    text = re.sub(r"\s+", "", text)
    match = re.fullmatch(
        r"([-+\u00b1]?[\d.,]*(?:\u00b1[\d.,]+)?)[eEdD]([-+]?\d+)", text
    )
    if match:
        mantissa, exponent = match.groups()
        power = "10" + _superscript(exponent.lstrip("+"))
        return f"{mantissa} \u00d7 {power}" if mantissa else power
    return text


def _join_list(items: list[str]) -> str:
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _quantity(number: str, unit: str) -> str:
    number_text = number_to_text(number)
    unit_text = unit_to_text(unit)
    if not unit_text:
        return number_text
    if unit_text[0] in "\u00b0\u2032\u2033%" and not unit_text.startswith("\u00b0C"):
        return number_text + unit_text
    return f"{number_text} {unit_text}"


def _angle(latex: str) -> str:
    parts = [p.strip() for p in latex.split(";")]
    marks = ["\u00b0", "\u2032", "\u2033"]
    return "".join(
        number_to_text(part) + mark for part, mark in zip(parts, marks) if part
    )


def siunitx_to_text(name: str, args: list[Any]) -> str:
    """Return the text of a siunitx macro from its mandatory arguments.

    ``args`` holds the verbatim LaTeX of each mandatory argument, in order.
    """
    if name in ("num", "tablenum"):
        return number_to_text(args[0])
    if name == "numproduct":
        return " \u00d7 ".join(number_to_text(n) for n in args[0].split("x"))
    if name == "numlist":
        return _join_list([number_to_text(n) for n in args[0].split(";")])
    if name == "numrange":
        return f"{number_to_text(args[0])} to {number_to_text(args[1])}"
    if name == "ang":
        return _angle(args[0])
    if name in ("unit", "si"):
        return unit_to_text(args[0])
    if name in ("qty", "SI"):
        return _quantity(args[0], args[1])
    if name in ("qtylist", "SIlist"):
        return _join_list([_quantity(n, args[1]) for n in args[0].split(";")])
    if name in ("qtyrange", "SIrange"):
        return f"{_quantity(args[0], args[2])} to {_quantity(args[1], args[2])}"
    if name == "qtyproduct":
        numbers = " \u00d7 ".join(number_to_text(n) for n in args[0].split("x"))
        return f"{numbers} {unit_to_text(args[1])}".strip()
    return ""


def siunitx_node_to_text(node: Any) -> str | None:
    """Return the text of a parsed siunitx macro node, or ``None`` if it is not one."""
    if node.macroname not in MACROS_SIUNITX or node.nodeargd is None:
        return None
    spec = SIUNITX_MACRO_SPECS[node.macroname]
    mandatory: list[str] = []
    for kind, arg in zip(spec, node.nodeargd.argnlist):
        if kind != "{":
            continue
        if arg is None:
            return None
        verbatim = arg.latex_verbatim()
        if verbatim.startswith("{") and verbatim.endswith("}"):
            verbatim = verbatim[1:-1]
        mandatory.append(verbatim)
    return siunitx_to_text(node.macroname, mandatory)
