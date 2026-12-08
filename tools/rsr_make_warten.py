"""E4 „Warum nicht 100 %?“ (Wartemessung, Zähleinheit Rutschen-Ticks) → data/warten.json.

ρ = 1,3, s = 0, r = 24 Ticks geometrisch, L = 30, 60, 120, 240, q = 1, 2, 4 (12 Einstellungen), Zufalls-Seeds 12416 bis 12427 (12, `rsr_constants.SEEDS_WARTEN`), Zähler je Tick
und Rutsche im Messfenster (`lauf(..., zaehle=True)`). Je Einstellung (Mittel über die Zufalls-Seeds): X in Prozent der Nennkapazität, Anteil der Rutschen-Ticks belegt / frei mit
Paket im Ring / frei ohne Paket, Anteil „mit Paket“ an allen freien Rutschen-Ticks, Ringbelegung, mittlere Schlange, mittlere Leerzeit bis zur nächsten Entnahme, und die Probe
„belegt = X · r / C“. Ein Lauf: etwa 0,35 s; das Werkzeug braucht rund 1 Minute (keine Teilung nötig: --teil 0/1, danach --zusammen 1)."""

import math
import sys

import rsr_make_lib as M  # noqa: E402
C, V = M.C, M.V

SEEDS = (C.SEEDS_WARTEN[0], C.SEEDS_WARTEN[-1])
RHO, R, ART = 1.3, C.R_STANDARD, C.ART_GEO


def zellen_liste():
    return [M.zelle_offen(L, q, 0.0, R, ART, RHO, "leer", SEEDS, zaehle=True) for q in (1, 2, 4) for L in C.L_WERTE]


def _mittel_ohne_nan(xs):
    ys = [x for x in xs if not math.isnan(x)]
    return sum(ys) / len(ys) if ys else float("nan")


def auswerten(zellen):
    breite = float(M.T - M.WARM)
    aus = []
    for z in zellen:
        L, q = z["L"], z["q"]
        e = z["ergebnis"]
        je = [V.warteanteile(tuple(zz), breite, L) for zz in e["z"]]
        x = [f / breite for f in e["fenster"]]
        xp = [V.in_prozent_nennkapazitaet(v, R) for v in x]
        aus.append({"L": L, "q": q, "x_pct": M.mittel(xp), "belegt": M.mittel([a["belegt"] for a in je]), "frei_mit": M.mittel([a["frei_mit"] for a in je]),
                    "frei_ohne": M.mittel([a["frei_ohne"] for a in je]), "anteil_mit": _mittel_ohne_nan([a["anteil_mit"] for a in je]),
                    "ringbelegung": M.mittel([a["ringbelegung"] for a in je]), "schlange": M.mittel([a["schlange"] for a in je]),
                    "leerzeit": _mittel_ohne_nan([a["leerzeit"] for a in je]),
                    "belegt_minus_x_r_durch_c": M.mittel([a["belegt"] - xx * R / C.C_RUTSCHEN for a, xx in zip(je, x)])})
    return {"einstellungen": aus, "groesste_abweichung_belegt_x": max(abs(a["belegt_minus_x_r_durch_c"]) for a in aus),
            "kleinste_ringbelegung": min(a["ringbelegung"] for a in aus), "groesste_ringbelegung": max(a["ringbelegung"] for a in aus)}


KOPF = {"experiment": "E4 Warten", "zufalls_seeds": list(SEEDS), "T": M.T, "warm": M.WARM, "rho": RHO, "r": R, "art": ART}

if __name__ == "__main__":
    sys.exit(M.main("warten", KOPF, zellen_liste(), M.rechne_offen, auswerten))
