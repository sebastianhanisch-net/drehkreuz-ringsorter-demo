"""Kopierte Kern-Dateien mit ihren Quellen abgleichen und die Prüfsummen festhalten (nur lokal; in der CI gibt es die Quellen nicht).

    python tools/kern_abgleich.py             vergleicht die Kopien mit den Quellen
    python tools/kern_abgleich.py --kopieren  kopiert neu und schreibt tests/kern_pruefsummen.json

Die Prüfsumme gilt für den Quelltext mit LF-Zeilenenden, damit sie unter Windows und Linux gleich ist."""

import hashlib
import json
import sys
from pathlib import Path

DEMO = Path(__file__).resolve().parent.parent
PROJEKTE = DEMO.parent
QUELLEN = {
    "rsr_takt.py": PROJEKTE / "terminalsimulation-planung" / "kern_simpy" / "ts_takt.py",
    "rsr_rng.py": PROJEKTE / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py",
    "tests/ref_hub_sim.py": PROJEKTE / "lagersimulation-planung" / "vormessung" / "v2" / "hub_sim.py",
    "tests/ref_v0_vorgaenger.py": PROJEKTE / "lagersimulation-planung" / "vormessung" / "v2" / "v0_vorgaenger.py",
    "tests/ref_handbeispiel_p1.py": PROJEKTE / "lagersimulation-planung" / "plaene" / "handbeispiele_P1.py",
}
SUMMEN = DEMO / "tests" / "kern_pruefsummen.json"


def text(pfad: Path) -> str:
    return pfad.read_bytes().decode("utf-8").replace("\r\n", "\n")


def summe(pfad: Path) -> str:
    return hashlib.sha256(text(pfad).encode("utf-8")).hexdigest()


def main() -> int:
    if "--kopieren" in sys.argv:
        for ziel, quelle in QUELLEN.items():
            (DEMO / ziel).write_bytes(text(quelle).encode("utf-8"))
        SUMMEN.write_bytes((json.dumps({z: summe(DEMO / z) for z in QUELLEN}, indent=1) + "\n").encode("utf-8"))
        print("kopiert: %d Dateien, Prüfsummen in %s" % (len(QUELLEN), SUMMEN.relative_to(DEMO)))
        return 0
    if not PROJEKTE.joinpath("terminalsimulation-planung").is_dir():
        print("Quellen gibt es hier nicht.")
        return 1
    fehler = 0
    for ziel, quelle in QUELLEN.items():
        gleich = summe(DEMO / ziel) == summe(quelle)
        fehler += not gleich
        print("%-32s %s" % (ziel, "gleich" if gleich else "VERSCHIEDEN"))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
