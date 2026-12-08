"""Eingangsprüfung (vorab festgelegt in BAU_HYPOTHESEN.md, Abschnitt 5): Durchsatz des Simulators gegen die exakte Kette, 13 Fälle ohne Überlauf.

Fall 0: L = 3, Räumzeit geometrisch mit Mittel 2, Zielanteile 1/2 und 1/2, q = 1 (Brüche: X = 6093/9334). Fälle 1 bis 12: L = 6, 8, 10 · q = 1, 2 · p0 = 0,5, 0,7 (Anteil der Pakete für
Rutsche 0), Räumzeit geometrisch mit Mittel 3, Rutschen auf den Orten 2 und 2 + L // 2, eine gesättigte Stelle auf Ort 0 (g = 1). 200 Zufalls-Seeds je Fall: 130000 + 200·i + j (kein
Zufalls-Seed in zwei Fällen), T = 60000 Ticks, Einschwingzeit 2000, X = Räumungen je Tick im Fenster.

    <test-python> tools/eingangspruefung.py --faelle 0,1,2 --aus data/eingang_a.json     rechnet die genannten Fälle (Kette und Simulation)
    <test-python> tools/eingangspruefung.py --zusammen data/eingang_a.json data/eingang_b.json --aus data/eingangspruefung.json

Das Band (0,3 %, |z| ≤ 4 je Fall, gepoolt |z| ≤ 2) steht in rsr_constants.py; das Urteil kommt aus rsr_evaluation.verdikt_nachpruefen."""

import argparse
import json
import math
import pathlib
import sys
import time
from fractions import Fraction

DEMO = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(DEMO), str(DEMO / "tools")]
import rsr_algorithm as A  # noqa: E402
import rsr_constants as C  # noqa: E402
import rsr_evaluation as V  # noqa: E402
import rsr_kette as K  # noqa: E402
import rsr_scenario as S  # noqa: E402
from rsr_kette_float import kette_scipy  # noqa: E402

T, WARM, N_SEEDS = 60000, 2000, 200
FAELLE = [dict(L=3, q=1, p0=0.5, r=2)] + [dict(L=L, q=q, p0=p0, r=3) for L in (6, 8, 10) for q in (1, 2) for p0 in (0.5, 0.7)]


def exakt(f):
    if f["L"] == 3:
        X, _, nz = K.kette_bruch(3, [1, 2], [0], f["q"], Fraction(1, 2), [Fraction(1, 2)] * 2)
        return float(X), nz, "%d/%d" % (X.numerator, X.denominator)
    X, _, nz, rest = kette_scipy(f["L"], [2, 2 + f["L"] // 2], [0], f["q"], 1.0 / f["r"], [f["p0"], 1.0 - f["p0"]])
    assert rest < 1e-12, rest
    return X, nz, None


def simuliere(f, i, n=N_SEEDS):
    cpos = [1, 2] if f["L"] == 3 else [2, 2 + f["L"] // 2]
    par = {"L": f["L"], "C": 2, "k": 1, "g": 1, "q": f["q"], "cpos": cpos, "spos": [0]}
    w = [f["p0"], 1.0 - f["p0"]]
    xs = []
    for j in range(n):
        sd = C.SEED_BLOCK_EINGANG + 200 * i + j
        E = {"arr": [], "ziel": S.ziele(sd, T + 20, w), "svc": S.raeumzeiten(sd, 2, f["r"], C.ART_GEO)}
        E["chute"] = list(E["ziel"])
        res = A.lauf(E, par, T, warm=WARM, saturiert=True)
        xs.append(V.durchsatz(res, WARM, T))
    return xs


def rechne(indizes, pfad, n=N_SEEDS):
    aus = {}
    if pathlib.Path(pfad).exists():
        aus = json.loads(pathlib.Path(pfad).read_text(encoding="utf-8"))
    for i in indizes:
        if str(i) in aus:
            continue
        f = FAELLE[i]
        t0 = time.time()
        x_ex, nz, bruch = exakt(f)
        t1 = time.time()
        xs = simuliere(f, i, n)
        m, se = V.mittel_se(xs)
        aus[str(i)] = dict(f, i=i, n=len(xs), zustaende=nz, x_exakt=x_ex, bruch=bruch, x_sim=m, se=se, rel=(m - x_ex) / x_ex, z=(m - x_ex) / se,
                           sekunden_kette=round(t1 - t0, 1), sekunden_sim=round(time.time() - t1, 1))
        pathlib.Path(pfad).write_text(json.dumps(aus, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8", newline="\n")
        r = aus[str(i)]
        print("Fall %2d L=%2d q=%d p0=%.1f r=%g: %6d Zustände, X exakt %.6f, Sim %.6f ± %.6f, rel %+.4f %%, z %+.2f (%.0f s)" % (
            i, f["L"], f["q"], f["p0"], f["r"], nz, x_ex, m, se, 100 * r["rel"], r["z"], time.time() - t0), flush=True)
    return aus


def zusammen(pfade, aus_pfad):
    alle = {}
    for p in pfade:
        alle.update(json.loads(pathlib.Path(p).read_text(encoding="utf-8")))
    faelle = [alle[k] for k in sorted(alle, key=int)]
    rel = [r["rel"] for r in faelle]
    z = [r["z"] for r in faelle]
    rel_se = [r["se"] / r["x_exakt"] for r in faelle]
    n = len(faelle)
    rel_g = sum(rel) / n
    se_g = math.sqrt(sum(s * s for s in rel_se)) / n
    z_g = rel_g / se_g
    art, text = V.verdikt_nachpruefen(rel, z, z_g, rel_g, se_g)
    erg = dict(faelle=faelle, n_faelle=n, groesste_rel_abweichung=max(abs(x) for x in rel), groesster_abs_z=max(abs(x) for x in z), rel_gepoolt=rel_g, rel_gepoolt_se=se_g,
               z_gepoolt=z_g, urteil=art, text=text, band_rel=C.EINGANG_BAND_REL, z_max=C.EINGANG_Z_MAX, anzahl_z_unter_2=sum(1 for x in z if abs(x) <= 2))
    pathlib.Path(aus_pfad).write_text(json.dumps(erg, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8", newline="\n")
    print(text)
    print("größte Abweichung %.4f %%, größtes |z| %.2f, gepoolt z %.2f, Fälle mit |z| ≤ 2: %d von %d" % (
        100 * erg["groesste_rel_abweichung"], erg["groesster_abs_z"], z_g, erg["anzahl_z_unter_2"], n))
    return erg


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--faelle", default=None)
    ap.add_argument("--aus", required=True)
    ap.add_argument("--seeds", type=int, default=N_SEEDS)
    ap.add_argument("--zusammen", nargs="*", default=None)
    a = ap.parse_args()
    if a.zusammen is not None:
        zusammen(a.zusammen, a.aus)
    else:
        rechne([int(x) for x in a.faelle.split(",")], a.aus, a.seeds)
