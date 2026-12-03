"""Convert physical key positions, without translation or spelling correction."""

from collections.abc import Mapping
import re


# Unshifted Windows Persian. The running app reads the complete mapping,
# including Shift and Standard Persian, from Windows instead.
EN_TO_FA = dict(zip(
    "qwertyuiop[]asdfghjkl;'zxcvbnm,./\\`",
    "ضصثقفغعهخحجچشسیبلاتنمکگظطزرذدئو./پ÷",
))


def reverse_mapping(mapping: Mapping[str, str]) -> dict[str, str]:
    reverse = {}
    for source, destination in mapping.items():
        # Prefer unshifted keys. Do not collapse an ordinary word like ریال
        # into a single key just because Windows also provides a ligature.
        if len(destination) == 1:
            reverse.setdefault(destination, source)
    for variant, canonical in (("ي", "ی"), ("ك", "ک")):
        if canonical in reverse:
            reverse[variant] = reverse[canonical]
    return reverse


FA_TO_EN = reverse_mapping(EN_TO_FA)


def convert_text(text: str, mapping: Mapping[str, str] | None = None) -> str:
    """Infer each word's direction, preserving whitespace and unknown characters.

    Within a word, the dominant recognized script wins and ties use its first
    recognized letter. Uppercase keys represent Shift, as on Windows.
    """
    forward = EN_TO_FA if mapping is None else mapping
    backward = reverse_mapping(forward)
    return re.sub(r"\S+", lambda match: convert_word(match.group(), forward, backward), text)


def convert_word(text: str, forward: Mapping[str, str], backward: Mapping[str, str]) -> str:
    # MCP is a known acronym. Persian input cannot otherwise recover letter case.
    if re.fullmatch(r"\W*MCP\W*", text):
        return text
    evidence = []
    for char in text:
        if char.isalpha():
            if char in forward and char not in backward:
                evidence.append(1)
            elif char in backward and char not in forward:
                evidence.append(-1)
    if not evidence:
        for char in text:
            if char in forward and char not in backward:
                evidence.append(1)
            elif char in backward and char not in forward:
                evidence.append(-1)
    if not evidence:
        return text
    score = sum(evidence)
    direction = score if score else evidence[0]
    table = forward if direction > 0 else backward
    converted = "".join(table.get(char, char) for char in text)
    return re.sub(r"\bmcp\b", "MCP", converted)
