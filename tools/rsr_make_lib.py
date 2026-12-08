"""Gemeinsamer Rahmen der Vorrechen-Werkzeuge `rsr_make_*.py` (Abschnitt S2).

Jedes Werkzeug rechnet ein Raster von Zellen (eine Zelle = eine Einstellung mit allen ihren Zufalls-Seeds) und schreibt das Ergebnis deterministisch nach
data/<name>.json: ohne Zeitstempel, ohne Rechenzeiten, Schlüssel sortiert, eine Zelle je Zeile. In den Zellen stehen nur Ganzzahlen je Zufalls-Seed (Räumungen im
Messfenster, Zähler); alle Kennzahlen (Plateau, Kippen, Anteile) werden daraus in `auswertung` berechnet und lassen sich aus den Zellen neu bilden.

Aufrufe (jedes Werkzeug nimmt dieselben):
    <test-python> tools/rsr_make_X.py --liste                      Zahl der Zellen und Läufe
    <test-python> tools/rsr_make_X.py --teil K/N                   rechnet die Zellen mit Nummer ≡ K (mod N) nach data/_teile/X.KvonN.json
    <test-python> tools/rsr_make_X.py --zusammen N                 fügt die N Teile zusammen, berechnet die Auswertung, schreibt data/X.json, löscht die Teile
    <test-python> tools/rsr_make_X.py --check [--teil K/N] [--stichprobe M]
                                                                   rechnet Zellen neu und vergleicht Ganzzahl für Ganzzahl mit data/X.json (bitgleich); ohne --teil und
                                                                   --stichprobe alle Zellen; mit --stichprobe M jede (Zahl der Zellen // M)-te; die Auswertung wird immer aus den
                                                                   gespeicherten Zellen neu gebildet und verglichen
Ein Aufruf soll unter 8 Minuten bleiben: die Teilung N steht im Kopf jedes Werkzeugs. Höchstens zwei Python-Prozesse zugleich. Modellannahmen, keine Branchendaten."""

import argparse
import json
import math
import pathlib
import sys

DEMO = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(DEMO), str(DEMO / "tools")]
import rsr_algorithm as A  # noqa: E402
import rsr_constants as C  # noqa: E402
import rsr_evaluation as V  # noqa: E402
import rsr_scenario as S  # noqa: E402

DATA = DEMO / "data"
TEILE = DATA / "_teile"
T, WARM, TAIL = C.T_LAUF, C.WARM, C.TAIL
SEED_GEMEINSAM = 133000          # E5: 40 gemeinsame Zufalls-Seeds 133000 … 133039 (Eingangsprüfung belegt 130000 bis 132599)
VERSION = 1


# ------------------------------------------------------------------------------------------------------------------------------------ Zellen
def zelle_offen(L, q, s, r, art, rho, start, seeds, zaehle=False, heiss=False):
    """Beschreibung einer Zelle eines offenen Laufs (Ring mit 12 Rutschen, 4 Stellen, g = 4; Zuordnung G): alle Zufalls-Seeds von seeds[0] bis seeds[1] einschließlich."""
    z = {"typ": "offen", "L": L, "q": q, "s": s, "r": r, "art": art, "rho": rho, "start": start, "seeds": [seeds[0], seeds[-1]]}
    if zaehle:
        z["zaehle"] = True
    if heiss:
        z["heiss"] = True
    return z


def seeds_der_zelle(z):
    return range(z["seeds"][0], z["seeds"][1] + 1)


def heisse_rutsche(assign, w, rutschen=C.C_RUTSCHEN):
    last = [0.0] * rutschen
    for d, c in enumerate(assign):
        last[c] += w[d]
    return max(range(rutschen), key=lambda c: (last[c], -c))


def rutsche_belegt_und_raeumungen(res, c, warm, T):
    """Aus den Zeitstempeln: Ticks im Fenster, in denen die Rutsche c belegt war (Vereinigung der Intervalle [Entnahme, Verladung)), und ihre Räumungen im Fenster."""
    idx = [i for i, ch in enumerate(res["chute_of"]) if ch == c and res["disc"][i] >= 0]
    raeum = sum(1 for i in idx if warm <= res["loaded"][i] < T)
    iv = sorted((max(res["disc"][i], warm), min(res["loaded"][i] if res["loaded"][i] >= 0 else T, T)) for i in idx)
    belegt, ende = 0, warm
    for a, b in iv:
        if b <= a:
            continue
        a = max(a, ende)
        if b > a:
            belegt += b - a
            ende = b
    return belegt, raeum


def rechne_offen(z):
    """Alle Zufalls-Seeds einer Zelle: je Zufalls-Seed Räumungen im Fenster, Pakete mit Verpasser und Zahl der Pakete im Messfenster [warm, T − tail], Schlange am Ende."""
    w = S.gewichte(z["s"])
    a = S.zuordnung_g(w)
    m = S.max_anteil(a, w)
    par = S.par_ring(z["L"], C.K_STELLEN, C.G_ABSTAND, z["q"])
    lam = S.last_zu_rate(z["rho"], z["r"], m)
    ch = heisse_rutsche(a, w)
    erg = {"fenster": [], "f_miss": [], "f_n": [], "queue": []}
    if z.get("zaehle"):
        erg["z"] = []
    if z.get("heiss"):
        erg["heiss_raeum"], erg["heiss_belegt"] = [], []
    for sd in seeds_der_zelle(z):
        E = S.eingaben_offen(sd, T=T, lam=lam, assign=a, w=w, r=z["r"], art=z["art"])
        res = A.lauf(E, par, T, warm=WARM, start_voll=(z["start"] == "voll"), zaehle=bool(z.get("zaehle")))
        sel = [i for i, t in enumerate(res["ind"]) if WARM <= t <= T - TAIL]
        erg["fenster"].append(res["fenster"])
        erg["f_miss"].append(sum(1 for i in sel if res["miss"][i] > 0))
        erg["f_n"].append(len(sel))
        erg["queue"].append(res["queue"])
        if z.get("zaehle"):
            erg["z"].append(list(res["z"]))
        if z.get("heiss"):
            b, rr = rutsche_belegt_und_raeumungen(res, ch, WARM, T)
            erg["heiss_belegt"].append(b)
            erg["heiss_raeum"].append(rr)
    return erg


# ------------------------------------------------------------------------------------------------------------------------------------ Kennzahlen aus Zellen
def x_liste(erg, warm=WARM, T_=T):
    """X je Zufalls-Seed (Räumungen je Tick im Fenster)."""
    return [f / float(T_ - warm) for f in erg["fenster"]]


def f_liste(erg):
    return [a / b if b else float("nan") for a, b in zip(erg["f_miss"], erg["f_n"])]


def mittel(xs):
    return sum(xs) / len(xs)


def se_diff(a, b):
    """Mittel und Standardfehler der gepaarten Differenz a − b (je Zufalls-Seed)."""
    d = [x - y for x, y in zip(a, b)]
    return V.mittel_se(d)


def einstellung_zellen(zellen, seeds=None):
    """Index {(L, q, s, r, art, rho, start): Zelle} (das Ergebnis steht in der Zelle unter „ergebnis“). Mit `seeds` = [von, bis] nur Zellen dieser Zufalls-Seeds:
    dieselbe Einstellung kann in einer Datei mit zwei Zufalls-Seed-Blöcken vorkommen, der Schlüssel muss dann eindeutig bleiben (sonst überschreibt eine Zelle die andere)."""
    ix = {}
    for z in zellen:
        if z["typ"] == "offen" and (seeds is None or list(z["seeds"]) == list(seeds)):
            k = (z["L"], z["q"], z["s"], z["r"], z["art"], z["rho"], z["start"])
            assert k not in ix, ("doppelte Einstellung im Index", k)
            ix[k] = z
    return ix


def kurve_einstellung(idx, L, q, s, r, art, rhos, mit_start=True):
    """X (Zeilen: Lasten, Spalten: Zufalls-Seeds), F, Schlange und die Starts leer/voll für eine Einstellung; liefert die Kippen-Kennzahlen, das Plateau und die Kurven."""
    X = [x_liste(idx[(L, q, s, r, art, rho, "leer")]["ergebnis"]) for rho in rhos]
    F = [f_liste(idx[(L, q, s, r, art, rho, "leer")]["ergebnis"]) for rho in rhos]
    Q = [mittel(idx[(L, q, s, r, art, rho, "leer")]["ergebnis"]["queue"]) for rho in rhos]
    x_leer, x_voll = {}, {}
    if mit_start:
        for rho in rhos:
            if (L, q, s, r, art, rho, "voll") in idx:
                x_leer[rho] = X[rhos.index(rho)]
                x_voll[rho] = x_liste(idx[(L, q, s, r, art, rho, "voll")]["ergebnis"])
    kip = V.kippen(list(rhos), X, F, x_leer, x_voll)
    nenn = V.nennkapazitaet(r)
    plateau_je_last = {rho: X[rhos.index(rho)] for rho in C.PLATEAU_LASTEN}
    mu, se, je_seed = V.plateau(plateau_je_last, r)
    fm = [mittel(f) for f in F]
    rstern = next((rhos[i] for i in range(len(rhos)) if fm[i] >= 0.10), None)
    return {"plateau": mu, "plateau_se": se, "plateau_je_seed": je_seed, "kurve_x_pct": [100.0 * mittel(x) / nenn for x in X], "kurve_f": fm, "kurve_schlange": Q,
            "kippen": kip, "rho_stern_f": rstern}


# ------------------------------------------------------------------------------------------------------------------------------------ Datei
def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def bereinige(obj):
    """NaN → None, damit die Datei gültiges JSON ist."""
    if isinstance(obj, float) and math.isnan(obj):
        return None
    if isinstance(obj, dict):
        return {k: bereinige(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [bereinige(v) for v in obj]
    return obj


def schreibe(pfad, kopf, zellen, auswertung):
    zeilen = ",\n".join(dumps(bereinige(z)) for z in zellen)
    text = '{"auswertung":' + dumps(bereinige(auswertung)) + ',\n"kopf":' + dumps(bereinige(kopf)) + ',\n"zellen":[\n' + zeilen + "\n]}\n"
    pathlib.Path(pfad).write_text(text, encoding="utf-8", newline="\n")


def lies(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def teil_pfad(name, k, n):
    return TEILE / f"{name}.{k}von{n}.json"


# ------------------------------------------------------------------------------------------------------------------------------------ Hauptprogramm
def main(name, kopf, zellen, rechne, auswerten, argv=None):
    """name: Dateiname ohne Endung. kopf: beschreibende Angaben (Zufalls-Seeds, Parameter). zellen: Liste der Zellen (Beschreibung ohne Ergebnis, deterministische
    Reihenfolge). rechne(zelle) → Ergebnis-Wörterbuch. auswerten(zellen_mit_ergebnis) → Auswertung (Wörterbuch)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--liste", action="store_true")
    ap.add_argument("--teil", default=None, help="K/N")
    ap.add_argument("--zusammen", type=int, default=None, help="N")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--auswerten", action="store_true", help="Auswertung aus den gespeicherten Zellen neu bilden und die Datei neu schreiben (rechnet keine Läufe)")
    ap.add_argument("--stichprobe", type=int, default=None)
    a = ap.parse_args(argv)
    kopf = dict(kopf, version=VERSION, zellen=len(zellen))
    if a.liste:
        laeufe = sum(len(seeds_der_zelle(z)) if z["typ"] == "offen" else z["n"] for z in zellen)
        print(f"{name}: {len(zellen)} Zellen, {laeufe} Läufe")
        return 0
    if a.auswerten:
        g = lies(name)
        schreibe(DATA / (name + ".json"), kopf, g["zellen"], auswerten(g["zellen"]))
        print(f"{name}.json: Auswertung neu gebildet")
        return 0
    k, n = (int(x) for x in a.teil.split("/")) if a.teil else (0, 1)
    nr = [i for i in range(len(zellen)) if i % n == k]
    if a.check:
        gespeichert = lies(name)
        gz = gespeichert["zellen"]
        if len(gz) != len(zellen):
            print(f"FEHLER: {len(gz)} gespeicherte Zellen, {len(zellen)} erwartet")
            return 1
        if a.stichprobe:
            schritt = max(1, len(zellen) // a.stichprobe)
            nr = [i for i in nr if i % schritt == 0][:a.stichprobe]
        fehler = 0
        for i in nr:
            soll = gz[i]
            beschr = {kk: v for kk, v in soll.items() if kk != "ergebnis"}
            if beschr != bereinige(json.loads(dumps(zellen[i]))):
                print(f"Zelle {i}: Beschreibung weicht ab: {beschr} gegen {zellen[i]}")
                fehler += 1
                continue
            neu = json.loads(dumps(bereinige(rechne(zellen[i]))))
            if neu != soll["ergebnis"]:
                print(f"Zelle {i}: Ergebnis weicht ab ({beschr})")
                fehler += 1
        aus_neu = json.loads(dumps(bereinige(auswerten(gz))))
        aus_ok = aus_neu == gespeichert["auswertung"]
        if not aus_ok:
            print("Auswertung aus den gespeicherten Zellen weicht von der gespeicherten Auswertung ab")
        print(f"check {name}: {len(nr)} Zellen neu gerechnet, {fehler} Abweichungen; Auswertung {'gleich' if aus_ok else 'ABWEICHEND'}")
        return 0 if fehler == 0 and aus_ok else 1
    if a.zusammen:
        alle = {}
        for kk in range(a.zusammen):
            for z in json.loads(teil_pfad(name, kk, a.zusammen).read_text(encoding="utf-8")):
                alle[z["nr"]] = z
        if sorted(alle) != list(range(len(zellen))):
            print(f"FEHLER: Teile decken {len(alle)} von {len(zellen)} Zellen")
            return 1
        mit = []
        for i in range(len(zellen)):
            z = {kk: v for kk, v in alle[i].items() if kk != "nr"}
            assert {kk: v for kk, v in z.items() if kk != "ergebnis"} == json.loads(dumps(bereinige(zellen[i]))), i
            mit.append(z)
        schreibe(DATA / (name + ".json"), kopf, mit, auswerten(mit))
        for kk in range(a.zusammen):
            teil_pfad(name, kk, a.zusammen).unlink()
        try:
            TEILE.rmdir()
        except OSError:
            pass
        print(f"{name}.json geschrieben: {len(mit)} Zellen")
        return 0
    TEILE.mkdir(parents=True, exist_ok=True)
    aus = []
    for i in nr:
        z = dict(zellen[i])
        z["ergebnis"] = rechne(zellen[i])
        z["nr"] = i
        aus.append(json.loads(dumps(bereinige(z))))
        print(f"{name} Zelle {i} ({len(aus)} von {len(nr)})", flush=True)
    teil_pfad(name, k, n).write_text(json.dumps(aus, ensure_ascii=False, sort_keys=True), encoding="utf-8", newline="\n")
    print(f"Teil {k}/{n} von {name}: {len(aus)} Zellen")
    return 0
