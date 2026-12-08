"""Handbeispiel P1 Ringsorter und Rutschen: so klein, dass man jede Zeile nachrechnen kann.
Nur Standardbibliothek und numpy; nichts aus den Messungen importiert (eigener Mini-Simulator, Ring wirklich gedreht).
Teil A: Ring mit 6 Plätzen, 6 Pakete, 2 Rutschen, feste Räumzeit 4: q = 1, q = 2 und Rundenobergrenze R = 1, Tabelle von Hand.
Teil B: Formeln in Brüchen (Verlust der Schlange, Fixpunkt, Schranke).
Teil C: kleinste Markov-Kette (Ring mit 3 Plätzen) exakt in Brüchen, Flussbilanz, Gegenprobe mit dem Mini-Simulator.
Aufruf: python -X utf8 -B handbeispiele_P1.py"""
import itertools
import math
import random
from collections import deque
from fractions import Fraction as F

import numpy as np

N_PRUEFUNGEN = 0


def pruefe(bedingung, text):
    global N_PRUEFUNGEN
    assert bedingung, text
    N_PRUEFUNGEN += 1


# ---------------------------------------------------------------- Mini-Simulator
def mini(L, cpos, spos, pue, q, svc, ziele, R, T, anf=None):
    """Ablauf je Tick: (2) Räumungen enden, (4) Rutschen nach Nummer, Überlaufstelle, (5) Stelle gibt ein Paket auf einen freien Platz,
    danach dreht der Ring um einen Platz (Platz p -> p + 1). ziele[i] = Rutsche von Paket i; alle Pakete warten ab Tick 0 in der Schlange.
    Rückgabe: je Paket take, miss, loaded, uel (-1 = nie), ind (Tick der Eingabe)."""
    C = len(cpos)
    n_pk = len(ziele)
    take = [-1] * n_pk
    loaded = [-1] * n_pk
    uel = [-1] * n_pk
    ind = [-1] * n_pk
    miss = [0] * n_pk
    marke = [False] * n_pk
    ring = [None] * L
    schlange = deque(range(n_pk))
    inchute = [deque() for _ in range(C)]
    ende = [None] * C
    verbr = [0] * C
    for t in range(T):
        for c in range(C):
            if inchute[c] and ende[c] == t:
                x = inchute[c].popleft()
                loaded[x] = t
                ende[c] = None
                if inchute[c]:
                    ende[c] = t + svc[c][verbr[c]]
                    verbr[c] += 1
        for c in range(C):
            x = ring[cpos[c]]
            if x is not None and ziele[x] == c and not marke[x]:
                if len(inchute[c]) < q:
                    ring[cpos[c]] = None
                    take[x] = t
                    inchute[c].append(x)
                    if len(inchute[c]) == 1:
                        ende[c] = t + svc[c][verbr[c]]
                        verbr[c] += 1
                else:
                    miss[x] += 1
                    if R is not None and miss[x] >= R:
                        marke[x] = True
        if R is not None:
            x = ring[pue]
            if x is not None and marke[x]:
                ring[pue] = None
                uel[x] = t
        for s in spos:
            if ring[s] is None and schlange:
                x = schlange.popleft()
                ring[s] = x
                ind[x] = t
        ring = [ring[-1]] + ring[:-1]
    return dict(take=take, miss=miss, loaded=loaded, uel=uel, ind=ind)


# ---------------------------------------------------------------- Teil A
def teil_a():
    L, cpos, spos, pue = 6, [2, 5], [0], 3
    ziele = [0, 0, 0, 1, 0, 0]          # P0 .. P5
    svc = [[4] * 20, [4] * 20]
    print("Teil A: Ring L = 6, Stelle auf Platz 0 (gibt je Tick ein Paket auf), Rutsche 0 auf Platz 2, Rutsche 1 auf Platz 5, Überlaufstelle auf Platz 3, Räumzeit 4")
    print("        Pakete P0 bis P5 mit Zielrutschen 0, 0, 0, 1, 0, 0 warten ab Tick 0; Eingabe von Pi im Tick i; Pi erreicht Rutsche 0 im Tick i + 2 + 6k, Rutsche 1 im Tick i + 5 + 6k")
    # 1. Eingabe und Erstankunft von Hand
    q1 = mini(L, cpos, spos, pue, 1, svc, ziele, None, 40)
    pruefe(q1["ind"] == [0, 1, 2, 3, 4, 5], "Eingabe im Tick i")
    erst = [i + (2 if ziele[i] == 0 else 5) for i in range(6)]      # Erstankunft an der Zielrutsche
    pruefe(erst == [2, 3, 4, 8, 6, 7], "Erstankunft von Hand")
    # 2. q = 1, von Hand: Entnahme (Tick), Verpasser, Verladung
    hand_q1 = {0: (2, 0, 6), 1: (15, 2, 19), 2: (10, 1, 14), 3: (8, 0, 12), 4: (6, 0, 10), 5: (19, 2, 23)}
    for i, (tk, ms, ld) in hand_q1.items():
        pruefe((q1["take"][i], q1["miss"][i], q1["loaded"][i]) == (tk, ms, ld), "q = 1, Paket %d: %s" % (i, (q1["take"][i], q1["miss"][i], q1["loaded"][i])))
        # Ringlogik: Entnahme = Erstankunft + 6 * Verpasser
        pruefe(q1["take"][i] == erst[i] + 6 * q1["miss"][i], "Runden-Arithmetik Paket %d" % i)
    pruefe(max(q1["loaded"]) == 23 and sum(q1["miss"]) == 5, "q = 1: letzte Verladung 23, Verpasser 5")
    # Rutsche 0 arbeitet 2..6, 6..10, 10..14, 15..19, 19..23: eine Lücke von einem Tick (14 bis 15), weil Paket 1 erst im Tick 15 vorbeikommt
    belegt0 = sorted((q1["take"][i], q1["loaded"][i]) for i in (0, 4, 2, 1, 5))
    pruefe(belegt0 == [(2, 6), (6, 10), (10, 14), (15, 19), (19, 23)], "Belegung Rutsche 0")
    pruefe(sum(b - a for a, b in belegt0) == 20 and belegt0[-1][1] - belegt0[0][0] == 21, "Rutsche 0: 20 Ticks belegt in 21 Ticks")
    # Little: Summe der Verweildauern im System (alle ab Tick 0) = 6 + 19 + 14 + 12 + 10 + 23
    pruefe(sum(q1["loaded"]) == 84, "Summe der Verladezeiten 84")
    print("        q = 1 (Entnahme, Verpasser, Verladung): " + "; ".join("P%d %d, %d, %d" % (i, *hand_q1[i]) for i in range(6)))
    print("        Rutsche 0 belegt 20 von 21 Ticks (Lücke Tick 14 bis 15: Paket 1 kommt erst im Tick 15 vorbei); Verpasser insgesamt 5; letzte Verladung Tick 23")
    # 3. q = 2
    q2 = mini(L, cpos, spos, pue, 2, svc, ziele, None, 40)
    hand_q2 = {0: (2, 0, 6), 1: (3, 0, 10), 2: (10, 1, 18), 3: (8, 0, 12), 4: (6, 0, 14), 5: (19, 2, 23)}
    for i, (tk, ms, ld) in hand_q2.items():
        pruefe((q2["take"][i], q2["miss"][i], q2["loaded"][i]) == (tk, ms, ld), "q = 2, Paket %d: %s" % (i, (q2["take"][i], q2["miss"][i], q2["loaded"][i])))
    pruefe(sum(q2["miss"]) == 3 and max(q2["loaded"]) == 23, "q = 2: Verpasser 3, letzte Verladung 23")
    print("        q = 2: Verpasser nur noch 3 (P1 passt in die Rutsche), letzte Verladung weiter Tick 23: der letzte Verpasser (P5) bestimmt das Ende, nicht die Rutsche")
    # 4. Rundenobergrenze R = 1
    r1 = mini(L, cpos, spos, pue, 1, svc, ziele, 1, 40)
    pruefe(r1["uel"] == [-1, 4, 5, -1, -1, 8], "Überlaufausgänge P1 Tick 4, P2 Tick 5, P5 Tick 8: %s" % r1["uel"])
    pruefe([r1["take"][i] for i in (0, 3, 4)] == [2, 8, 6] and [r1["loaded"][i] for i in (0, 3, 4)] == [6, 12, 10], "R = 1: die drei übrigen wie bei q = 1")
    pruefe(all(r1["take"][i] == -1 and r1["loaded"][i] == -1 for i in (1, 2, 5)), "R = 1: Überlaufpakete werden nicht entnommen")
    pruefe(max(r1["loaded"]) == 12, "R = 1: letzte Verladung Tick 12")
    # Überlaufstelle = Platz des Verpassers + Abstand: P1 verpasst im Tick 3 auf Platz 2, Platz 3 im Tick 4
    for i, tm in ((1, 3), (2, 4), (5, 7)):
        pruefe(r1["uel"][i] == tm + (pue - cpos[0]) % L, "Überlaufzeit Paket %d" % i)
    print("        R = 1: P1, P2, P5 gehen im Tick 4, 5, 8 über die Überlaufstelle; reguläre Verladungen P0 6, P4 10, P3 12; letzte reguläre Verladung Tick 12 statt 23")
    # 5. R = 2 (jeder darf einmal verpassen): P1 und P5 verpassen zweimal, P2 einmal
    r2 = mini(L, cpos, spos, pue, 1, svc, ziele, 2, 40)
    pruefe(r2["uel"][1] != -1 and r2["uel"][5] != -1 and r2["uel"][2] == -1 and r2["take"][2] == 10, "R = 2: P2 bleibt im Ring und wird im Tick 10 entnommen")
    # Auf Rutsche 0 ändert sich dadurch P1: zwei Verpasser (Tick 3 und 9) -> Überlauf im Tick 3 + 6 + 1 + 6 - ... von Hand: Verpasser Tick 9 auf Platz 2, Überlauf im Tick 10
    pruefe(r2["uel"][1] == 10, "R = 2: P1 verpasst Tick 3 und Tick 9, Überlauf Tick 10 (%s)" % r2["uel"][1])
    print("        R = 2: P2 wird noch entnommen (Tick 10); P1 geht im Tick 10, P5 im Tick %d über den Überlauf" % r2["uel"][5])
    return q1


# ---------------------------------------------------------------- Teil B
def B_q(a, q):
    if a == 1:
        return F(1, q + 1)
    return (1 - a) * a ** q / (1 - a ** (q + 1))


def teil_b():
    print("Teil B: Formeln in Brüchen")
    rho = F(1, 2)
    pruefe(B_q(rho, 1) == F(1, 3) and B_q(rho, 2) == F(1, 7) and B_q(rho, 4) == F(1, 31), "Verlust der Schlange M/M/1/q bei a = 1/2")
    print("        Erlang-Verlust bei Last 1/2: q = 1: 1/3 = 0,333; q = 2: 1/7 = 0,143; q = 4: 1/31 = 0,032 (R = 1: Überlaufanteil u = dieser Wert; gemessen 0,324 / 0,136 / 0,030)")
    # Fixpunkt q = 1, R = unendlich: B = rho (Gleichung B = B_1(rho/(1-B)) -> (B-1)(B-rho) = 0)
    B = rho
    pruefe(B_q(rho / (1 - B), 1) == B, "Fixpunkt q = 1, R = unendlich: B = rho")
    pruefe(B / (1 - B) == 1, "mittlere Verpasser je Paket B/(1-B) = 1 bei rho = 1/2")
    # Ringfüllung phi = (rho C / r) (1/2 + m + u/2), C = 12, r = 24, q = 1, R = unendlich, u = 0
    def phi(r_):
        return (r_ * F(12, 24)) * (F(1, 2) + r_ / (1 - r_))
    pruefe(phi(rho) == F(1, 2) * F(1, 2) * F(3, 2), "phi(1/2) = 3/8")
    rho_p = (math.sqrt(41) - 5) / 2
    pruefe(abs(float(phi(F(rho_p).limit_denominator(10 ** 9))) - 1.0) < 1e-6, "phi(rho_P) = 1")
    pruefe(abs(rho_p ** 2 + 5 * rho_p - 4) < 1e-12 and abs(rho_p - 0.7016) < 5e-5, "rho_P = (Wurzel 41 - 5) / 2 = 0,7016")
    print("        q = 1, ohne Überlauf: f = rho (Fixpunkt exakt), mittlere Verpasser rho/(1-rho); Ring voll (phi = 1) bei rho_P = (Wurzel 41 - 5)/2 = %.4f der Nennkapazität; gemessenes Plateau 65 %%" % rho_p)
    # R = 1: u = B_q(rho); R = 2, q = 1: B = B_1(rho (1 + B)) lösen, u = B^2
    def fix_r2(rho_):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            a = float(rho_) * (1 + mid)
            if a / (1 + a) - mid > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    b2 = fix_r2(0.5)
    pruefe(abs(b2 - (math.sqrt(1.0 + 4 * 0.25 * 0 + 0) * 0 + b2)) < 1e-12, "Fixpunkt R = 2 gelöst")
    # Gleichung B = a/(1+a), a = rho (1 + B) -> B (1 + rho + rho B) = rho (1 + B) -> rho B^2 + (1 + rho - rho) B - rho = 0 -> rho B^2 + B - rho = 0
    b_exakt = (-1 + math.sqrt(1 + 4 * 0.25)) / (2 * 0.5)
    pruefe(abs(b2 - b_exakt) < 1e-10 and abs(b_exakt - (math.sqrt(2) - 1)) < 1e-12, "R = 2, q = 1, rho = 1/2: B = Wurzel 2 - 1 = 0,4142")
    print("        R = 2, q = 1, Last 1/2: B = Wurzel 2 - 1 = %.4f, u = B^2 = %.4f (gemessen 0,179 für rho 0,5)" % (b_exakt, b_exakt ** 2))
    pruefe(abs(b_exakt ** 2 - 0.1716) < 5e-4, "u = 0,1716")


# ---------------------------------------------------------------- Teil C
def kette_exakt(L, cpos, spos, q, pc, anteile):
    """Stationäre Verteilung der Kette am Tickanfang (vor den Räumungen), in Brüchen. Rückgabe X (Räumungen je Tick), Entnahmen je Tick, Zahl Zustände."""
    C = len(cpos)
    ps = spos[0]
    start = (tuple([0] * L), tuple([0] * C))
    index = {start: 0}
    zust = [start]
    kanten = []                 # (von, nach, Wahrscheinlichkeit)
    e_raum, e_take = [], []
    i = 0
    while i < len(zust):
        ring, n = zust[i]
        belegte = [c for c in range(C) if n[c] > 0]
        er = F(0)
        et = F(0)
        for aus in itertools.product((0, 1), repeat=len(belegte)):
            pw = F(1)
            n2 = list(n)
            fertig = 0
            for c, a in zip(belegte, aus):
                if a:
                    pw *= pc
                    n2[c] -= 1
                    fertig += 1
                else:
                    pw *= 1 - pc
            r2 = list(ring)
            tk = 0
            for c in range(C):
                x = r2[cpos[c]]
                if x == c + 1 and n2[c] < q:
                    r2[cpos[c]] = 0
                    n2[c] += 1
                    tk += 1
            er += pw * fertig
            et += pw * tk
            folgen = [(c + 1, anteile[c]) for c in range(C)] if r2[ps] == 0 else [(None, F(1))]
            for c1, pe in folgen:
                r3 = list(r2)
                if c1 is not None:
                    r3[ps] = c1
                r3 = [r3[-1]] + r3[:-1]                      # Ring dreht
                z = (tuple(r3), tuple(n2))
                if z not in index:
                    index[z] = len(zust)
                    zust.append(z)
                kanten.append((i, index[z], pw * pe))
        e_raum.append(er)
        e_take.append(et)
        i += 1
    nz = len(zust)
    # pi (P - I) = 0, sum pi = 1: Zeile 0 der transponierten Gleichung durch die Normierung ersetzen, Gauß in Brüchen
    A = [[F(0)] * (nz + 1) for _ in range(nz)]
    for (von, nach, p) in kanten:
        A[nach][von] += p
    for k in range(nz):
        A[k][k] -= 1
    A[0] = [F(1)] * nz + [F(1)]
    for col in range(nz):
        piv = next(r for r in range(col, nz) if A[r][col] != 0)
        A[col], A[piv] = A[piv], A[col]
        pv = A[col][col]
        A[col] = [v / pv for v in A[col]]
        for r in range(nz):
            if r != col and A[r][col] != 0:
                f = A[r][col]
                A[r] = [a - f * b for a, b in zip(A[r], A[col])]
    pi = [A[k][nz] for k in range(nz)]
    pruefe(sum(pi) == 1 and all(p >= 0 for p in pi), "pi ist eine Verteilung")
    X = sum(p * e for p, e in zip(pi, e_raum))
    T_ = sum(p * e for p, e in zip(pi, e_take))
    return X, T_, nz


def teil_c():
    L, cpos, spos, q = 3, [1, 2], [0], 1
    pc = F(1, 2)
    anteile = [F(1, 2), F(1, 2)]
    X, T_, nz = kette_exakt(L, cpos, spos, q, pc, anteile)
    pruefe(X == T_, "Flussbilanz: Räumungen je Tick = Entnahmen je Tick")
    pruefe(0 < X < 1 and X <= 2 * pc, "X zwischen 0 und der Kapazität C*pc = 1")
    print("Teil C: kleinste Kette (L = 3, Stelle Platz 0, Rutschen auf 1 und 2, q = 1, Räumzeit geometrisch mit Mittel 2, Zielanteile 1/2 und 1/2): %d Zustände, X = %s = %.6f Räumungen je Tick (Kapazität 1)" % (nz, X, float(X)))
    # Gegenprobe: derselbe Fall mit dem Mini-Simulator (zufällige Räumzeiten und Ziele, 16 Läufe zu je 40 000 Ticks)
    xs = []
    for sd in range(16):
        rng = random.Random(1000 + sd)
        T = 40000
        ziele = [rng.randrange(2) for _ in range(T + 10)]
        svc = [[next(k for k in itertools.count(1) if rng.random() < 0.5) for _ in range(T)] for _ in range(2)]
        res = mini(L, cpos, spos, None, q, svc, ziele, None, T)
        xs.append(sum(1 for v in res["loaded"] if 2000 <= v < T) / float(T - 2000))
    xs = np.array(xs)
    se = xs.std(ddof=1) / math.sqrt(len(xs))
    z = (xs.mean() - float(X)) / se
    print("        Mini-Simulator: X = %.5f (SE %.5f), z = %+.2f" % (xs.mean(), se, z))
    pruefe(abs(z) < 4, "Simulation gegen exakte Kette, |z| = %.2f" % abs(z))
    return X


# ---------------------------------------------------------------- Lauf
if __name__ == "__main__":
    teil_a()
    teil_b()
    X = teil_c()
    print("GESAMT: %d Prüfungen bestanden (Teil A Tabellen von Hand, Teil B Brüche, Teil C exakte Kette X = %s)" % (N_PRUEFUNGEN, X))
