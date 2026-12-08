"""E1, Hysterese (K-c) auch unterhalb der Grenze: leerer gegen voller Start → data/hysterese.json.

L = 60 und 240, q = 1, 2, 4, s = 0, r = 24 Ticks geometrisch, Lasten ρ = 0,5 / 0,6 / 0,7 / 0,8 / 0,9 / 1,0 / 1,1 und die Knie 0,65 / 0,75 / 0,85 / 0,95 / 0,975 (72 Zellen je Start).
Zufalls-Seeds 12440 bis 12449 (10, `rsr_constants.SEEDS_HYSTERESE`). Je Zelle: voller minus leerer Start, gepaart je Zufalls-Seed, in Prozentpunkten der Nennkapazität, relativ zum
leeren Start, und die Bedingung K-c (Unterschied ≥ 2 SE und ≥ 5 %).
Teilung: --teil K/6 (je Teil etwa 2 Minuten), danach --zusammen 6."""

import sys

import rsr_make_lib as M  # noqa: E402
C, V = M.C, M.V

LASTEN = [0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975, 1.0, 1.1]
SEEDS = (C.SEEDS_HYSTERESE[0], C.SEEDS_HYSTERESE[-1])
R, ART = C.R_STANDARD, C.ART_GEO


def zellen_liste():
    return [M.zelle_offen(L, q, 0.0, R, ART, rho, start, SEEDS) for L in (60, 240) for q in (1, 2, 4) for rho in LASTEN for start in ("leer", "voll")]


def auswerten(zellen):
    idx = M.einstellung_zellen(zellen)
    nenn = V.nennkapazitaet(R)
    aus = []
    for L in (60, 240):
        for q in (1, 2, 4):
            for rho in LASTEN:
                leer = M.x_liste(idx[(L, q, 0.0, R, ART, rho, "leer")]["ergebnis"])
                voll = M.x_liste(idx[(L, q, 0.0, R, ART, rho, "voll")]["ergebnis"])
                mu, se = M.se_diff(voll, leer)
                rel = mu / M.mittel(leer)
                aus.append({"L": L, "q": q, "rho": rho, "leer_pct": 100.0 * M.mittel(leer) / nenn, "voll_pct": 100.0 * M.mittel(voll) / nenn, "diff_pp": 100.0 * mu / nenn,
                            "se_pp": 100.0 * se / nenn, "rel": rel, "k_c": bool(abs(mu) >= 2 * se and abs(rel) >= C.K_C_UNTERSCHIED), "mindestens_2se": bool(abs(mu) >= 2 * se)})
    unter = [a for a in aus if a["rho"] <= 0.9]
    return {"zellen": aus, "n_zellen": len(aus), "n_kc": sum(a["k_c"] for a in aus), "groesster_rel": max(abs(a["rel"]) for a in aus),
            "n_zellen_rho_bis_09": len(unter), "n_kc_rho_bis_09": sum(a["k_c"] for a in unter), "groesster_rel_rho_bis_09": max(abs(a["rel"]) for a in unter),
            "n_mindestens_2se": sum(a["mindestens_2se"] for a in aus)}


KOPF = {"experiment": "E1 Hysterese", "zufalls_seeds": list(SEEDS), "T": M.T, "warm": M.WARM, "tail": M.TAIL, "r": R, "art": ART, "lasten": LASTEN}

if __name__ == "__main__":
    sys.exit(M.main("hysterese", KOPF, zellen_liste(), M.rechne_offen, auswerten))
