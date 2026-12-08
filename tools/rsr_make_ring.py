"""E2 „Wie groß muss der Ring sein?“: Bestätigung des Plateaus auf frischen Zufalls-Seeds und große Ringe → data/ring.json.

Das Hauptraster (L = 30 … 240) steht in data/kurve.json (Zufalls-Seeds 12400 bis 12415). Hier:
* Bestätigung: dieselben 12 Einstellungen (q = 1, 2, 4 · L = 30, 60, 120, 240; s = 0, r = 24 Ticks geometrisch), nur die fünf Plateau-Lasten 1,10 / 1,15 / 1,20 / 1,25 / 1,30,
  auf den frischen Zufalls-Seeds 12428 bis 12439 (`rsr_constants.SEEDS_BESTAETIGUNG`, 12 Stück).
* Große Ringe: q = 4, L = 240, 480, 960, alle 17 Lasten (Kippen K-a/K-b, Plateau, größter f-Schritt), Zufalls-Seeds 12400 bis 12415 (wie das Hauptraster; L = 240 steht in
  beiden Dateien und muss bitgleich sein).
Teilung: --teil K/6 (je Teil etwa 2 Minuten), danach --zusammen 6."""

import sys

import rsr_make_lib as M  # noqa: E402
C, V = M.C, M.V

RHOS = list(C.LASTEN_RASTER)
SEEDS_B = (C.SEEDS_BESTAETIGUNG[0], C.SEEDS_BESTAETIGUNG[-1])
SEEDS_G = (C.SEEDS_RASTER[0], C.SEEDS_RASTER[-1])
R, ART = C.R_STANDARD, C.ART_GEO
GROSS = (240, 480, 960)


def zellen_liste():
    z = []
    for q in (1, 2, 4):
        for L in C.L_WERTE:
            for rho in C.PLATEAU_LASTEN:
                z.append(M.zelle_offen(L, q, 0.0, R, ART, rho, "leer", SEEDS_B))
    for L in GROSS:
        for rho in RHOS:
            z.append(M.zelle_offen(L, 4, 0.0, R, ART, rho, "leer", SEEDS_G))
    return z


def auswerten(zellen):
    idx_b = M.einstellung_zellen(zellen, SEEDS_B)
    idx = M.einstellung_zellen(zellen, SEEDS_G)
    best = {}
    for q in (1, 2, 4):
        for L in C.L_WERTE:
            x_je = {rho: M.x_liste(idx_b[(L, q, 0.0, R, ART, rho, "leer")]["ergebnis"]) for rho in C.PLATEAU_LASTEN}
            mu, se, je_seed = V.plateau(x_je, R)
            best[(L, q)] = {"L": L, "q": q, "plateau": mu, "plateau_se": se, "plateau_je_seed": je_seed}
    diffs = []
    for q in (1, 2, 4):
        for (a_, b_) in ((30, 60), (60, 120), (120, 240)):
            mu, se = M.se_diff(best[(b_, q)]["plateau_je_seed"], best[(a_, q)]["plateau_je_seed"])
            diffs.append({"q": q, "von": a_, "nach": b_, "diff_pp": mu, "se": se})
    gross = []
    je = {}
    for L in GROSS:
        e = M.kurve_einstellung(idx, L, 4, 0.0, R, ART, RHOS, mit_start=False)
        e.update({"L": L, "q": 4})
        e["schranke"] = 100.0 * V.schranke_ring_voll(4, R)
        gross.append(e)
        je[L] = e
    gd = []
    for (a_, b_) in ((240, 480), (480, 960), (240, 960)):
        mu, se = M.se_diff(je[b_]["plateau_je_seed"], je[a_]["plateau_je_seed"])
        gd.append({"von": a_, "nach": b_, "diff_pp": mu, "se": se})
    return {"bestaetigung": [best[k] for k in sorted(best)], "bestaetigung_diffs": diffs, "grosse_ringe": gross, "grosse_ringe_diffs": gd}


KOPF = {"experiment": "E2", "zufalls_seeds_bestaetigung": list(SEEDS_B), "zufalls_seeds_grosse_ringe": list(SEEDS_G), "T": M.T, "warm": M.WARM, "tail": M.TAIL, "r": R, "art": ART,
        "lasten_bestaetigung": list(C.PLATEAU_LASTEN), "lasten_grosse_ringe": RHOS, "grosse_ringe": list(GROSS)}

if __name__ == "__main__":
    sys.exit(M.main("ring", KOPF, zellen_liste(), M.rechne_offen, auswerten))
