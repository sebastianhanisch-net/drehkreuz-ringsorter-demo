"""Der kopierte Kern und die eingefrorenen Referenzen sind unverändert: Prüfsummen (SHA-256 des Quelltexts mit LF-Zeilenenden, Abgleich: tools/kern_abgleich.py).
Fehlt die Quelle (Linux-CI, anderer Rechner), überspringt sich nur der Vergleich mit ihr; die gespeicherte Summe wird immer geprüft."""

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SUMMEN = json.loads((ROOT / "tests" / "kern_pruefsummen.json").read_text(encoding="utf-8"))
QUELLEN = {
    "rsr_takt.py": ("terminalsimulation-planung", "kern_simpy", "ts_takt.py"),
    "rsr_rng.py": ("sebastianhanisch-website", "tools", "templates", "rng_splitmix64_exact.py"),
    "tests/ref_hub_sim.py": ("lagersimulation-planung", "vormessung", "v2", "hub_sim.py"),
    "tests/ref_v0_vorgaenger.py": ("lagersimulation-planung", "vormessung", "v2", "v0_vorgaenger.py"),
    "tests/ref_handbeispiel_p1.py": ("lagersimulation-planung", "plaene", "handbeispiele_P1.py"),
}


def _summe(pfad):
    text = pfad.read_bytes().decode("utf-8").replace("\r\n", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_die_summen_nennen_genau_die_kopierten_dateien():
    assert set(SUMMEN) == set(QUELLEN)


@pytest.mark.parametrize("name", sorted(SUMMEN))
def test_kopierte_datei_ist_unveraendert(name):
    assert _summe(ROOT / name) == SUMMEN[name]


def test_der_takt_ist_der_des_containerterminals():
    """Die Summe des Takts ist die in der Vormessung V2 (K2) und im Plan genannte: 5499315e…8b6d44."""
    assert SUMMEN["rsr_takt.py"].startswith("5499315e") and SUMMEN["rsr_takt.py"].endswith("8b6d44")


@pytest.mark.parametrize("name", sorted(QUELLEN))
def test_kopie_gleicht_der_quelle(name):
    quelle = ROOT.parent.joinpath(*QUELLEN[name])
    if not quelle.is_file():
        pytest.skip("Quelle %s gibt es hier nicht" % "/".join(QUELLEN[name]))
    assert _summe(ROOT / name) == _summe(quelle)
