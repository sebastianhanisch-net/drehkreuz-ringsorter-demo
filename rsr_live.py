"""Live-Rechnungen der App (kleine Fassungen der Vorrechnung): ein offener Lauf je Last und Zufalls-Seed auf dem Kern, das Handbeispiel von Hand und die exakte Kette für L = 3.

Die Zufalls-Seeds sind die ersten n des Rasters (`rsr_constants.LIVE_SEEDS`, 12400 bis 12415), gemeinsam für alle Lasten, damit Kurven über die Last gepaart sind.
Eine Plateauzahl steht in der App immer mit L, r und Räumzeitart (`rsr_evaluation.voraussetzung`). Modellannahmen, keine Branchendaten."""

from fractions import Fraction

import rsr_algorithm as A
import rsr_constants as C
import rsr_evaluation as V
import rsr_kette as K
import rsr_pruefer as P
import rsr_scenario as S

# Handbeispiel (Ring der Länge 6, Rutschen auf den Plätzen 2 und 5, eine Eingabestelle auf Platz 0, Räumzeit 4): Ziele der sechs Pakete, 0 = Rutsche 0
HAND_L, HAND_CPOS, HAND_SPOS = 6, [2, 5], [0]
HAND_ZIELE = [0, 0, 0, 1, 0, 0]
HAND_RAEUMZEIT = 4
HAND_ERSTANKUNFT = [2, 3, 4, 8, 6, 7]


def grundlage(L: int, q: int, s: float, rho: float, r: int):
    """Ringparameter, Zuordnung G (Zählgrenze 3), Gewichte und Ankunftsrate je Tick für eine Einstellung."""
    w = S.gewichte(s)
    a = S.zuordnung_g(w)
    m = S.max_anteil(a, w)
    par = S.par_ring(L, C.K_STELLEN, C.G_ABSTAND, q)
    return par, w, a, m, S.last_zu_rate(rho, r, m)


def lauf_offen(L: int, q: int, s: float, r: int, art: str, rho: float, seed: int, zaehle: bool = False, pruefen: bool = False) -> dict:
    """Ein offener Lauf (T = 30 000 Ticks, Einschwingzeit 6 000). Rückgabe: X (Räumungen je Tick), Prozent der Nennkapazität 12/r, Rezirkulationsanteil f und mittlere
    Verpasser je Paket, Schlange am Ende, bei `zaehle` die Anteile der Rutschen-Ticks, bei `pruefen` die Funde des Protokollprüfers."""
    par, w, a, m, lam = grundlage(L, q, s, rho, r)
    E = S.eingaben_offen(seed, T=C.T_LAUF, lam=lam, assign=a, w=w, r=r, art=art)
    res = A.lauf(E, par, C.T_LAUF, warm=C.WARM, zaehle=zaehle)
    x = V.durchsatz(res, C.WARM, C.T_LAUF)
    f, mv = V.rezirkulation(res, C.WARM, C.T_LAUF)
    out = {"x": x, "prozent": V.in_prozent_nennkapazitaet(x, r), "f": f, "verpasser": mv, "schlange": res["queue"], "max_anteil": m, "seed": seed}
    if zaehle:
        out["warten"] = V.warteanteile(res["z"], C.T_LAUF - C.WARM, L)
    if pruefen:
        out["funde"] = len(P.pruefe(E, par, res))
    return out


def kurve_live(L: int, q: int, s: float, r: int, art: str, lasten: tuple, n: int) -> dict:
    """Durchsatz über die Last: je Last und Zufalls-Seed ein Lauf. Rückgabe: {Last: (Mittel in Prozent der Nennkapazität, SE, Mittel f)} und das Plateau
    (Mittel über Lasten 1,10 bis 1,30 je Zufalls-Seed, dann Mittel und SE über die Zufalls-Seeds), falls alle Plateau-Lasten gerechnet wurden."""
    seeds = C.LIVE_SEEDS[:n]
    x_je_last, punkte = {}, {}
    for rho in lasten:
        laeufe = [lauf_offen(L, q, s, r, art, rho, sd) for sd in seeds]
        x_je_last[rho] = [e["x"] for e in laeufe]
        mu, se = V.mittel_se([e["prozent"] for e in laeufe])
        punkte[rho] = (mu, se, sum(e["f"] for e in laeufe) / len(laeufe))
    erg = {"punkte": punkte, "n": n, "max_anteil": grundlage(L, q, s, lasten[0], r)[3]}
    if all(rho in x_je_last for rho in C.PLATEAU_LASTEN):
        mu, se, _ = V.plateau(x_je_last, r)
        erg["plateau"], erg["plateau_se"] = mu, se
    return erg


def plateau_live(L: int, q: int, s: float, r: int, art: str, n: int) -> dict:
    """Plateau (Lasten 1,10 bis 1,30) und Kurvenpunkte der Lasten 0,6 / 0,8 / 1,0 / 1,2 / 1,3 für eine Einstellung, n Zufalls-Seeds."""
    lasten = tuple(sorted({0.6, 0.8, 1.0} | set(C.PLATEAU_LASTEN)))
    return kurve_live(L, q, s, r, art, lasten, n)


def warten_live(L: int, q: int, r: int, art: str, rho: float, n: int) -> dict:
    """E4 live: Anteile der Rutschen-Ticks (belegt / frei mit Paket im Ring / frei ohne Paket) im Mittel über n Zufalls-Seeds (Zähleinheit: Rutschen-Ticks)."""
    ws = [lauf_offen(L, q, 0.0, r, art, rho, sd, zaehle=True)["warten"] for sd in C.LIVE_SEEDS[:n]]
    mittel = {k: sum(w[k] for w in ws) / len(ws) for k in ("belegt", "frei_mit", "frei_ohne", "anteil_mit", "ringbelegung")}
    mittel["n"] = n
    return mittel


# ------------------------------------------------------------------------------------------------------------------------------------ E5: kleiner Fall
def handtabelle(q: int) -> list:
    """Das Handbeispiel (Plan Abschnitt 5, Teil A) als Tick-Tabelle: je Paket Ziel, Eingabe, Erstankunft, Entnahme, Verpasser, Verladung. Läuft auf dem Kern."""
    E = {"arr": [0] * 6, "ziel": HAND_ZIELE, "chute": HAND_ZIELE, "svc": [[HAND_RAEUMZEIT] * 20, [HAND_RAEUMZEIT] * 20]}
    par = {"L": HAND_L, "C": 2, "k": 1, "g": 1, "q": q, "cpos": HAND_CPOS, "spos": HAND_SPOS}
    res = A.lauf(E, par, 40)
    return [{"Paket": i + 1, "Ziel": "Rutsche %d" % HAND_ZIELE[i], "Eingabe": res["ind"][i], "Erstankunft": HAND_ERSTANKUNFT[i], "Entnahme": res["disc"][i],
             "Verpasser": res["miss"][i], "Verladung": res["loaded"][i]} for i in range(6)]


def kette_live(q: int, p0: float) -> dict:
    """Exakter Durchsatz des kleinsten Falls (L = 3, Räumzeit geometrisch mit Mittel 2, eine gesättigte Stelle, zwei Rutschen) in Brüchen; p0 = Anteil der Rutsche 0."""
    a0 = Fraction(str(p0))
    X, T, nz = K.kette_bruch(3, [1, 2], [0], q, Fraction(1, 2), [a0, 1 - a0], max_zustaende=600)
    return {"bruch": X, "x": float(X), "zustaende": nz, "entnahmen_gleich": X == T}
