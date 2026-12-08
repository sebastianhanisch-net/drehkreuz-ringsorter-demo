"""Hilfen der Kern-Tests: Zufallskonfigurationen (mit SplitMix64, auf jeder Plattform gleich), Eingaben zu einer Konfiguration, Vergleich zweier Läufe."""

import functools
import hashlib

import rsr_algorithm as A
import rsr_constants as C
import rsr_pruefer as P
import rsr_scenario as S
from rsr_rng import SplitMix64

SCHLUESSEL = ("ind", "disc", "loaded", "miss", "stat", "fenster", "summe_n", "t_ende", "in_ring", "queue", "n_rutsche", "insys", "leer")


def wahl(rng, werte):
    return werte[rng.below(len(werte))]


def zufallskonfig(rng, T, q=None):
    """Eine gültige Konfiguration (Orte kollisionsfrei); ungültige Kombinationen werden übersprungen."""
    while True:
        cfg = dict(L=wahl(rng, (30, 60, 120, 240)), q=q if q is not None else 1 + rng.below(4), k=wahl(rng, (1, 2, 3, 4, 6)), g=wahl(rng, (1, 4)),
                   r=wahl(rng, (16, 24, 32)), art=wahl(rng, ("geo", "det")), s=wahl(rng, (0.0, 0.5, 1.0)), rho=0.4 + 0.9 * rng.random(), T=T)
        try:
            S.orte_ring(cfg["L"], 12, cfg["k"])
        except ValueError:
            continue
        return cfg


def par_zu(cfg, q=None):
    return S.par_ring(cfg["L"], cfg["k"], cfg["g"], cfg["q"] if q is None else q)


def eingaben_zu(cfg, seed):
    w = S.gewichte(cfg["s"])
    a = S.zuordnung_g(w)
    lam = S.last_zu_rate(cfg["rho"], cfg["r"], S.max_anteil(a, w))
    return S.eingaben_offen(seed, T=cfg["T"], lam=lam, assign=a, w=w, r=cfg["r"], art=cfg["art"])


def eingaben_saturiert_zu(cfg, seed):
    w = S.gewichte(cfg["s"])
    return S.eingaben_saturiert(seed, T=cfg["T"], assign=S.zuordnung_g(w), w=w, r=cfg["r"], art=cfg["art"])


def abweichungen(a, b, schluessel=SCHLUESSEL):
    return [k for k in schluessel if a[k] != b[k]]


def hash_eingaben(E, n_svc=60):
    """SHA-256 über Ankünfte, Ziele, Zielrutschen und die ersten n_svc Räumzeiten je Rutsche."""
    h = hashlib.sha256()
    h.update(repr(E["arr"]).encode())
    h.update(repr(E["ziel"]).encode())
    h.update(repr(E["chute"]).encode())
    h.update(repr([[E["svc"][c][i] for i in range(n_svc)] for c in range(len(E["svc"]))]).encode())
    return h.hexdigest()


@functools.lru_cache(maxsize=None)
def pruefer_richtige_laeufe(n_laeufe=150):
    """150 richtige Läufe (Zufalls-Seed 12470) durch den Protokollprüfer: (Zahl der Funde, Abdeckung je Prüfart). Abdeckung = wie viele Dinge (Pakete, Zeitstempel, Ticks) die Art angesehen hat.
    Gemeinsam für tests/test_pruefer.py und tests/test_claims.py (die README nennt die Zahlen)."""
    rng = SplitMix64(12470)
    funde, abdeckung = 0, dict.fromkeys(P.ARTEN, 0)
    for i in range(n_laeufe):
        cfg = zufallskonfig(rng, 2000)
        cfg["rho"] = 0.5 + 1.0 * rng.random()
        par = par_zu(cfg, q=C.UNENDLICH if i % 10 == 9 else cfg["q"])
        E = eingaben_zu(cfg, 5000 + i)
        bis_leer = i % 3 == 0
        res = A.lauf(E, par, cfg["T"], bis_leer=bis_leer, kappe=cfg["T"] + 100000)
        funde += len(P.pruefe(E, par, res))
        abdeckung["ZEIT"] += sum(1 for x in res["loaded"] if x >= 0)
        abdeckung["BILANZ"] += len(res["ind"])
        abdeckung["ORT"] += sum(1 for x in res["ind"] if x >= 0) + sum(res["miss"])
        abdeckung["TRAY"] += sum(1 for x in res["ind"] if x >= 0)
        abdeckung["BELEGUNG"] += sum(1 for x in res["disc"] if x >= 0)
        abdeckung["VERPASSER"] += sum(res["miss"])
        abdeckung["RAEUMZEIT"] += sum(1 for x in res["disc"] if x >= 0)
        abdeckung["STELLE"] += sum(1 for x in res["stat"] if x >= 0)
        abdeckung["REIHENFOLGE"] += sum(1 for x in res["ind"] if x >= 0)
        abdeckung["ARBEIT"] += cfg["T"] * cfg["k"]
        abdeckung["LITTLE"] += res["leer"]
    return funde, abdeckung
