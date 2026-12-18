"""Tests for the Remeha Modbus integration translations."""

import json
from pathlib import Path

from remeha_modbus.registers import ALL_REGISTERS, get_zone_registers

TRANSLATION_DIR = (
    Path(__file__).parent.parent
    / "custom_components"
    / "remeha_modbus"
    / "translations"
)


def _key_paths(value, prefix=()):
    if not isinstance(value, dict):
        return set()
    paths = set()
    for key, item in value.items():
        path = (*prefix, key)
        paths.add(path)
        paths.update(_key_paths(item, path))
    return paths


def test_translations_have_same_keys():
    """Test that German and English translations contain the same keys."""
    de = json.loads((TRANSLATION_DIR / "de.json").read_text(encoding="utf-8"))
    en = json.loads((TRANSLATION_DIR / "en.json").read_text(encoding="utf-8"))
    assert _key_paths(de) == _key_paths(en)


def test_translations_cover_all_register_names():
    """Test that every sensor generated from the library has a translation."""
    names = {reg.name for reg in ALL_REGISTERS}
    names |= {
        reg.name.removeprefix("zone1_") for reg in get_zone_registers(1)
    }
    for language in ("de", "en"):
        data = json.loads(
            (TRANSLATION_DIR / f"{language}.json").read_text(encoding="utf-8")
        )
        assert names <= set(data["entity"]["sensor"])
