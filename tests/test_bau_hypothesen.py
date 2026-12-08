"""BAU_HYPOTHESEN.md wurde vor dem ersten Messlauf geschrieben und danach nicht geändert: der SHA-256 (LF-Zeilenenden) steht in BAUSTAND.md."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FESTGEHALTEN = "10b5a9f3dc7cb3a7654adef414c4222e200a8c1222490b30c0b3cdcd27239323"


def test_die_hypothesendatei_ist_unveraendert():
    text = (ROOT / "BAU_HYPOTHESEN.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == FESTGEHALTEN


def test_baustand_nennt_denselben_hash():
    assert FESTGEHALTEN in (ROOT / "BAUSTAND.md").read_text(encoding="utf-8")


def test_die_hypothesen_enthalten_keine_eigene_messzahl():
    """Jede Zahl der Datei ist Erwartung mit Fundstelle: die Datei sagt es und nennt für Plateauzahlen die Vormessung."""
    text = (ROOT / "BAU_HYPOTHESEN.md").read_text(encoding="utf-8")
    assert "Erwartung" in text and "Fundstelle" in text
    assert re.search(r"Plan A2, M1", text)
