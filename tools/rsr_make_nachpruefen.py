"""E5 „Nachprüfen: exakte Kette und Simulation“ → data/nachpruefen.json.

13 Fälle wie in tools/eingangspruefung.py (BAU_HYPOTHESEN.md Abschnitt 5): Fall 0 L = 3, q = 1, r = 2, Zielanteile 1/2, 1/2 (Bruch 6093/9334); Fälle 1 bis 12: L = 6, 8, 10 · q = 1, 2 ·
p0 = 0,5, 0,7, r = 3; eine gesättigte Stelle (g = 1), zwei Rutschen, T = 60 000, Einschwingzeit 2 000. Zwei Gruppen:
* `eigene`: 200 Zufalls-Seeds je Fall, **kein Zufalls-Seed in zwei Fällen**: 130000 + 200·i + j (i = Fall, j = 0 … 199), wie die Eingangsprüfung (BAUSTAND.md).
* `gemeinsam`: dieselben 40 Zufalls-Seeds 133000 … 133039 in **allen** Fällen (die Falle des Plans: gemeinsame Zufalls-Seeds machen aus vielen Fällen eine Ziehung).
Je Zufalls-Seed steht die Zahl der Räumungen im Fenster in der Datei; der exakte Durchsatz kommt aus data/eingangspruefung.json (Kette in Brüchen bzw. Gleitkomma, dort gerechnet).
Die Auswertung prüft, dass die Gruppe `eigene` mit der Eingangsprüfung Bit für Bit übereinstimmt. Ein Lauf: etwa 0,7 s; ein Teil mit einem Fall je Gruppe etwa 3 Minuten.
Teilung: --teil K/13 (Zellen 0 … 12 sind `eigene`, 13 … 25 `gemeinsam`; Teil K enthält den Fall K aus beiden Gruppen), danach --zusammen 13."""

import json
import math
import sys

import rsr_make_lib as M  # noqa: E402
C, V, S, A = M.C, M.V, M.S, M.A

TT, WW = 60000, 2000
FAELLE = [dict(L=3, q=1, p0=0.5, r=2)] + [dict(L=L, q=q, p0=p0, r=3) for L in (6, 8, 10) for q in (1, 2) for p0 in (0.5, 0.7)]


def zellen_liste():
    z = []
    for gruppe, n in (("eigene", 200), ("gemeinsam", 40)):
        for i, f in enumerate(FAELLE):
            z.append({"typ": "nach", "gruppe": gruppe, "fall": i, "L": f["L"], "q": f["q"], "p0": f["p0"], "r": f["r"], "n": n,
                      "seed0": C.SEED_BLOCK_EINGANG + 200 * i if gruppe == "eigene" else M.SEED_GEMEINSAM})
    return z


def rechne(z):
    L, r = z["L"], z["r"]
    cpos = [1, 2] if L == 3 else [2, 2 + L // 2]
    par = {"L": L, "C": 2, "k": 1, "g": 1, "q": z["q"], "cpos": cpos, "spos": [0]}
    w = [z["p0"], 1.0 - z["p0"]]
    fenster = []
    for j in range(z["n"]):
        sd = z["seed0"] + j
        E = {"arr": [], "ziel": S.ziele(sd, TT + 20, w), "svc": S.raeumzeiten(sd, 2, r, C.ART_GEO)}
        E["chute"] = list(E["ziel"])
        fenster.append(A.lauf(E, par, TT, warm=WW, saturiert=True)["fenster"])
    return {"fenster": fenster}


def _gruppe(zellen, gruppe, exakt, mit_urteil):
    fs = []
    for z in zellen:
        if z["gruppe"] != gruppe:
            continue
        xs = [f / float(TT - WW) for f in z["ergebnis"]["fenster"]]
        m, se = V.mittel_se(xs)
        x_ex = exakt["faelle"][z["fall"]]["x_exakt"]
        fs.append({"fall": z["fall"], "L": z["L"], "q": z["q"], "p0": z["p0"], "r": z["r"], "n": z["n"], "x_exakt": x_ex, "x_sim": m, "se": se, "rel": (m - x_ex) / x_ex,
                   "z": (m - x_ex) / se, "bruch": exakt["faelle"][z["fall"]]["bruch"]})
    rel = [f["rel"] for f in fs]
    zz = [f["z"] for f in fs]
    rel_g = sum(rel) / len(fs)
    se_g = math.sqrt(sum((f["se"] / f["x_exakt"]) ** 2 for f in fs)) / len(fs)
    z_g = rel_g / se_g
    erg = {"faelle": fs, "n_faelle": len(fs), "groesste_rel_abweichung": max(abs(x) for x in rel), "groesster_abs_z": max(abs(x) for x in zz), "rel_gepoolt": rel_g,
           "rel_gepoolt_se": se_g, "z_gepoolt": z_g, "anzahl_z_unter_2": sum(1 for x in zz if abs(x) <= 2), "anzahl_z_negativ": sum(1 for x in zz if x < 0),
           "anzahl_z_positiv": sum(1 for x in zz if x > 0)}
    if mit_urteil:       # das Urteil gilt nur für die Gruppe mit eigenen Zufalls-Seeds; bei gemeinsamen Zufalls-Seeds sind die Fälle keine unabhängigen Prüfungen
        erg["urteil"], erg["text"] = V.verdikt_nachpruefen(rel, zz, z_g, rel_g, se_g)
    return erg


def auswerten(zellen):
    exakt = json.loads((M.DATA / "eingangspruefung.json").read_text(encoding="utf-8"))
    eigene = _gruppe(zellen, "eigene", exakt, True)
    gemeinsam = _gruppe(zellen, "gemeinsam", exakt, False)
    gleich = all(a["x_sim"] == b["x_sim"] and a["se"] == b["se"] for a, b in zip(eigene["faelle"], exakt["faelle"]))
    return {"eigene": eigene, "gemeinsam": gemeinsam, "eigene_gleich_eingangspruefung": gleich}


KOPF = {"experiment": "E5", "T": TT, "warm": WW, "seeds_eigene": "130000 + 200·i + j, i = Fall 0 … 12, j = 0 … 199", "seeds_gemeinsam": [M.SEED_GEMEINSAM, M.SEED_GEMEINSAM + 39],
        "exakte_werte_aus": "data/eingangspruefung.json"}

if __name__ == "__main__":
    sys.exit(M.main("nachpruefen", KOPF, zellen_liste(), rechne, auswerten))
