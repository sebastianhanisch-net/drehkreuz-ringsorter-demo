"""Szene der Draufsicht: bildet das Protokoll eines Laufs (Zeitstempel je Paket) als JSON-Struktur ab, die `rsr_draufsicht.html` abspielt.

Die Szene rechnet nichts Neues. Sie liest nur die Zeitstempel (Ankunft, Eingabe, Entnahme, Verladung, Verpasser, Stelle) und leitet daraus ab, was sich aus ihnen
folgern lässt: den Platz eines Pakets auf dem Ring (der Ort ist im Tick t gleich (Platz + t) mod L), die Ticks seiner Vorbeifahrten an der vollen Rutsche (Verpasser:
Eingabe + Abstand zur Rutsche + k · L), den Beginn jeder Räumung (Maximum aus Entnahme und Verladung des Vorgängers, FIFO je Rutsche) und den Füllstand jeder Rutsche
am Ende jedes Ticks. Der Kern (`rsr_algorithm.py`, `rsr_scenario.py`) bleibt unverändert; alles Ganzzahlige, kein pow, exp oder log, daher auf jeder Plattform dieselbe Szene.

Alle Ticks der Szene sind Ticks des Laufs (nicht auf den Beginn des Ausschnitts bezogen). Der Ausschnitt ist [von, bis) mit bis = von + dauer; gezeigt werden die Stände am
Ende der Ticks von − 1 (Anfangsstand, alle Zähler 0) bis bis − 1. Ereignisse ab `bis` stehen nicht in der Szene (None), damit sie nicht von der Länge des Laufs abhängt.
Eine Szene aus einem kurzen Lauf (bis zum Tick `bis`) ist deshalb dieselbe wie die aus dem langen Lauf. Das Format steht in ANIMATION.md. Modellannahmen, keine Branchendaten."""

import hashlib
import json
from pathlib import Path

import rsr_algorithm as A
import rsr_constants as C
import rsr_scenario as S

VORLAGE = Path(__file__).resolve().parent / "rsr_draufsicht.html"
FORMAT = 1
SZENE_AB = C.WARM            # der Ausschnitt der App beginnt mit dem Messfenster
SZENE_DAUER = 300            # Ticks des Ausschnitts
UNBEGRENZT_AB = 1000000      # eine Rutschenkapazität ab diesem Wert gilt als unbegrenzt (der Kern setzt 1 000 000 000)


def _tick(x, bis):
    """Ereignistick des Protokolls (−1 = nie) als Szenentick: None, wenn nie oder erst ab `bis`."""
    return int(x) if 0 <= x < bis else None


def _im(von, bis, t):
    """Liegt das Ereignis im Ausschnitt [von, bis)?"""
    return t is not None and von <= t < bis


def raeumbeginne(res: dict, rutschen: int) -> list:
    """Beginn der Räumung je Paket (None = nicht bekannt): Maximum aus Entnahme und Verladung des Vorgängers in der FIFO-Liste der Rutsche (Reihenfolge der Entnahmen).
    Ist die Verladung des Vorgängers unbekannt (der Lauf endete vorher), beginnt auch diese Räumung nicht mehr im Protokoll."""
    n = len(res["disc"])
    rb = [None] * n
    je = [[] for _ in range(rutschen)]
    for i in range(n):
        if res["disc"][i] >= 0:
            je[res["chute_of"][i]].append(i)
    for liste in je:
        liste.sort(key=lambda i: res["disc"][i])
        vor = -1
        for i in liste:
            if vor is None:
                break
            rb[i] = max(res["disc"][i], vor)
            vor = res["loaded"][i] if res["loaded"][i] >= 0 else None
    return rb


def szene(par: dict, res: dict, von: int, dauer: int, kopf: dict = None) -> dict:
    """Szene für den Ausschnitt [von, von + dauer) aus dem Ergebnis `res` von `rsr_algorithm.lauf` (offener Lauf ohne vollen Start; bei einem gesättigten Lauf ist die Ankunft
    gleich der Eingabe). `kopf`: freie Angaben zur Einstellung (L, q, r, … werden aus `par` ergänzt); sie dienen nur der Anzeige."""
    if dauer < 1 or von < 0:
        raise ValueError("Ausschnitt: von ≥ 0 und dauer ≥ 1")
    L, rutschen, k, q = par["L"], par["C"], par["k"], par["q"]
    cpos, spos = list(par["cpos"]), list(par["spos"])
    bis = von + dauer
    n = len(res["ind"])
    arr = res["arr"]
    ind, disc, loaded, miss, stat, ziel = res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"], res["chute_of"]
    rb = raeumbeginne(res, rutschen)
    pakete = []
    for i in range(n):
        an = ind[i] if arr is None else arr[i]
        if an < 0 or an >= bis or (loaded[i] >= 0 and loaded[i] < von):
            continue
        ein = _tick(ind[i], bis)
        platz = stelle = None
        vp = []
        if ein is not None:
            stelle = int(stat[i])
            abstand = (cpos[ziel[i]] - spos[stelle]) % L
            if abstand == 0:
                raise ValueError("Paket %d: Stelle und Rutsche am selben Ort" % i)
            platz = (spos[stelle] - ein) % L
            if disc[i] >= 0 and disc[i] != ein + abstand + L * miss[i]:
                raise ValueError("Paket %d: Entnahme passt nicht zu Eingabe, Abstand und Verpassern" % i)
            vp = [t for t in (ein + abstand + L * j for j in range(miss[i])) if t < bis]
        pakete.append({"nr": i, "ziel": int(ziel[i]), "an": int(an), "ein": ein, "stelle": stelle, "platz": platz, "ab": _tick(disc[i], bis),
                       "rb": None if rb[i] is None or rb[i] >= bis else int(rb[i]), "ve": _tick(loaded[i], bis), "vp": vp})
    # Füllstand je Rutsche am Ende der Ticks von − 1 … bis − 1 (Index t − (von − 1)); Entnahmen vor dem Ausschnitt zählen zum Anfangsstand
    lang = dauer + 1
    diff = [[0] * (lang + 1) for _ in range(rutschen)]
    for p in pakete:
        for feld, vz in (("ab", 1), ("ve", -1)):
            t = p[feld]
            if t is not None:
                diff[p["ziel"]][max(0, t - (von - 1))] += vz
    fuell = []
    for c in range(rutschen):
        stand, zeile = 0, []
        for j in range(lang):
            stand += diff[c][j]
            zeile.append(stand)
        fuell.append(zeile)
    raeumer = [[] for _ in range(rutschen)]
    for p in pakete:
        if p["rb"] is not None:
            raeumer[p["ziel"]].append([p["rb"], p["ve"], p["nr"]])
    for liste in raeumer:
        liste.sort()
    unbegrenzt = q >= UNBEGRENZT_AB
    summe = {"aufgegeben": sum(_im(von, bis, p["ein"]) for p in pakete), "abgenommen": sum(_im(von, bis, p["ab"]) for p in pakete),
             "verpasser": sum(1 for p in pakete for t in p["vp"] if von <= t < bis), "verladen": sum(_im(von, bis, p["ve"]) for p in pakete),
             "rutschen_ticks_voll": 0 if unbegrenzt else sum(1 for c in range(rutschen) for j in range(1, lang) if fuell[c][j] >= q)}
    ende = {"schlange": sum(1 for p in pakete if p["ein"] is None), "ring": sum(1 for p in pakete if p["ein"] is not None and p["ab"] is None),
            "rutschen": [fuell[c][-1] for c in range(rutschen)]}
    kopf_aus = {"L": L, "C": rutschen, "k": k, "g": par["g"], "q": q, "unbegrenzt": unbegrenzt}
    kopf_aus.update(kopf or {})
    return {"format": FORMAT, "kopf": kopf_aus, "von": von, "bis": bis, "ring": {"L": L, "cpos": cpos, "spos": spos}, "pakete": pakete, "fuell": fuell, "raeumer": raeumer,
            "summe": summe, "ende": ende}


def szene_live(L: int, q: int, s: float, r: int, art: str, rho: float, seed: int, von: int = SZENE_AB, dauer: int = SZENE_DAUER) -> dict:
    """Rechnet den Lauf bis zum Ende des Ausschnitts (Ticks 0 … von + dauer − 1, Messfenster ab `von`) und baut die Szene daraus. Die Eingaben sind dieselben wie in
    `rsr_live.lauf_offen` (Orte, Zuordnung G, Poisson-Ankünfte mit Rate aus der Last, Räumzeitfolgen); ein längerer Lauf hat bis `bis` dieselben Zeitstempel."""
    bis = von + dauer
    w = S.gewichte(s)
    a = S.zuordnung_g(w)
    m = S.max_anteil(a, w)
    par = S.par_ring(L, C.K_STELLEN, C.G_ABSTAND, q)
    E = S.eingaben_offen(seed, T=bis, lam=S.last_zu_rate(rho, r, m), assign=a, w=w, r=r, art=art)
    res = A.lauf(E, par, bis, warm=von)
    kopf = {"r": r, "art": art, "s": s, "rho": rho, "seed": seed}
    return szene(par, res, von, dauer, kopf)


def szene_text(sz: dict) -> str:
    """Kanonische Textform der Szene (für Hash und Einbettung): Schlüssel sortiert, keine Leerzeichen."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht. `felder`: Liste von (Titel, Szene), ein oder zwei Felder. Nur selbst erzeugte Daten übergeben. `<` steht im Datenblock als JSON-Escape,
    damit kein Text den Block beenden kann."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
