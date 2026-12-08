"""Vorgerechnete Messungen (data/*.json, erzeugt von tools/rsr_make_*.py; BAUSTAND.md „Vormessung gegen Bau“).

Geprüft wird: Struktur und Zufalls-Seeds je Datei (Block laut BAUSTAND.md), keine Zeitstempel, ein Neu-Rechnen einer Stichprobe der Läufe (die ersten Zufalls-Seeds ausgewählter Zellen,
Ganzzahl für Ganzzahl), die Auswertung aus den gespeicherten Zellen neu gebildet, kein Nullspalten-Fehler (jede Variante läuft wirklich: Durchsatz, Verpasser, Warteanteile ungleich 0, wo
sie es sein müssen) und Gleichheit überlappender Zellen zwischen den Dateien. Das vollständige Neu-Rechnen steht in `tools/rsr_make_*.py --check` (Teilung im Kopf jedes Werkzeugs)."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import rsr_constants as C  # noqa: E402
import rsr_evaluation as V  # noqa: E402
import rsr_make_hysterese as MH  # noqa: E402
import rsr_make_kurve as MK  # noqa: E402
import rsr_make_lib as ML  # noqa: E402
import rsr_make_nachpruefen as MN  # noqa: E402
import rsr_make_raeumer as MR  # noqa: E402
import rsr_make_ring as MRI  # noqa: E402
import rsr_make_warten as MW  # noqa: E402

DATA = ROOT / "data"
WERKZEUGE = {
    "kurve": (MK, MK.zellen_liste, ML.rechne_offen), "ring": (MRI, MRI.zellen_liste, ML.rechne_offen), "hysterese": (MH, MH.zellen_liste, ML.rechne_offen),
    "raeumer": (MR, MR.zellen_liste, ML.rechne_offen), "warten": (MW, MW.zellen_liste, ML.rechne_offen), "nachpruefen": (MN, MN.zellen_liste, MN.rechne),
}
D = {name: json.loads((DATA / f"{name}.json").read_text(encoding="utf-8")) for name in WERKZEUGE}


def norm(obj):
    return json.loads(ML.dumps(ML.bereinige(obj)))


def beschreibung(z):
    return {k: v for k, v in z.items() if k != "ergebnis"}


# ------------------------------------------------------------------------------------------------------------------------------------ Struktur, Seeds, Format
@pytest.mark.parametrize("name", sorted(WERKZEUGE))
def test_zellen_sind_genau_die_des_werkzeugs(name):
    _, zellen_liste, _ = WERKZEUGE[name]
    soll = [norm(z) for z in zellen_liste()]
    ist = [beschreibung(z) for z in D[name]["zellen"]]
    assert ist == soll
    assert D[name]["kopf"]["zellen"] == len(soll) and D[name]["kopf"]["version"] == ML.VERSION


@pytest.mark.parametrize("name", sorted(WERKZEUGE))
def test_die_dateien_sind_deterministisch_und_ohne_zeitangaben(name):
    roh = (DATA / f"{name}.json").read_bytes()
    assert b"\r" not in roh and roh.endswith(b"\n")
    text = roh.decode("utf-8")
    assert not re.search(r"\d{4}-\d{2}-\d{2}", text)
    for verboten in ("sekunden", "zeitstempel", "datum", "uhrzeit"):
        assert verboten not in text.lower().replace("zeitstempel je", "")
    # Neu schreiben aus den gelesenen Zahlen ergibt dieselben Bytes
    d = D[name]
    ML.schreibe(DATA / f"_{name}_probe.json", d["kopf"], d["zellen"], d["auswertung"])
    try:
        assert (DATA / f"_{name}_probe.json").read_bytes() == roh
    finally:
        (DATA / f"_{name}_probe.json").unlink()


def test_zufalls_seeds_je_datei_liegen_in_den_dokumentierten_bloecken():
    seeds = lambda z: set(range(z["seeds"][0], z["seeds"][1] + 1))     # noqa: E731
    erlaubt = {"kurve": set(C.SEEDS_RASTER), "ring": set(C.SEEDS_BESTAETIGUNG) | set(C.SEEDS_RASTER), "hysterese": set(C.SEEDS_HYSTERESE), "warten": set(C.SEEDS_WARTEN),
               "raeumer": set(C.SEEDS_RASTER) | set(C.SEEDS_BESTAETIGUNG[:8])}
    for name, frei in erlaubt.items():
        for z in D[name]["zellen"]:
            assert seeds(z) <= frei, (name, z["seeds"])
            assert len(z["ergebnis"]["fenster"]) == len(seeds(z))
    # innerhalb von E1 und E2 gibt es keine Überschneidung zwischen den Blöcken Raster, Warten, Bestätigung, Hysterese
    bloecke = [set(C.SEEDS_RASTER), set(C.SEEDS_WARTEN), set(C.SEEDS_BESTAETIGUNG), set(C.SEEDS_HYSTERESE)]
    for i in range(4):
        for j in range(i + 1, 4):
            assert not bloecke[i] & bloecke[j]
    assert all(12400 <= s <= 12499 for b in bloecke for s in b)


def test_nachpruefen_eigene_seeds_je_fall_gemeinsame_seeds_in_allen_faellen():
    zs = D["nachpruefen"]["zellen"]
    eigene = [z for z in zs if z["gruppe"] == "eigene"]
    gem = [z for z in zs if z["gruppe"] == "gemeinsam"]
    assert len(eigene) == len(gem) == 13 and all(z["n"] == 200 for z in eigene) and all(z["n"] == 40 for z in gem)
    mengen = [set(range(z["seed0"], z["seed0"] + z["n"])) for z in eigene]
    assert sum(len(m) for m in mengen) == len(set().union(*mengen)) == 2600                 # kein Zufalls-Seed in zwei Fällen
    assert mengen[0] == set(range(130000, 130200)) and mengen[12] == set(range(132400, 132600))
    assert all(z["seed0"] == ML.SEED_GEMEINSAM for z in gem)                                # dieselben 40 Zufalls-Seeds in allen Fällen
    assert not set(range(ML.SEED_GEMEINSAM, ML.SEED_GEMEINSAM + 40)) & set().union(*mengen)


# ------------------------------------------------------------------------------------------------------------------------------------ Neu-Rechnen einer Stichprobe
def _vorn(z, n=3):
    """Dieselbe Zelle mit den ersten n Zufalls-Seeds."""
    k = dict(beschreibung(z))
    if k["typ"] == "offen":
        k["seeds"] = [k["seeds"][0], k["seeds"][0] + n - 1]
    else:
        k["n"] = n
    return k


def _zelle(name, **kw):
    for z in D[name]["zellen"]:
        if all(z.get(k) == v for k, v in kw.items()):
            return z
    raise AssertionError((name, kw))


STICHPROBE = [
    ("kurve", dict(L=60, q=2, s=0.0, rho=1.2, start="leer")), ("kurve", dict(L=60, q=1, s=0.0, rho=1.1, start="voll")), ("kurve", dict(L=60, q=4, s=0.5, rho=1.3, start="leer")),
    ("kurve", dict(L=60, q=C.UNENDLICH, s=0.0, rho=1.3, start="leer")),
    ("kurve", dict(L=60, q=3, s=0.0, rho=1.0, start="leer")),
    ("ring", dict(L=480, q=4, rho=1.3)), ("ring", dict(L=30, q=2, rho=1.1)), ("hysterese", dict(L=240, q=4, rho=0.975, start="voll")), ("hysterese", dict(L=60, q=1, rho=0.5, start="leer")),
    ("raeumer", dict(L=60, art="det", r=12, q=2, rho=1.3)), ("raeumer", dict(L=60, art="geo", r=48, q=1, rho=1.0)), ("raeumer", dict(L=240, art="geo", r=12, q=4, rho=1.2)),
    ("warten", dict(L=30, q=2)), ("warten", dict(L=240, q=1)),
]


@pytest.mark.parametrize("name,kw", STICHPROBE, ids=[f"{n}-{'-'.join(str(v) for v in kw.values())}" for n, kw in STICHPROBE])
def test_stichprobe_neu_gerechnet_bitgleich(name, kw):
    z = _zelle(name, **kw)
    _, _, rechne = WERKZEUGE[name]
    neu = norm(rechne(_vorn(z)))
    for schluessel, werte in neu.items():
        assert werte == z["ergebnis"][schluessel][:len(werte)], (name, kw, schluessel)


@pytest.mark.parametrize("fall,gruppe", [(0, "eigene"), (0, "gemeinsam"), (5, "eigene"), (12, "gemeinsam")])
def test_stichprobe_nachpruefen_bitgleich(fall, gruppe):
    z = _zelle("nachpruefen", fall=fall, gruppe=gruppe)
    neu = MN.rechne(_vorn(z, 4))
    assert neu["fenster"] == z["ergebnis"]["fenster"][:4]


@pytest.mark.parametrize("name", sorted(WERKZEUGE))
def test_auswertung_aus_den_gespeicherten_zellen_neu_gebildet_ist_gleich(name):
    modul = WERKZEUGE[name][0]
    assert norm(modul.auswerten(D[name]["zellen"])) == D[name]["auswertung"]


# ------------------------------------------------------------------------------------------------------------------------------------ Nullspalten und Plausibilität
def test_keine_nullspalte_in_den_offenen_laeufen():
    """Jede Variante läuft: überall Räumungen im Fenster; bei endlichem q und Überlast Verpasser, Schlange und Pakete im Fenster; nur q = ∞ hat nirgends Verpasser."""
    for name in ("kurve", "ring", "hysterese", "raeumer", "warten"):
        for z in D[name]["zellen"]:
            e = z["ergebnis"]
            assert all(f > 0 for f in e["fenster"]), (name, beschreibung(z))
            assert all(n > 0 for n in e["f_n"])
            if z["q"] == C.UNENDLICH:
                assert all(m == 0 for m in e["f_miss"]), "q = ∞ kennt keine Verpasser"
            elif z["rho"] >= 1.1 and z["start"] == "leer":
                assert sum(e["f_miss"]) > 0 and e["queue"] and max(e["queue"]) > 0, (name, beschreibung(z))
        # Spalten über die Lasten: der Durchsatz ist nicht in allen Zellen gleich, das Plateau ist größer als der Durchsatz bei kleiner Last
    kurve = D["kurve"]["auswertung"]["einstellungen"]
    for e in kurve:
        assert len(set(e["kurve_x_pct"])) > 5 and e["plateau"] > 0
        if e["q"] != C.UNENDLICH:
            assert max(e["kurve_f"]) > 0.05, e["L"]


def test_zipf_zellen_messen_die_heisseste_rutsche():
    zs = [z for z in D["kurve"]["zellen"] if z["s"] == 0.5 and z["start"] == "leer"]
    assert len(zs) == 9 * 17 and all("heiss_raeum" in z["ergebnis"] and all(x > 0 for x in z["ergebnis"]["heiss_raeum"]) and all(x > 0 for x in z["ergebnis"]["heiss_belegt"]) for z in zs)
    assert not any("heiss_raeum" in z["ergebnis"] for z in D["kurve"]["zellen"] if z["s"] == 0.0)


def test_warten_zaehler_sind_nicht_leer_und_bilanzieren():
    breite = C.T_LAUF - C.WARM
    for z in D["warten"]["zellen"]:
        for zz in z["ergebnis"]["z"]:
            bel, mit, ohne, ring, queue, wsum, wn = zz
            assert bel > 0 and mit > 0 and wn > 0 and ring > 0
            assert bel + mit + ohne == C.C_RUTSCHEN * breite


def test_hysterese_hat_unterschiede_ungleich_null():
    zs = D["hysterese"]["auswertung"]["zellen"]
    assert len({round(a["diff_pp"], 9) for a in zs}) > 20 and any(a["diff_pp"] != 0 for a in zs)


def test_ueberlappende_zellen_in_kurve_und_ring_sind_bitgleich():
    kurve = {(z["L"], z["q"], z["s"], z["rho"], z["start"]): z for z in D["kurve"]["zellen"]}
    gemeinsam = 0
    for z in D["ring"]["zellen"]:
        if z["seeds"] == [12400, 12415]:
            k = kurve.get((z["L"], z["q"], z["s"], z["rho"], z["start"]))
            if k is not None:
                assert k["ergebnis"] == z["ergebnis"], beschreibung(z)
                gemeinsam += 1
    assert gemeinsam == 17                                                                  # L = 240, q = 4, alle 17 Lasten


def test_eigene_seeds_der_nachpruefung_sind_gleich_der_eingangspruefung():
    assert D["nachpruefen"]["auswertung"]["eigene_gleich_eingangspruefung"] is True
    e = D["nachpruefen"]["auswertung"]["eigene"]
    ein = json.loads((DATA / "eingangspruefung.json").read_text(encoding="utf-8"))
    assert e["urteil"] == ein["urteil"] and e["text"] == ein["text"]
    art, text = V.verdikt_nachpruefen([f["rel"] for f in e["faelle"]], [f["z"] for f in e["faelle"]], e["z_gepoolt"], e["rel_gepoolt"], e["rel_gepoolt_se"])
    assert (art, text) == (e["urteil"], e["text"])


def test_belegte_rutschenticks_sind_x_mal_r_durch_c():
    """Eigenschaft: Anteil belegter Rutschen-Ticks = X · r / C (Toleranz 0,02, BAU_HYPOTHESEN A6b)."""
    assert D["warten"]["auswertung"]["groesste_abweichung_belegt_x"] <= 0.02
