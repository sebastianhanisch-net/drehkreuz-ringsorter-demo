"""Szenario des Ringsorters: Orte am Ring, Zielgewichte, Zuordnung Ziel → Rutsche (Regel G mit Zählgrenze), Zufallsströme und alle Zufallseingaben eines Laufs.

Alles ist ganzzahlig oder in IEEE-Grundrechenarten gerechnet (kein `log`, kein `pow` der C-Bibliothek in den Zufallseingaben), damit dieselben Zufalls-Seeds auf
jeder Plattform dieselben Eingaben liefern (DEMO-PLAYBOOK §5). Die vollständige Beschreibung steht in KERN.md; der Code ist nur eine Umsetzung davon.
Modellannahmen, keine Branchendaten."""

import decimal
from bisect import bisect_left, bisect_right

import rsr_constants as C
from rsr_rng import SplitMix64


# ------------------------------------------------------------------------------------------------------------------------------------ Orte
def orte_ring(L: int, rutschen: int = C.C_RUTSCHEN, k: int = C.K_STELLEN):
    """Stelle j bei ⌊j·L/k⌋; Rutsche c bei ⌊c·L/C⌋ + a mod L, a der erste Wert aus (2, 1, 3, 4, 5), bei dem alle Rutschenorte verschieden sind und keine Stelle treffen.
    Für L = 60, C = 12, k = 4 ist das der Standardring: Rutschen 5c + 2, Stellen 0, 15, 30, 45."""
    if k < 1 or rutschen < 1 or L < rutschen + k:
        raise ValueError(f"Ring mit L = {L} Plätzen hat keinen Platz für {rutschen} Rutschen und {k} Stellen")
    spos = [(j * L) // k for j in range(k)]
    for a in (2, 1, 3, 4, 5):
        cpos = [((c * L) // rutschen + a) % L for c in range(rutschen)]
        if len(set(cpos)) == rutschen and not set(cpos) & set(spos):
            return cpos, spos
    raise ValueError(f"keine kollisionsfreie Anordnung der Rutschen und Stellen für L = {L}, C = {rutschen}, k = {k}")


def kleinster_ring(rutschen: int = C.C_RUTSCHEN, k: int = C.K_STELLEN) -> int:
    """Kleinstes L, für das `orte_ring` eine kollisionsfreie Anordnung findet."""
    L = rutschen + k
    while True:
        try:
            orte_ring(L, rutschen, k)
            return L
        except ValueError:
            L += 1


def par_ring(L: int = C.L_STANDARD, k: int = C.K_STELLEN, g: int = C.G_ABSTAND, q: int = 1, rutschen: int = C.C_RUTSCHEN) -> dict:
    """Parameter einer Anlage mit den Orten nach `orte_ring`; q = C.UNENDLICH für unbegrenzte Rutschen."""
    cpos, spos = orte_ring(L, rutschen, k)
    return {"L": L, "C": rutschen, "k": k, "g": g, "q": q, "cpos": cpos, "spos": spos}


# ------------------------------------------------------------------------------------------------------------------------------------ Zufallsströme
def strom(seed: int, zweck: int, nr: int = 0) -> SplitMix64:
    """Ein eigener Strom je (Zufalls-Seed, Zweck, Nummer): jeder Schritt läuft durch den Mischer von SplitMix64, danach ein SplitMix64 mit dem Ergebnis als Zustand."""
    s0 = SplitMix64(seed).next_u64()
    s1 = SplitMix64(s0 ^ (zweck & ((1 << 64) - 1))).next_u64()
    s2 = SplitMix64(s1 ^ (nr & ((1 << 64) - 1))).next_u64()
    return SplitMix64(s2)


# ------------------------------------------------------------------------------------------------------------------------------------ Ziele und Zuordnung
_CTX = decimal.Context(prec=45)


def gewichte(s: float, D: int = C.D_ZIELE) -> list:
    """Zielgewichte ∝ 1/(d+1)^s (s = 0 gleichverteilt), auf Summe 1 normiert. Die Potenz rechnet mit `decimal` (auf jeder Plattform dieselben Bits, auch für s ≠ 0 und 0,5)."""
    if s == 0:
        roh = [1.0] * D
    else:
        ds = decimal.Decimal(repr(float(s)))
        roh = [float(_CTX.divide(decimal.Decimal(1), _CTX.power(decimal.Decimal(d + 1), ds))) for d in range(D)]
    summe = 0.0
    for x in roh:
        summe += x
    return [x / summe for x in roh]


def zuordnung_g(w: list, rutschen: int = C.C_RUTSCHEN, zaehlgrenze: int = C.ZAEHLGRENZE) -> list:
    """Regel G: Longest-Processing-Time-Aufteilung mit Zählgrenze. Ziele nach (−Gewicht, Zielnummer) absteigend; jedes Ziel zur Rutsche mit der kleinsten bisherigen Last
    unter den Rutschen mit weniger als `zaehlgrenze` Zielen; Gleichstand: kleinste Rutschennummer. Rückgabe: Rutsche je Ziel."""
    D = len(w)
    if zaehlgrenze * rutschen < D:
        raise ValueError("Zählgrenze mal Rutschenzahl ist kleiner als die Zielzahl")
    last = [0.0] * rutschen
    zahl = [0] * rutschen
    res = [0] * D
    for d in sorted(range(D), key=lambda d: (-w[d], d)):
        c = min((c for c in range(rutschen) if zahl[c] < zaehlgrenze), key=lambda c: (last[c], c))
        res[d] = c
        last[c] += w[d]
        zahl[c] += 1
    return res


def max_anteil(assign: list, w: list, rutschen: int = C.C_RUTSCHEN) -> float:
    """Größter Anteil einer Rutsche an allen Paketen."""
    last = [0.0] * rutschen
    for d, c in enumerate(assign):
        last[c] += w[d]
    return max(last)


def last_zu_rate(rho_b: float, r: float, m: float) -> float:
    """Ankunftsrate λ (Pakete je Tick) aus der Last ρ_b der am stärksten belasteten Rutsche: ρ_b = λ · m · r."""
    return rho_b / (r * m)


# ------------------------------------------------------------------------------------------------------------------------------------ Räumzeiten
_TABELLEN: dict = {}


def _schwellen(r: float) -> list:
    """Aufsteigende Tabelle −(1 − 1/r)^k, k = 0, 1, …, bis (1 − 1/r)^k < 2^−54; nur Multiplikationen (IEEE, plattformgleich)."""
    if r not in _TABELLEN:
        qq = 1.0 - 1.0 / r
        t, tab = 1.0, [-1.0]
        while True:
            t = t * qq
            tab.append(-t)
            if t < 2.0 ** -54:
                break
        _TABELLEN[r] = tab
    return _TABELLEN[r]


class RaeumFolge:
    """Folge der Räumzeiten einer Rutsche (Ganzzahlen ≥ 1), bei Bedarf erzeugt; die n-te Räumzeit hängt nur von (Zufalls-Seed, Rutsche, r, Art) und n ab.
    `geo`: geometrisch mit Mittel r: Anzahl der k ≥ 0 mit u < (1 − 1/r)^k bei einer Gleichverteilten u. `det`: immer r."""

    def __init__(self, seed: int, c: int, r: float, art: str):
        if art not in (C.ART_GEO, C.ART_KONSTANT):
            raise ValueError(art)
        if r < 1:
            raise ValueError("Mittlere Räumzeit mindestens 1 Tick")
        self.art, self.r = art, r
        self.rng = strom(seed, C.ZW_RAEUMZEIT, c) if art == C.ART_GEO else None
        self.werte: list = []
        self.tab = _schwellen(r) if art == C.ART_GEO else None
        self.konst = int(r) if art == C.ART_KONSTANT else None
        if art == C.ART_KONSTANT and self.konst != r:
            raise ValueError("Konstante Räumzeit braucht ganzzahliges r")

    def __getitem__(self, n: int) -> int:
        if self.art == C.ART_KONSTANT:
            return self.konst
        werte = self.werte
        while len(werte) <= n:
            werte.append(bisect_left(self.tab, -self.rng.random()))
        return werte[n]


def raeumzeiten(seed: int, rutschen: int, r: float, art: str) -> list:
    return [RaeumFolge(seed, c, r, art) for c in range(rutschen)]


# ------------------------------------------------------------------------------------------------------------------------------------ Eingaben eines Laufs
_POISSON: dict = {}


def poisson_summen(lam: float) -> list:
    """Summenverteilung der Poisson-Verteilung mit Mittel λ als Liste c_0 ≤ c_1 ≤ …; p_0 = e^−λ aus `decimal` (45 Stellen, einmal auf double gerundet),
    p_k = p_{k−1}·λ/k und c_k = c_{k−1} + p_k in IEEE-Arithmetik; die Liste endet, sobald c_k ≥ 1 − 2^−53 gilt (höchstens 2 000 Einträge)."""
    if lam not in _POISSON:
        p = float(_CTX.exp(-decimal.Decimal(lam)))
        c, tab, k = p, [p], 0
        while c < 1.0 - 2.0 ** -53 and k < 2000:
            k += 1
            p = p * lam / k
            c = c + p
            tab.append(c)
        _POISSON[lam] = tab
    return _POISSON[lam]


def ankuenfte(seed: int, lam: float, T: int) -> list:
    """Poisson-Ankünfte als Ticks: je Tick 0 … T−1 eine Gleichverteilte u des Stroms (Zufalls-Seed, Zweck 1, Nummer 0); die Zahl der Ankünfte im Tick ist die Zahl der Werte
    der Summenverteilung ≤ u (Inversion). Das ist die Verteilung der abgerundeten Ankunftszeiten eines Poisson-Prozesses mit Rate λ je Tick. Bei gleichem Zufalls-Seed
    ist die Zahl der Ankünfte in jedem Tick mit λ nicht fallend (gekoppelte Läufe für verschiedene Lasten)."""
    rng = strom(seed, C.ZW_ANKUNFT, 0)
    tab = poisson_summen(lam)
    arr = []
    for t in range(T):
        n = bisect_right(tab, rng.random())
        if n:
            arr.extend([t] * n)
    return arr


def ziele(seed: int, n: int, w: list) -> list:
    """Zielnummern der Pakete 0 … n−1: je Paket eine Gleichverteilte, Zielnummer = Zahl der Summenwerte ≤ u (am Ende begrenzt)."""
    rng = strom(seed, C.ZW_ZIEL, 0)
    cum, s = [], 0.0
    for x in w:
        s += x
        cum.append(s)
    letzte = len(w) - 1
    return [min(bisect_right(cum, rng.random()), letzte) for _ in range(n)]


def eingaben_offen(seed: int, *, T: int, lam: float, assign: list, w: list, r: float = C.R_STANDARD, art: str = C.ART_GEO, rutschen: int = C.C_RUTSCHEN) -> dict:
    """Alle Zufallseingaben eines offenen Laufs: arr (Ankunftstick je Paket), ziel, chute (Rutsche je Paket), svc (Räumzeitfolgen je Rutsche)."""
    arr = ankuenfte(seed, lam, T)
    zl = ziele(seed, len(arr), w)
    return {"arr": arr, "ziel": zl, "chute": [assign[d] for d in zl], "svc": raeumzeiten(seed, rutschen, r, art)}


def eingaben_saturiert(seed: int, *, T: int, assign: list, w: list, r: float, art: str = C.ART_GEO, rutschen: int = C.C_RUTSCHEN) -> dict:
    """Eingaben eines gesättigten Laufs (Schlange nie leer): T + 20 Pakete, keine Ankunftszeiten."""
    zl = ziele(seed, T + 20, w)
    return {"arr": [], "ziel": zl, "chute": [assign[d] for d in zl], "svc": raeumzeiten(seed, rutschen, r, art)}


def eingaben_fest(arr: list, chute: list, svc: list) -> dict:
    """Feste Eingaben (Handbeispiele, Tests): Räumzeiten je Rutsche als Liste, ihre Länge muss für den Lauf reichen."""
    return {"arr": list(arr), "ziel": list(chute), "chute": list(chute), "svc": svc}
