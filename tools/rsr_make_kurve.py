"""E1 „Der Ring unter Last“ (und die Grundlage von E2): Kurve X(ρ), Rezirkulationsanteil f, Plateau, Kippen (K-a, K-b, K-c) und Schranke „Ring voll“ → data/kurve.json.

Raster A: gleichverteilte Ziele (s = 0), r = 24 Ticks geometrisch, Zuordnung G, 17 Lasten ρ = 0,50 … 1,30 (Schritt 0,05), q = 1, 2, 4 und L = 30, 60, 120, 240;
dazu für L = 60 die Rutschenkapazität q = 3 und q = ∞ (nur Kurve). Raster B: Zipf s = 0,5, L = 30, 60, 120, q = 1, 2, 4 (heißeste Rutsche, Zähleinheit „Prozent der Kapazität der
heißesten Rutsche“). Bei ρ = 1,0 und 1,1 zusätzlich Start mit vollem Ring (K-c, Hysterese). T = 30 000, Fenster [6 000, 30 000), Tail 2 000.
Zufalls-Seeds: 12400 bis 12415 (16, `rsr_constants.SEEDS_RASTER`) in jeder Zelle; jeder Zufalls-Seed erzeugt für alle Lasten dieselben gekoppelten Eingaben.
Bei der Zählung zählt die Einstellung (L, q, s); die Zellen sind die Einstellungen × Lasten (und Start).
Teilung: --teil K/12 (je Teil etwa 3 bis 4 Minuten), danach --zusammen 12."""

import sys

import rsr_make_lib as M  # noqa: E402
C, V, S = M.C, M.V, M.S

RHOS = list(C.LASTEN_RASTER)
SEEDS = (C.SEEDS_RASTER[0], C.SEEDS_RASTER[-1])
R, ART = C.R_STANDARD, C.ART_GEO


def einstellungen():
    a = [(L, q, 0.0, "A") for q in (1, 2, 4) for L in C.L_WERTE]
    zus = [(60, 3, 0.0, "Z"), (60, C.UNENDLICH, 0.0, "Z")]
    b = [(L, q, 0.5, "B") for q in (1, 2, 4) for L in (30, 60, 120)]
    return a + zus + b


def zellen_liste():
    z = []
    for (L, q, s, gruppe) in einstellungen():
        for rho in RHOS:
            z.append(M.zelle_offen(L, q, s, R, ART, rho, "leer", SEEDS, heiss=(gruppe == "B")))
            if q != C.UNENDLICH and rho in (1.0, 1.1):
                z.append(M.zelle_offen(L, q, s, R, ART, rho, "voll", SEEDS))
    return z


def auswerten(zellen):
    idx = M.einstellung_zellen(zellen)
    ergebnis = []
    zaehl = {g: {"einstellungen": 0, "ka": 0, "kb": 0, "kc": 0} for g in ("A", "B", "Z")}
    je = {}
    for (L, q, s, gruppe) in einstellungen():
        e = M.kurve_einstellung(idx, L, q, s, R, ART, RHOS)
        w = S.gewichte(s)
        m = S.max_anteil(S.zuordnung_g(w), w)
        e.update({"L": L, "q": q, "s": s, "gruppe": gruppe, "max_anteil": m})
        if q != C.UNENDLICH and s == 0.0:
            e["schranke"] = 100.0 * V.schranke_ring_voll(q, R)
            e["abstand_zur_schranke"] = e["plateau"] - e["schranke"]
        if gruppe == "B":
            e["plateau_pct_heisseste"] = e["plateau"] * m * C.C_RUTSCHEN
            hr, hb = [], []
            for rho in C.PLATEAU_LASTEN:
                z = idx[(L, q, s, R, ART, rho, "leer")]["ergebnis"]
                hr += [100.0 * r_ / (M.T - M.WARM) * R for r_ in z["heiss_raeum"]]
                hb += [b / float(M.T - M.WARM) for b in z["heiss_belegt"]]
            e["heisseste_auslastung_pct"] = M.mittel(hr)          # Räumungen je Tick der heißesten Rutsche mal r, in Prozent ihrer Kapazität 1/r
            e["heisseste_belegt"] = M.mittel(hb)                  # Anteil der Ticks im Fenster, in denen sie belegt ist
        z_ = zaehl[gruppe]
        z_["einstellungen"] += 1
        z_["ka"] += int(e["kippen"]["ka"])
        z_["kb"] += int(e["kippen"]["kb"])
        z_["kc"] += int(e["kippen"]["kc"])
        ergebnis.append(e)
        je[(L, q, s)] = e
    # gepaarte Differenzen des Plateaus (Pp der Nennkapazität) zwischen Ringgrößen, je q, gleichverteilt
    diffs = []
    for q in (1, 2, 4):
        for (a_, b_) in ((30, 60), (60, 120), (120, 240)):
            mu, se = M.se_diff(je[(b_, q, 0.0)]["plateau_je_seed"], je[(a_, q, 0.0)]["plateau_je_seed"])
            diffs.append({"q": q, "von": a_, "nach": b_, "diff_pp": mu, "se": se})
    return {"lasten": RHOS, "plateau_lasten": list(C.PLATEAU_LASTEN), "einstellungen": ergebnis, "zaehlung": zaehl, "ringgroesse_diffs": diffs,
            "groesster_f_schritt": max(e["kippen"]["groesster_f_schritt"] for e in ergebnis),
            "groesster_unterschied_start": max(e["kippen"]["groesster_unterschied_start"] for e in ergebnis if e["q"] != C.UNENDLICH)}


KOPF = {"experiment": "E1 (Grundlage E2)", "zufalls_seeds": list(SEEDS), "T": M.T, "warm": M.WARM, "tail": M.TAIL, "r": R, "art": ART, "lasten": RHOS,
        "start_voll_bei": [1.0, 1.1], "ziele": 36, "rutschen": 12, "stellen": 4, "g": 4, "zaehlgrenze": 3,
        "erlaeuterung": "Zellen enthalten je Zufalls-Seed Ganzzahlen (fenster = Räumungen im Fenster, f_miss/f_n = Pakete mit Verpasser / Pakete im Fenster [warm, T − tail], queue = Schlange am Ende)"}

if __name__ == "__main__":
    sys.exit(M.main("kurve", KOPF, zellen_liste(), M.rechne_offen, auswerten))
