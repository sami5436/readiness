"""Rewrite a part name in a standard form, so different spellings compare as equal."""

import re

# Abbreviations that contain a slash, replaced before punctuation is removed.
SLASH_TERMS = {
    "A/C": "AIR CONDITIONING",
    "A/I": "ANTI ICE",
    "A/S": "ANTI SKID",
    "L/G": "LANDING GEAR",
    "S/O": "SHUTOFF",
    "W/S": "WINDSHIELD",
}

# Standard aviation maintenance abbreviations.
ABBREVIATIONS = {
    "ACT": "ACTUATOR",
    "ACTR": "ACTUATOR",
    "ANTISKID": "ANTI SKID",
    "AUX": "AUXILIARY",
    "BATT": "BATTERY",
    "BRK": "BRAKE",
    "COMP": "COMPUTER",
    "COND": "CONDITIONING",
    "CTRL": "CONTROL",
    "DET": "DETECTOR",
    "ELEC": "ELECTRONICS",
    "ELEV": "ELEVATOR",
    "EMER": "EMERGENCY",
    "EMERG": "EMERGENCY",
    "ENG": "ENGINE",
    "EXT": "EXTINGUISHER",
    "FILT": "FILTER",
    "FLOORBEAM": "FLOOR BEAM",
    "FUSE": "FUSELAGE",
    "GEN": "GENERATOR",
    "HYD": "HYDRAULIC",
    "INTEG": "INTEGRATED",
    "LDG": "LANDING",
    "LT": "LIGHT",
    "MLG": "MAIN GEAR",
    "O2": "OXYGEN",
    "OXY": "OXYGEN",
    "PAX": "PASSENGER",
    "PMP": "PUMP",
    "PRESS": "PRESSURE",
    "PROX": "PROXIMITY",
    "PWR": "POWER",
    "QTY": "QUANTITY",
    "RECIRC": "RECIRCULATION",
    "REF": "REFERENCE",
    "REG": "REGULATOR",
    "STAB": "STABILIZER",
    "VLV": "VALVE",
    "WX": "WEATHER",
    "XCVR": "TRANSCEIVER",
    "XMTR": "TRANSMITTER",
}

# Words that describe a position or say nothing about which part it is.
IGNORED_WORDS = {"ASSEMBLY", "ASSY", "UNIT", "LH", "RH", "LEFT", "RIGHT", "NO"}


def meaningful_words(text: str) -> list[str]:
    """Return the name's words, spelled out, without the ones that do not identify a part."""
    text = text.upper()
    for term, meaning in SLASH_TERMS.items():
        text = text.replace(term, meaning)
    words = re.findall(r"[A-Z0-9]+", text)
    spelled_out = " ".join(ABBREVIATIONS.get(word, word) for word in words).split()
    return [word for word in spelled_out if word not in IGNORED_WORDS and not word.isdigit()]


def normalize_part_name(text: str) -> str:
    """Return the meaningful words in alphabetical order, so word order is irrelevant.

    "PUMP, HYD" and "RH hyd pmp assy" both become "HYDRAULIC PUMP".
    """
    return " ".join(sorted(meaningful_words(text)))
