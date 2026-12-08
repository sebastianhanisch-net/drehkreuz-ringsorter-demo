"""Abgleichs-Konfigurationen des Kerns: Erzeugung (deterministisch), Lauf einer Konfiguration und die kanonische Textform der Hashes (sprachunabhängig, siehe KERN.md Abschnitt 9)."""

import hashlib

import rsr_algorithm as A
import rsr_constants as C
import rsr_scenario as S
from rsr_rng import SplitMix64

BLOCK_SEED = 32000          # Zufalls-Seeds der Abgleichs-Konfigurationen: 32000 + Nummer (nicht im Block 12400 bis 12499)
GENERATOR_SEED = 31999      # Strom für die Auswahl der Konfigurationen
ANZAHL = 220
KAPPE = 100000
MODI = (["offen"] * 100) + (["bis_leer"] * 50) + (["saturiert"] * 40) + (["start_voll"] * 30)
UNENDLICH = C.UNENDLICH


def _wahl(rng, werte):
    return werte[rng.below(len(werte))]


def erzeuge_konfigs(n: int = ANZAHL) -> list:
    rng = SplitMix64(GENERATOR_SEED)
    modi = list(MODI) + ["offen"] * max(0, n - len(MODI))
    out = []
    for i in range(n):
        modus = modi[i]
        while True:
            q = _wahl(rng, (1, 2, 3, 4, UNENDLICH) if modus != "start_voll" else (1, 2, 3, 4))
            c = dict(id=i, modus=modus, L=_wahl(rng, (30, 60, 120, 240)), k=_wahl(rng, (1, 2, 3, 4, 6)), g=_wahl(rng, (1, 4)), q=q,
                     r=_wahl(rng, (12, 16, 24, 32)), art=_wahl(rng, (C.ART_GEO, C.ART_KONSTANT)), s=_wahl(rng, (0.0, 0.5, 1.0)),
                     rho=None if modus == "saturiert" else round(0.4 + 0.9 * rng.random(), 2), T=_wahl(rng, (600, 1000, 1500)) if modus != "bis_leer" else 800,
                     seed=BLOCK_SEED + i)
            c["warm"] = c["T"] // 5
            try:
                S.orte_ring(c["L"], C.C_RUTSCHEN, c["k"])
            except ValueError:
                continue
            break
        out.append(c)
    # zehn kurze Läufe mit vollständigen Zeitstempeln im Erwartungswert
    for i in range(10):
        out[i].update(modus="offen", L=30, k=_wahl(rng, (1, 2, 4)), T=150, warm=30, rho=round(0.6 + 0.08 * i, 2), q=(1, 2, 1, 3, 2, 1, 4, 2, 1, UNENDLICH)[i], kurz=True)
        S.orte_ring(out[i]["L"], C.C_RUTSCHEN, out[i]["k"])
    return out


def rechne(c: dict) -> dict:
    """Läuft eine Konfiguration; Rückgabe: E, par, res."""
    par = S.par_ring(c["L"], c["k"], c["g"], c["q"])
    w = S.gewichte(c["s"])
    a = S.zuordnung_g(w)
    if c["modus"] == "saturiert":
        E = S.eingaben_saturiert(c["seed"], T=c["T"], assign=a, w=w, r=c["r"], art=c["art"])
    else:
        lam = S.last_zu_rate(c["rho"], c["r"], S.max_anteil(a, w))
        E = S.eingaben_offen(c["seed"], T=c["T"], lam=lam, assign=a, w=w, r=c["r"], art=c["art"])
    bis_leer = c["modus"] == "bis_leer"
    res = A.lauf(E, par, c["T"], warm=c["warm"], bis_leer=bis_leer, kappe=KAPPE if bis_leer else None, saturiert=c["modus"] == "saturiert", start_voll=c["modus"] == "start_voll")
    return {"E": E, "par": par, "res": res, "assign": a, "w": w}


def _liste(name, xs):
    return name + ":" + ",".join(str(int(x)) for x in xs)


def text_eingaben(E: dict, n_svc: int = 60) -> str:
    teile = [_liste("arr", E["arr"]), _liste("ziel", E["ziel"]), _liste("chute", E["chute"])]
    teile += [_liste("svc%d" % c, [E["svc"][c][i] for i in range(n_svc)]) for c in range(len(E["svc"]))]
    return ";".join(teile)


def text_ergebnis(res: dict) -> str:
    teile = [_liste(n, res[n]) for n in ("ind", "disc", "loaded", "miss", "stat")]
    teile += ["fenster:%d" % res["fenster"], "summe_n:%d" % res["summe_n"], "t_ende:%d" % res["t_ende"], "in_ring:%d" % res["in_ring"], "queue:%d" % res["queue"],
              _liste("n_rutsche", res["n_rutsche"]), "insys:%d" % res["insys"], "leer:%d" % (1 if res["leer"] else 0)]
    return ";".join(teile)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def erwartung(c: dict) -> dict:
    r = rechne(c)
    res, E = r["res"], r["E"]
    e = dict(id=c["id"], pakete=len(res["ind"]), cpos=r["par"]["cpos"], spos=r["par"]["spos"], zuordnung=r["assign"], hash_eingaben=sha(text_eingaben(E)), hash_ergebnis=sha(text_ergebnis(res)),
             fenster=res["fenster"], summe_n=res["summe_n"], t_ende=res["t_ende"], in_ring=res["in_ring"], queue=res["queue"], verpasser=sum(res["miss"]),
             verladen=sum(1 for x in res["loaded"] if x >= 0))
    if c.get("kurz"):
        e["zeitstempel"] = {n: list(res[n]) for n in ("ind", "disc", "loaded", "miss", "stat")}
        e["ankuenfte"] = list(E["arr"])
        e["ziele"] = list(E["ziel"])
    return e
