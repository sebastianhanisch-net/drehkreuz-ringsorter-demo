"""E3 „Wie schwer ist ein Räumer?“: Plateau über die mittlere Räumzeit r und die Räumzeitart → data/raeumer.json.

Teil a: L = 60, s = 0, art = geometrisch und konstant, r = 12, 16, 24, 32, 48, q = 1, 2, 4, Lasten 0,6 / 0,8 / 1,0 / 1,10 / 1,15 / 1,20 / 1,25 / 1,30 (die fünf Lasten ab 1,10 bilden das
Plateau; K-a über alle acht), Zufalls-Seeds 12400 bis 12415 (16).
Teil b: Ringgröße bei r = 12 und r = 48 (geometrisch), L = 30, 60, 120, 240, q = 1, 2, 4, Lasten 1,10 / 1,20 / 1,30 (Plateau = Mittel dieser drei Lasten), Zufalls-Seeds 12428 bis 12435
(8, aus dem Bestätigungsblock).
Auswertung: Plateau in Prozent der Nennkapazität C/r und absolut (Räumungen je Tick), Spannweite über r, Monotonie in r, konstant minus geometrisch (gepaart), Schranke „Ring voll“
(nur geometrisch), K-a, P(240) − P(30) bei r = 12 und 48.
Teilung: --teil K/8 (je Teil etwa 3 Minuten), danach --zusammen 8."""

import sys

import rsr_make_lib as M  # noqa: E402
C, V = M.C, M.V

RS = C.R_WERTE
ARTEN = (C.ART_GEO, C.ART_KONSTANT)
QS = (1, 2, 4)
RHOS_A = [0.6, 0.8, 1.0, 1.10, 1.15, 1.20, 1.25, 1.30]
RHOS_B = (1.10, 1.20, 1.30)
SEEDS_A = (C.SEEDS_RASTER[0], C.SEEDS_RASTER[-1])
SEEDS_B = (C.SEEDS_BESTAETIGUNG[0], C.SEEDS_BESTAETIGUNG[0] + 7)


def zellen_liste():
    z = [M.zelle_offen(60, q, 0.0, r, art, rho, "leer", SEEDS_A) for art in ARTEN for r in RS for q in QS for rho in RHOS_A]
    z += [M.zelle_offen(L, q, 0.0, r, C.ART_GEO, rho, "leer", SEEDS_B) for r in (12, 48) for q in QS for L in C.L_WERTE for rho in RHOS_B]
    return z


def auswerten(zellen):
    idx = M.einstellung_zellen(zellen, SEEDS_A)
    idx_b = M.einstellung_zellen(zellen, SEEDS_B)
    P, tab = {}, []
    for art in ARTEN:
        for r in RS:
            for q in QS:
                e = M.kurve_einstellung(idx, 60, q, 0.0, r, art, RHOS_A, mit_start=False)
                P[(art, r, q)] = e
                eintrag = {"art": art, "r": r, "q": q, "plateau": e["plateau"], "plateau_se": e["plateau_se"], "absolut": e["plateau"] / 100.0 * C.C_RUTSCHEN / r,
                           "ka": e["kippen"]["ka"], "x13_zu_max": e["kippen"]["x_ende_zu_max"], "kurve_x_pct": e["kurve_x_pct"]}
                if art == C.ART_GEO:
                    eintrag["schranke"] = 100.0 * V.schranke_ring_voll(q, r)
                    eintrag["abstand_zur_schranke"] = e["plateau"] - eintrag["schranke"]
                tab.append(eintrag)
    spann = []
    for q in QS:
        v = [P[(C.ART_GEO, r, q)]["plateau"] for r in RS]
        spann.append({"q": q, "spannweite_pp": max(v) - min(v), "min_bei_r": RS[v.index(min(v))], "max_bei_r": RS[v.index(max(v))]})
    mono = []
    for art in ARTEN:
        for q in QS:
            v = [P[(art, r, q)]["plateau"] for r in RS]
            mono.append({"art": art, "q": q, "schritte_in_toleranz": sum(1 for i in range(4) if v[i + 1] >= v[i] - 1.0), "schritte_steigend": sum(1 for i in range(4) if v[i + 1] > v[i])})
    diffs = []
    for r in RS:
        for q in QS:
            mu, se = M.se_diff(P[(C.ART_KONSTANT, r, q)]["plateau_je_seed"], P[(C.ART_GEO, r, q)]["plateau_je_seed"])
            diffs.append({"r": r, "q": q, "konstant_minus_geo_pp": mu, "se": se})
    nenn_b = {r: V.nennkapazitaet(r) for r in (12, 48)}
    teil_b = []
    for r in (12, 48):
        for q in QS:
            pl = {}
            for L in C.L_WERTE:
                je_seed = [100.0 * M.mittel([M.x_liste(idx_b[(L, q, 0.0, r, C.ART_GEO, rho, "leer")]["ergebnis"])[j] for rho in RHOS_B]) / nenn_b[r]
                           for j in range(SEEDS_B[1] - SEEDS_B[0] + 1)]
                pl[L] = je_seed
            mu, se = M.se_diff(pl[240], pl[30])
            teil_b.append({"r": r, "q": q, "plateau": {str(L): V.mittel_se(pl[L])[0] for L in C.L_WERTE}, "plateau_se": {str(L): V.mittel_se(pl[L])[1] for L in C.L_WERTE},
                           "diff_240_minus_30_pp": mu, "se": se})
    x13 = [(t["x13_zu_max"], t["art"], t["r"], t["q"]) for t in tab]
    return {"lasten_a": RHOS_A, "teil_a": tab, "spannweite_geo": spann, "monotonie": mono, "konstant_minus_geo": diffs, "teil_b": teil_b,
            "n_ka": sum(1 for t in tab if t["ka"]), "kleinstes_x13_zu_max": min(x13), "n_einstellungen_a": len(tab)}


KOPF = {"experiment": "E3", "zufalls_seeds_a": list(SEEDS_A), "zufalls_seeds_b": list(SEEDS_B), "T": M.T, "warm": M.WARM, "tail": M.TAIL, "L_teil_a": 60, "lasten_a": RHOS_A,
        "lasten_b": list(RHOS_B), "r_werte": list(RS), "arten": list(ARTEN)}

if __name__ == "__main__":
    sys.exit(M.main("raeumer", KOPF, zellen_liste(), M.rechne_offen, auswerten))
