"""Gespeicherte Messungen (`data/*.json`) für die App und die Claims-Tests: Bestätigungstabelle, Kernfragen, „Nicht bestätigt“ und Zugriff auf die vorgerechneten Kurven.

Alle Zahlen kommen aus den Dateien in `data/` (Vorrechnung mit `tools/rsr_make_*.py`); die Texte entstehen in den reinen Verdikt-Funktionen von `rsr_evaluation` oder hier aus den
Zahlen. Fest stehen nur die vorab gesetzten Bänder (BAU_HYPOTHESEN.md) und die Zahlen der Vormessung, die der Plan nennt (je mit Fundstelle). Die README nimmt Tabelle, Kernfragen
und „Nicht bestätigt“ wortgleich aus diesen Funktionen (tests/test_claims.py). Eine Plateauzahl steht immer mit L, r und der Räumzeitart. Modellannahmen, keine Branchendaten."""

import functools
import json
from pathlib import Path

import rsr_constants as C
import rsr_evaluation as ev
from rsr_evaluation import de

DATEN = Path(__file__).resolve().parent / "data"

# Vorab gesetzte Bänder (BAU_HYPOTHESEN.md, Zeile je Hypothese), Prozent der Nennkapazität 12/r, L = 60, r = 24 Ticks, geometrisch, gleichverteilte Ziele
BAND_A2 = {1: (63.0, 67.0), 2: (78.0, 82.5), 4: (84.0, 89.0)}
BAND_A5 = (97.0, 106.0)             # Plateau der heißesten Rutsche bei Zipf s = 0,5, Prozent ihrer Kapazität
BELEGT_A5 = 0.97
BAND_A6 = 0.88                      # Anteil „frei, Paket im Ring“ bei L ≥ 120, kleinster erlaubter Wert
OBERGRENZE_A6B = 0.02
BAND_A7 = (0.83, 0.95)
BAND_N1F = (4.0, 6.5)
SCHWELLE_A7 = 0.85
# Zahlen der Vormessung (aus der Planung vor dem Bau): A5 (q = 2 und q = 4 bei L = 30 / 60 / 120), A1b, die Verdikte der Pläne zu E2 und E3
VORMESSUNG_A5 = {2: (99.0, 100.2, 101.7), 4: (100.3, 100.9, 103.2)}
VORMESSUNG_F_SCHRITT = 0.095
PLAN_L960 = 93.4
PLAN_R48 = (84.3, 96.4)
PLAN_RAND = {1: (51.9, 74.7), 4: (77.0, 88.7)}
K_B_SCHWELLE = C.K_B_SPRUNG


@functools.lru_cache(maxsize=None)
def lade(name: str) -> dict:
    """Eine Datei aus data/ (Name mit oder ohne .json)."""
    return json.loads((DATEN / (name if name.endswith(".json") else name + ".json")).read_text(encoding="utf-8"))


def _vz(x: float, stellen: int = 1) -> str:
    """Zahl mit Vorzeichen (+ und −) und Dezimalkomma."""
    return ("+" if x >= 0 else "−") + de(abs(x), stellen)


def _pp(a: list) -> str:
    return " / ".join(de(x) for x in a)


# ---------------------------------------------------------------- Zugriff auf die Vorrechnung
def kurve_einstellung(L: int, q: int, s: float = 0.0):
    """Eintrag der Kurvenrechnung (kurve.json) für L, q und Zipf-Schiefe s (r = 24 Ticks, geometrisch), sonst None."""
    return next((e for e in lade("kurve")["auswertung"]["einstellungen"] if e["L"] == L and e["q"] == q and e["s"] == s), None)


def raeumer_zelle(art: str, q: int, r: int):
    """Eintrag der Räumzeitrechnung (raeumer.json, L = 60, gleichverteilte Ziele) für Art, q und r, sonst None."""
    return next((e for e in lade("raeumer")["auswertung"]["teil_a"] if e["art"] == art and e["q"] == q and e["r"] == r), None)


def vorgerechnet(L: int, q: int, s: float, r: int, art: str):
    """Die vorgerechnete Kurve für genau diese Einstellung: {lasten, x_pct, plateau, se, schranke, quelle} oder None, wenn für sie nichts vorgerechnet ist.
    r = 24 und geometrisch: kurve.json (17 Lasten); sonst L = 60 und s = 0 mit q aus 1, 2, 4: raeumer.json (8 Lasten)."""
    if r == C.R_STANDARD and art == C.ART_GEO:
        e = kurve_einstellung(L, q, s)
        if e is not None:
            return {"lasten": tuple(lade("kurve")["auswertung"]["lasten"]), "x_pct": e["kurve_x_pct"], "f": e["kurve_f"], "plateau": e["plateau"], "se": e["plateau_se"],
                    "schranke": e.get("schranke"), "quelle": "kurve"}
    if L == 60 and s == 0.0:
        z = raeumer_zelle(art, q, r)
        if z is not None:
            return {"lasten": tuple(lade("raeumer")["auswertung"]["lasten_a"]), "x_pct": z["kurve_x_pct"], "f": None, "plateau": z["plateau"], "se": z["plateau_se"],
                    "schranke": z.get("schranke"), "quelle": "raeumer"}
    return None


def plateau_je_l(q: int, r: int, art: str = C.ART_GEO) -> dict:
    """Plateau über L für feste q und r: {L: (Plateau, SE)}. r = 24: kurve.json (L = 30 bis 240); r = 12 und 48 (geometrisch): raeumer.json Teil b (acht Zufalls-Seeds)."""
    if r == C.R_STANDARD and art == C.ART_GEO:
        return {e["L"]: (e["plateau"], e["plateau_se"]) for e in lade("kurve")["auswertung"]["einstellungen"] if e["q"] == q and e["s"] == 0.0 and e["gruppe"] == "A"}
    b = next((e for e in lade("raeumer")["auswertung"]["teil_b"] if e["q"] == q and e["r"] == r), None)
    if b is None or art != C.ART_GEO:
        return {}
    return {int(L): (b["plateau"][L], b["plateau_se"][L]) for L in b["plateau"]}


def grosse_ringe() -> dict:
    """Plateau bei q = 4, r = 24 (geometrisch) über L = 30 bis 960: {L: (Plateau, SE)}; L = 480 und 960 aus ring.json."""
    out = dict(plateau_je_l(4, C.R_STANDARD))
    for e in lade("ring")["auswertung"]["grosse_ringe"]:
        out[e["L"]] = (e["plateau"], e["plateau_se"])
    return dict(sorted(out.items()))


def plateau_je_r(q: int, art: str) -> dict:
    """Plateau (Prozent der Nennkapazität) und absoluter Durchsatz über r bei L = 60: {r: (Plateau, SE, absolut)}."""
    return {r: (z["plateau"], z["plateau_se"], z["absolut"]) for r in C.R_WERTE for z in [raeumer_zelle(art, q, r)] if z is not None}


# ---------------------------------------------------------------- Zählungen
def kippen_zaehlung() -> dict:
    """K-a, K-b, K-c: Zahl der Treffer und der Einstellungen beziehungsweise Zellen. Gezählt werden **verschiedene Einstellungen** (L, q, s, r, Räumzeitart): die drei Einstellungen
    L = 60, r = 24, geometrisch, q = 1 / 2 / 4 stehen in der Kurvenrechnung und in der Räumzeitrechnung und zählen einmal; L = 240, q = 4 steht in der Kurven- und der Ringrechnung."""
    ka, kb, schluessel = 0, 0, set()
    for e in lade("kurve")["auswertung"]["einstellungen"]:
        schluessel.add((e["L"], e["q"], e["s"], C.R_STANDARD, C.ART_GEO))
        ka += e["kippen"]["ka"] if "kippen" in e and e["kippen"] else 0
        kb += e["kippen"]["kb"] if "kippen" in e and e["kippen"] else 0
    for z in lade("raeumer")["auswertung"]["teil_a"]:
        k = (60, z["q"], 0.0, z["r"], z["art"])
        if k not in schluessel:
            schluessel.add(k)
            ka += z["ka"]
    n_b = len([e for e in lade("kurve")["auswertung"]["einstellungen"] if e.get("kippen")])
    for e in lade("ring")["auswertung"]["grosse_ringe"]:
        if e["L"] > 240:
            schluessel.add((e["L"], e["q"], 0.0, C.R_STANDARD, C.ART_GEO))
            ka += e["kippen"]["ka"]
            kb += e["kippen"]["kb"]
            n_b += 1
    h = lade("hysterese")["auswertung"]
    return {"ka": ka, "kb": kb, "kc": h["n_kc"], "einstellungen_a": len(schluessel), "einstellungen_b": n_b, "zellen_c": h["n_zellen"], "zellen_c_bis_09": h["n_zellen_rho_bis_09"],
            "groesster_unterschied_c": h["groesster_rel"], "zellen_2se": h["n_mindestens_2se"]}


def groesster_f_schritt() -> float:
    k = lade("kurve")["auswertung"]["groesster_f_schritt"]
    return max([k] + [e["kippen"]["groesster_f_schritt"] for e in lade("ring")["auswertung"]["grosse_ringe"]])


def schranke_abstaende() -> list:
    """(Plateau − Schranke) in Pp je verschiedener geometrischer Einstellung mit Schranke („Ring voll“, Näherung): Kurvenrechnung Gruppe A plus die neuen der Räumzeitrechnung."""
    out, schluessel = [], set()
    for e in lade("kurve")["auswertung"]["einstellungen"]:
        if e["gruppe"] == "A":
            schluessel.add((e["L"], e["q"], C.R_STANDARD))
            out.append(e["abstand_zur_schranke"])
    for z in lade("raeumer")["auswertung"]["teil_a"]:
        if z["art"] == C.ART_GEO and (60, z["q"], z["r"]) not in schluessel:
            schluessel.add((60, z["q"], z["r"]))
            out.append(z["abstand_zur_schranke"])
    return out


def heisseste_anteil_raeumungen() -> dict:
    """{(L, q): Anteil der heißesten Rutsche an allen Räumungen} bei Zipf s = 0,5 (r = 24 Ticks, geometrisch), gepoolt über die Plateau-Lasten 1,10 bis 1,30 und alle Zufalls-Seeds, aus den Zellen von kurve.json.
    Die Umrechnung „Plateau × Anteil × 12“ auf die heißeste Rutsche setzt voraus, dass dieser Anteil gleich dem Anteil m ihrer Ziele ist."""
    out = {}
    for z in lade("kurve")["zellen"]:
        if z["s"] == 0.5 and z["rho"] in C.PLATEAU_LASTEN and z["start"] == "leer" and "heiss_raeum" in z["ergebnis"]:
            h, f = out.get((z["L"], z["q"]), (0, 0))
            out[(z["L"], z["q"])] = (h + sum(z["ergebnis"]["heiss_raeum"]), f + sum(z["ergebnis"]["fenster"]))
    return {k: h / f for k, (h, f) in out.items()}


def warten_anteile() -> dict:
    """{(L, q): Anteil „frei, Paket im Ring“ an den freien Rutschen-Ticks} bei Last 1,3, r = 24, geometrisch."""
    return {(e["L"], e["q"]): e["anteil_mit"] for e in lade("warten")["auswertung"]["einstellungen"]}


def nachpruefen_faelle() -> tuple:
    """(eigene, gemeinsame) Fälle der exakten Kette gegen die Simulation (nachpruefen.json)."""
    n = lade("nachpruefen")["auswertung"]
    return n["eigene"], n["gemeinsam"]


# ---------------------------------------------------------------- Bestätigungstabelle
def _schlechtestes(urteile: list) -> str:
    rang = {"bestätigt": 0, "knapp bestätigt": 1, "verschoben": 2}
    return max(urteile, key=lambda u: rang[u])


def bestaetigung() -> list:
    """Zeilen der Bestätigungstabelle: je Hypothese Nummer, Aussage mit Voraussetzung, Messwert, Urteil. Das Urteil folgt den vorab gesetzten Bändern; „knapp bestätigt“ heißt: im Band,
    aber dicht an einer Schwelle, die der Satz nennt; „verschoben“ heißt: außerhalb des Bandes, die Richtung gilt."""
    rows = []
    kz = kippen_zaehlung()
    fs = groesster_f_schritt()
    kippt = kz["ka"] or kz["kb"] or kz["kc"]
    rows.append(("A1", "Kein Kippen: K-a (Durchsatz fällt bei Überlast), K-b (Rezirkulationsanteil springt), K-c (Hysterese) greifen nicht (K-a: L = 30 bis 960, q = 1 bis ∞, r = 12 bis 48, beide Räumzeitarten; K-b: r = 24 Ticks, geometrisch; K-c: L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch)",
                 f"K-a in {kz['ka']} von {kz['einstellungen_a']} Einstellungen, K-b in {kz['kb']} von {kz['einstellungen_b']}, K-c in {kz['kc']} von {kz['zellen_c']} Zellen "
                 f"(größter Unterschied voller gegen leerer Start {de(100 * kz['groesster_unterschied_c'], 2)} %)", "verschoben" if kippt else "bestätigt"))
    rows.append(("A1b", "K-b ist knapp: der größte Sprung des Rezirkulationsanteils je 0,05 Last bleibt unter 0,10 (q = 4, L = 30 bis 960, r = 24 Ticks, geometrisch)",
                 f"größter Sprung {de(fs, 3)} (Vormessung {de(VORMESSUNG_F_SCHRITT, 3)}); weniger knapp als dort", "bestätigt" if fs < K_B_SCHWELLE else "verschoben"))
    # A2
    a2 = {q: (kurve_einstellung(60, q)["plateau"], kurve_einstellung(60, q)["plateau_se"]) for q in (1, 2, 4)}
    best = {e["q"]: e["plateau"] for e in lade("ring")["auswertung"]["bestaetigung"] if e["L"] == 60}
    u = [ev.urteil_im_band(a2[q][0], *BAND_A2[q]) for q in (1, 2, 4)] + [ev.urteil_im_band(best[q], *BAND_A2[q]) for q in (1, 2, 4)]
    rows.append(("A2", "Plateau bei L = 60, r = 24 Ticks, geometrisch, gleichverteilte Ziele, in Prozent der Nennkapazität, q = 1 / 2 / 4",
                 f"{_pp([a2[q][0] for q in (1, 2, 4)])} (Bänder 63 bis 67 / 78 bis 82,5 / 84 bis 89); andere Zufalls-Seeds: {_pp([best[q] for q in (1, 2, 4)])}", _schlechtestes(u)))
    # A2b
    stieg = lade("raeumer")["auswertung"]["monotonie"]
    n_reihen = len(stieg)
    n_steigend = sum(1 for m in stieg if m["schritte_steigend"] == 4)
    g1 = plateau_je_r(1, C.ART_GEO)
    g4 = plateau_je_r(4, C.ART_GEO)
    kmg = {q: [x["konstant_minus_geo_pp"] for x in lade("raeumer")["auswertung"]["konstant_minus_geo"] if x["q"] == q] for q in (1, 2, 4)}
    bereich = " / ".join(f"q = {q} {_vz(min(kmg[q]))} bis {_vz(max(kmg[q]))}" for q in (1, 2, 4))
    ok_vz = max(kmg[1]) < 0 and min(kmg[2]) > 0 and min(kmg[4]) > 0
    rows.append(("A2b", "Das Plateau steigt mit r, die konstante Räumzeit liegt bei q = 2 und 4 um 5 bis 9 Pp höher, bei q = 1 niedriger (L = 60, r = 12 bis 48 Ticks, Plateau in Prozent der Nennkapazität)",
                 f"geometrisch q = 1: {de(g1[12][0])} bis {de(g1[48][0])}, q = 4: {de(g4[12][0])} bis {de(g4[48][0])}, steigend in {n_steigend} von {n_reihen} Reihen; "
                 f"konstant minus geometrisch (Pp): {bereich}; bei q = 4 liegt der kleinste Wert unter 5", "verschoben" if (min(kmg[4]) < 5 or min(kmg[2]) < 5 or not ok_vz) else "bestätigt"))
    # A3
    ps = {q: plateau_je_l(q, C.R_STANDARD) for q in (1, 2, 4)}
    streng = all(all(ps[q][b][0] > ps[q][a][0] for a, b in zip(sorted(ps[q]), sorted(ps[q])[1:])) for q in (2, 4))
    spann1 = max(v[0] for v in ps[1].values()) - min(v[0] for v in ps[1].values())
    rows.append(("A3", "Das Plateau steigt mit L bei q = 2 und q = 4, bei q = 1 hängt es kaum an L (Spannweite unter 5 Pp; L = 30 bis 240, r = 24 Ticks, geometrisch)",
                 f"q = 4: {_pp([ps[4][L][0] for L in C.L_WERTE])}; q = 2: {_pp([ps[2][L][0] for L in C.L_WERTE])}; q = 1: Spannweite {de(spann1)} Pp", "bestätigt" if streng and spann1 < 5 else "verschoben"))
    # A3b
    e1 = {q: ev.erwartungen_ringgroesse({L: ps[q][L][0] for L in (30, 60, 120)}) for q in (1, 2, 4)}
    nicht = all(not e1[q]["kein_puffer"] for q in (2, 4)) and not e1[1]["kleiner_besser"]
    rows.append(("A3b", "„Der Ring ist kein Puffer“ tritt bei q = 2 und 4 nicht ein (bei q = 1 gilt es), „ein kleiner Ring ist besser“ tritt bei q = 1 nicht ein (r = 24 Ticks, geometrisch)",
                 f"P(120) − P(60) = {_vz(e1[1]['diff_120_60'], 2)} / {_vz(e1[2]['diff_120_60'], 2)} / {_vz(e1[4]['diff_120_60'], 2)} Pp für q = 1 / 2 / 4 (L = 60, r = 24 Ticks, geometrisch); "
                 f"P(30) − P(60) bei q = 1: {_vz(e1[1]['diff_30_60'], 2)} Pp", "bestätigt" if nicht else "verschoben"))
    # A4
    ab = schranke_abstaende()
    rows.append(("A4", "Das Plateau liegt unter der Schranke „Ring voll“ (Näherung, nur geometrische Räumzeit; L = 30 bis 240, r = 12 bis 48 Ticks)",
                 f"{sum(1 for a in ab if a < 0)} von {len(ab)} Einstellungen, Abstand {_vz(min(ab))} bis {_vz(max(ab))} Pp", "bestätigt" if all(a < 0 for a in ab) else "verschoben"))
    # A5
    zipf = {(e["q"], e["L"]): e for e in lade("kurve")["auswertung"]["einstellungen"] if e["gruppe"] == "B"}
    werte = {q: [zipf[(q, L)]["plateau_pct_heisseste"] for L in (30, 60, 120)] for q in (2, 4)}
    alle = [x for q in (2, 4) for x in werte[q]]
    belegt = [zipf[(q, L)]["heisseste_belegt"] for q in (2, 4) for L in (30, 60, 120)]
    d = [a - b for q in (2, 4) for a, b in zip(werte[q], VORMESSUNG_A5[q])]
    ua = ev.urteil_im_band(max(alle), *BAND_A5, knapp_rand=0.5) if min(belegt) >= BELEGT_A5 else "verschoben"
    eig = [zipf[(q, L)]["heisseste_auslastung_pct"] for q in (2, 4) for L in (30, 60, 120)]
    sh = [v for (L, q), v in heisseste_anteil_raeumungen().items() if q in (2, 4) and L in (30, 60, 120)]
    M_HEISS = zipf[(2, 30)]["max_anteil"]
    rows.append(("A5", "Zipf-Ziele s = 0,5, Regel G: das Plateau, umgerechnet auf die heißeste Rutsche (Plateau × Anteil ihrer Pakete × 12), liegt bei q = 2 und 4 rechnerisch bei 97 bis 106 % ihrer Kapazität, und sie ist zu mindestens 0,97 der Zeit belegt (L = 30 / 60 / 120, r = 24 Ticks, geometrisch)",
                 f"q = 2: {_pp(werte[2])}, q = 4: {_pp(werte[4])} % der Kapazität der heißesten Rutsche (rechnerisch zugeteilt, nicht gemessen); belegt {de(min(belegt), 3)} bis {de(max(belegt), 3)}; "
                 f"{de(min(d))} bis {de(max(d))} Pp über der Vormessung, Höchstwert {de(max(alle))} gegen die Bandgrenze {de(BAND_A5[1], 0)}; gemessene eigene Auslastung der heißesten Rutsche (Räumungen × r) {de(min(eig))} bis {de(max(eig))} %, bei einem Anteil an allen Räumungen von {de(100 * min(sh), 2)} bis {de(100 * max(sh), 2)} % statt {de(100 * M_HEISS, 2)} %; warum, ist nicht untersucht", ua))
    # A6, A6b, A7
    wa = warten_anteile()
    gross = {k: v for k, v in wa.items() if k[0] >= 120}
    klein = {k: v for k, v in wa.items() if k[0] == 30 and k[1] in (2, 4)}
    kn = min(gross.values()) - C.WARTEN_SCHWELLE < 0.01
    ok6 = min(gross.values()) >= BAND_A6 and all(v < 0.55 for v in klein.values())
    rows.append(("A6", "Freie Rutsche, während ein Paket für sie im Ring ist, als Anteil der freien Rutschen-Ticks (Last 1,3, r = 24 Ticks, geometrisch): bei L ≥ 120 mindestens 0,88, bei L = 30 und q = 2, 4 unter 0,55",
                 f"L = 120 und 240: {de(min(gross.values()), 3)} bis {de(max(gross.values()), 3)} (der kleinste Wert liegt bei L = 120, q = 4, {de(min(gross.values()) - C.WARTEN_SCHWELLE, 3)} über 0,90); "
                 f"L = 30: q = 2 {de(wa[(30, 2)], 3)}, q = 4 {de(wa[(30, 4)], 3)}", ("knapp bestätigt" if kn else "bestätigt") if ok6 else "verschoben"))
    wd = lade("warten")["auswertung"]["groesste_abweichung_belegt_x"]
    rows.append(("A6b", "Belegte Rutschen-Ticks als Zeitanteil sind im Mittel über die Zufalls-Seeds gleich X · r/C (Last 1,3, r = 24 Ticks, geometrisch)", f"größte Abweichung des Mittels {de(wd, 4)} (Grenze {de(OBERGRENZE_A6B, 2)})",
                 "bestätigt" if wd <= OBERGRENZE_A6B else "verschoben"))
    rows.append(("A6c", "„Warten auf die Vorbeifahrt“ als Erklärung des freien Anteils", "nicht gemessen: die Zähler unterscheiden nicht zwischen „gerade vorbeigefahren“ und „kommt gleich“", "Lesart"))
    rb = [e["ringbelegung"] for e in lade("warten")["auswertung"]["einstellungen"]]
    k7 = min(rb) - SCHWELLE_A7 < 0.01
    rows.append(("A7", "Ringbelegung bei Überlast in Plätzen je Ringplatz (Last 1,3, r = 24 Ticks, geometrisch, 12 Einstellungen), Band 0,83 bis 0,95",
                 f"{de(min(rb), 3)} bis {de(max(rb), 3)}; der kleinste Wert liegt {de(min(rb) - SCHWELLE_A7, 3)} über der Schwelle 0,85",
                 ev.urteil_im_band(min(rb), *BAND_A7) if not k7 else ("knapp bestätigt" if BAND_A7[0] <= min(rb) and max(rb) <= BAND_A7[1] else "verschoben")))
    b = next(e for e in lade("raeumer")["auswertung"]["teil_b"] if e["q"] == 1 and e["r"] == 48)
    un = ev.urteil_im_band(b["diff_240_minus_30_pp"], *BAND_N1F)
    rows.append(("N1-f", "Bei q = 1 hängt das Plateau bei r = 48 Ticks um 4,0 bis 6,5 Pp an L (L = 30 gegen 240, geometrisch, acht Zufalls-Seeds)",
                 f"P(240) − P(30) = {_vz(b['diff_240_minus_30_pp'], 2)} ± {de(b['se'], 2)} Pp; die Schwelle 5 wird erreicht, die Überschreitung ist innerhalb des Standardfehlers nicht abgesichert", "knapp bestätigt" if un == "bestätigt" and abs(b["diff_240_minus_30_pp"] - 5) < 0.5 else un))
    # Plan-Verdikte
    gr = grosse_ringe()
    rows.append(("E2-L960", f"Erwartung vor dem Bau: Plateau bei q = 4, L = 960 (r = 24 Ticks, geometrisch) sättigt bei {de(PLAN_L960)} %",
                 f"{de(gr[960][0])} ({de(gr[960][1])}); die Zahl {de(PLAN_L960)} gilt nicht, die Aussage „sättigt unter der Schranke {de(100 * ev.schranke_ring_voll(4, 24))}“ schon", "verschoben"))
    tb = next(e for e in lade("raeumer")["auswertung"]["teil_b"] if e["q"] == 4 and e["r"] == 48)
    rows.append(("E2-r48", f"Erwartung vor dem Bau: Plateau bei q = 4, r = 48 Ticks, geometrisch, von {de(PLAN_R48[0])} bei L = 30 auf {de(PLAN_R48[1])} bei L = 240",
                 f"acht Zufalls-Seeds: von {de(tb['plateau']['30'])} auf {de(tb['plateau']['240'])} (L = 30 und 240, q = 4, r = 48 Ticks, geometrisch)", "verschoben"))
    rows.append(("E3-Rand", f"Erwartung vor dem Bau: Plateau über r = 12 bis 48 (L = 60, geometrisch) bei q = 1 von {de(PLAN_RAND[1][0])} bis {de(PLAN_RAND[1][1])}, bei q = 4 von {de(PLAN_RAND[4][0])} bis {de(PLAN_RAND[4][1])}",
                 f"q = 1: {de(g1[12][0])} bis {de(g1[48][0])}, q = 4: {de(g4[12][0])} bis {de(g4[48][0])} (L = 60, geometrisch)", "verschoben"))
    # K10, E5-Falle
    eig, gem = nachpruefen_faelle()
    ok10 = eig["groesste_rel_abweichung"] <= C.EINGANG_BAND_REL and eig["groesster_abs_z"] <= C.EINGANG_Z_MAX and abs(eig["z_gepoolt"]) <= 2.0
    rows.append(("K10", "Die Simulation stimmt im Durchsatz mit der exakten Kette überein: relative Abweichung höchstens 0,3 % je Fall, Betrag von z höchstens 4 je Fall, gepoolt höchstens 2 (13 Fälle, L = 3 bis 10)",
                 f"größte Abweichung {de(100 * eig['groesste_rel_abweichung'], 2)} %, größter Betrag von z {de(eig['groesster_abs_z'], 2)}, gepoolt z = {de(eig['z_gepoolt'], 2)}; "
                 f"{eig['anzahl_z_negativ']} von {eig['n_faelle']} z-Werten negativ", "bestätigt" if ok10 else "verschoben"))
    rows.append(("E5-Falle", "Gemeinsame Zufalls-Seeds: 13 Fälle mit denselben Zufalls-Seeds sind eine Ziehung; die Vormessung hatte alle z-Werte negativ",
                 f"{gem['anzahl_z_positiv']} von {gem['n_faelle']} z-Werte positiv, gepoolt z = {_vz(gem['z_gepoolt'], 2)}", "verschoben"))
    return [{"nr": n, "aussage": a, "gemessen": g, "urteil": u} for n, a, g, u in rows]


# ---------------------------------------------------------------- Kernfragen
def kernfragen() -> list:
    """Kernfragen mit gemessenem Verdikt: Liste (Titel, Art, Text); Art ist die Streamlit-Funktion (success, info, warning)."""
    out = []
    kz = kippen_zaehlung()
    art, text = ev.verdikt_kippen(kz["ka"], kz["kb"], kz["kc"], kz["einstellungen_a"], kz["einstellungen_b"], kz["zellen_c"])
    out.append(("Kippt der Ring bei Überlast?", art, text + f" Gezählt werden verschiedene Einstellungen (L, q, Zipf-Schiefe s, r, Räumzeitart), nicht Läufe; "
                f"K-b ist nur für r = 24 Ticks, geometrisch gemessen, K-c nur für L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch; von den {kz['zellen_c']} Zellen der Hysterese haben {kz['zellen_2se']} einen Unterschied von mindestens zwei Standardfehlern, der größte ist {de(100 * kz['groesster_unterschied_c'], 2)} % (Schwelle 5 %)."))
    p = {q: kurve_einstellung(60, q)["plateau"] for q in (1, 2, 4)}
    art, text = ev.verdikt_plateau(p, 60, 24, C.ART_GEO, "gleichverteilte Ziele")
    out.append(("Wo liegt das Plateau?", art, text))
    for q in (4, 1):
        pl = {L: v[0] for L, v in plateau_je_l(q, 24).items() if L in (30, 60, 120, 240)}
        art, text = ev.verdikt_ringgroesse(pl, q, 24, C.ART_GEO)
        out.append((f"Hängt das Plateau an der Ringgröße (q = {q})?", art, text))
    pr = plateau_je_r(4, C.ART_GEO)
    art, text = ev.verdikt_raeumzeit({r: v[0] for r, v in pr.items() if r in (12, 48)}, {r: v[2] for r, v in pr.items() if r in (12, 48)}, 4, 60, C.ART_GEO)
    out.append(("Hängt das Plateau an der Räumzeit?", art, text))
    art, text = ev.verdikt_zaehleinheit(100.0, lade("kurve")["auswertung"]["einstellungen"][-1]["max_anteil"])
    out.append(("Zähleinheit bei schiefen Zielen", art, text))
    art, text = ev.verdikt_warten(warten_anteile())
    out.append(("Warum nicht 100 % der Nennkapazität?", art, text))
    eig, _ = nachpruefen_faelle()
    art, text = ev.verdikt_nachpruefen([f["rel"] for f in eig["faelle"]], [f["z"] for f in eig["faelle"]], eig["z_gepoolt"], eig["rel_gepoolt"], eig["rel_gepoolt_se"])
    out.append(("Stimmt die Simulation mit der exakten Rechnung?", art, text + " Die Fälle sind klein: L = 3 bis 10, zwei Rutschen, eine gesättigte Stelle, q = 1 und 2, geometrische Räumzeit mit Mittel 2 oder 3 Ticks."))
    return out


def gemeinsame_seeds_verdikt() -> tuple:
    eig, gem = nachpruefen_faelle()
    return ev.verdikt_gemeinsame_seeds([f["z"] for f in gem["faelle"]], gem["z_gepoolt"], gem["rel_gepoolt"], gem["rel_gepoolt_se"], sum(1 for f in eig["faelle"] if f["z"] < 0),
                                       len(eig["faelle"]), eig["z_gepoolt"], gem["faelle"][0]["n"])


# ---------------------------------------------------------------- Nicht bestätigt
def nicht_bestaetigt() -> list:
    """Alles Verschobene, Knappe und Ungeklärte: Liste (Kennung, Text); jede Zahl aus den Messungen."""
    zipf = {(e["q"], e["L"]): e for e in lade("kurve")["auswertung"]["einstellungen"] if e["gruppe"] == "B"}
    werte = [zipf[(q, L)]["plateau_pct_heisseste"] for q in (2, 4) for L in (30, 60, 120)]
    d = [zipf[(q, L)]["plateau_pct_heisseste"] - v for q in (2, 4) for L, v in zip((30, 60, 120), VORMESSUNG_A5[q])]
    kmg4 = [x["konstant_minus_geo_pp"] for x in lade("raeumer")["auswertung"]["konstant_minus_geo"] if x["q"] == 4]
    eig = [zipf[(q, L)]["heisseste_auslastung_pct"] for q in (2, 4) for L in (30, 60, 120)]
    sh = [v for (L, q), v in heisseste_anteil_raeumungen().items() if q in (2, 4) and L in (30, 60, 120)]
    wa = warten_anteile()
    rb = [e["ringbelegung"] for e in lade("warten")["auswertung"]["einstellungen"]]
    gr = grosse_ringe()
    tb = next(e for e in lade("raeumer")["auswertung"]["teil_b"] if e["q"] == 4 and e["r"] == 48)
    _, gem = nachpruefen_faelle()
    out = [
        ("A5", f"Bei Zipf-Zielen mit s = 0,5 (Regel G, L = 30 bis 120, r = 24 Ticks, geometrisch) liegt die heißeste Rutsche {de(min(d))} bis {de(max(d))} Pp über der Vormessung; der Höchstwert {de(max(werte))} % "
               f"ihrer Kapazität liegt {de(BAND_A5[1] - max(werte))} unter der Bandgrenze {de(BAND_A5[1], 0)}. Die Umrechnung auf die heißeste Rutsche (Plateau × Anteil ihrer Pakete × 12) nimmt an, dass sie den Anteil {de(100 * zipf[(2, 30)]['max_anteil'], 2)} % aller Räumungen macht; gemessen sind "
               f"{de(100 * min(sh), 2)} bis {de(100 * max(sh), 2)} %, und ihre eigene Auslastung (Räumungen × r) liegt bei {de(min(eig))} bis {de(max(eig))} %. Warum ihr Anteil kleiner ist, ist nicht geklärt und nicht untersucht; "
               f"die Zahlen gelten nur für L ≤ 120 und q = 2, 4."),
        ("A2b", f"Die Formel „konstant liegt um 5 bis 9 Pp höher“ gilt bei q = 4 nicht durchgehend: konstant minus geometrisch ist {_vz(min(kmg4))} bis {_vz(max(kmg4))} Pp (L = 60, r = 12 bis 48 Ticks), "
                f"der kleinste Wert liegt bei r = 48. Das Vorzeichen stimmt in allen drei q."),
        ("Knapp", f"A6: {ev.knapp_satz(min(v for k, v in wa.items() if k[0] >= 120), C.WARTEN_SCHWELLE, 3, 'kleinster Anteil „frei, Paket im Ring“ bei L ≥ 120 (L = 120, q = 4, Last 1,3, r = 24 Ticks, geometrisch)')}; "
                  f"A7: {ev.knapp_satz(min(rb), SCHWELLE_A7, 3, 'kleinste Ringbelegung (Last 1,3, r = 24 Ticks, geometrisch)')}; "
                  f"A5: Höchstwert {de(max(werte))} gegen die Bandgrenze {de(BAND_A5[1], 0)}; "
                  f"N1-f: P(240) − P(30) bei q = 1, r = 48 Ticks ist {_vz(next(e for e in lade('raeumer')['auswertung']['teil_b'] if e['q'] == 1 and e['r'] == 48)['diff_240_minus_30_pp'], 2)} Pp gegen die Schwelle 5."),
        ("A6c", "„Warten auf die Vorbeifahrt“ ist eine Lesart. Die Zähler trennen nicht zwischen „das Paket ist gerade vorbeigefahren“ und „es kommt gleich“; gemessen ist nur der Anteil der freien Rutschen-Ticks mit einem Paket für diese Rutsche im Ring."),
        ("Verschoben", f"Plateau bei q = 4, L = 960, r = 24 Ticks, geometrisch: {de(gr[960][0])} statt {de(PLAN_L960)}; Plateau bei q = 4, r = 48 Ticks, geometrisch, von {de(tb['plateau']['30'])} bei L = 30 auf "
                       f"{de(tb['plateau']['240'])} bei L = 240 statt {de(PLAN_R48[0])} auf {de(PLAN_R48[1])}; Ränder über r bei L = 60: {de(plateau_je_r(1, C.ART_GEO)[12][0])} bis {de(plateau_je_r(1, C.ART_GEO)[48][0])} (q = 1) "
                       f"und {de(plateau_je_r(4, C.ART_GEO)[12][0])} bis {de(plateau_je_r(4, C.ART_GEO)[48][0])} (q = 4) statt {de(PLAN_RAND[1][0])} bis {de(PLAN_RAND[1][1])} und {de(PLAN_RAND[4][0])} bis {de(PLAN_RAND[4][1])}. "
                       f"Die Zahlen dieser Erwartungen gelten nicht; die Richtungen gelten."),
        ("Gemeinsame Zufalls-Seeds", f"13 Fälle mit denselben {gem['faelle'][0]['n']} Zufalls-Seeds geben {gem['anzahl_z_positiv']} von {gem['n_faelle']} positive z-Werte und gepoolt z = {_vz(gem['z_gepoolt'], 2)}; "
                                     "weil alle Fälle dieselben Zufalls-Seeds teilen, ist das eine Ziehung und keine 13 unabhängigen Prüfungen. Das Vorzeichen ist gegenüber der Vormessung gedreht."),
        ("Lasten", "Vorgerechnet sind die Lasten 0,5 bis 1,3 (vor dem Bau vorgesehen: 0,3 bis 1,5). Der Regler der App geht nicht darüber hinaus; Lasten außerhalb sind nicht vorgerechnet und nicht gemessen."),
        ("Nicht gemessen", "Hysterese und K-b nur für r = 24 Ticks und geometrische Räumzeit (für andere r und konstante Räumzeit nur K-a); Zipf-Ziele nur bis L = 120, q = 4 und q = 2 (bei L = 240 nicht gerechnet); "
                           "q = 3 und q = ∞ nur bei L = 60; bei r = 12 geben die vier Eingabestellen höchstens ein Paket je Tick auf, gleich der Nennkapazität, ob die Eingabe dort das Plateau mitbestimmt, ist nicht getrennt gemessen."),
        ("Zufalls-Seeds", "Die Zufalls-Seeds weichen vom vorab festgelegten Block 12400 bis 12499 ab: die Eingangsprüfung nutzt 130000 bis 132599, der Abgleich ab 31000, die gemeinsamen Zufalls-Seeds der exakten Kette 133000 bis 133039."),
        ("Grenzen des Kerns", "Ankünfte kommen je Tick aus einer Poisson-Tabelle, nicht aus Ankunftszeiten, daher sind die Zahlen nur statistisch mit der Vormessung vergleichbar. Die exakte Kette in Brüchen reicht bis etwa 120 Zustände; "
                              "L = 10 (bis 92 359 Zustände) rechnet in Gleitkomma mit dem Potenzverfahren, der Rest der Stationärgleichung ist höchstens 1e-12. Ein Lauf mit 30 000 Ticks braucht auf dem Entwicklungsrechner länger als die erwarteten 0,25 s; getestet wird nur eine großzügige Obergrenze von 10 Sekunden."),
    ]
    return out


# ---------------------------------------------------------------- Abschaltprüfung, Prüfer, Nicht enthalten
PRUEFZAHLEN = {"bitgleich": 300, "q_unendlich": 200, "negativ": 60, "strom": 300, "verklemmung": 100, "pruefer_laeufe": 150, "pruefarten": 11, "abgleich": 220, "handwerte": 35,
               "eingang_faelle": 13, "eingang_seeds": 200}


def abschalt_text() -> str:
    """Abschaltprüfung: Zahlen aus tests/test_kern_ring.py, tests/test_kern_abgleich.py und kern_zweit/VERGLEICH.md (tests/test_claims.py prüft jede einzeln)."""
    z = PRUEFZAHLEN
    return (f"**Abschaltprüfung** (Baustein ausgeschaltet gleich Vorgänger): {z['bitgleich']} zufällige Konfigurationen, Zeitstempel und Zähler bitgleich zur eingefrorenen Referenz, 0 Abweichungen; "
            f"{z['q_unendlich']} Konfigurationen mit q = ∞ bitgleich zur Lindley-Rekursion des Vorgängers, 0 Abweichungen und nie ein Verpasser. Negativkontrolle: mit q = 1 oder 2 und Last ab 0,8 weichen "
            f"{z['negativ']} von {z['negativ']} Konfigurationen vom Vorgänger ab. Stromtrennung: {z['strom']} Läufe, der Hash der Eingaben (Ankünfte, Ziele, Räumzeiten) ändert sich nicht mit L, q, k und g, "
            f"0 Abweichungen. Keine Verklemmung: {z['verklemmung']} von {z['verklemmung']} Läufen bis zur Leerung leeren sich vollständig. Eine zweite Umsetzung, nur aus `KERN.md` gebaut (21 Lücken der Beschreibung, `kern_zweit/LUECKEN.md`), war im ersten Durchlauf in 207 von 220 Konfigurationen identisch; nach einer Klarstellung der Zählregel von `in_ring` bei vollem Start in `KERN.md` ist sie in "
            f"{z['abgleich']} von {z['abgleich']} Konfigurationen identisch. Handbeispiel: {z['handwerte']} Handwerte stehen als Tests gegen den Kern; die exakte Kette des Rings der Länge 3 liefert 6093/9334 mit 43 Zuständen.")


def pruefer_text() -> str:
    """Prüfer: ein unabhängiger Protokollprüfer aus Zeitstempeln; je Prüfart eine eingebaute Verfälschung."""
    z = PRUEFZAHLEN
    return (f"**Prüfer:** ein Protokollprüfer, der nur die Zeitstempel je Paket, die Zähler und die Eingaben liest und den Simulator nicht benutzt, findet in {z['pruefer_laeufe']} richtigen Läufen 0 Funde. "
            f"Er kennt {z['pruefarten']} Prüfarten (Zeit, Bilanz, Ort, Tray, Belegung, Verpasser, Räumzeit, Stelle, Reihenfolge, Arbeit, Little); für jede ist eine Verfälschung eingebaut, und er findet "
            f"{z['pruefarten']} von {z['pruefarten']}. Eingangsprüfung: {z['eingang_faelle']} Fälle der exakten Kette mit je {z['eingang_seeds']} eigenen Zufalls-Seeds, Band 0,3 % vorab festgelegt (siehe Kernfragen).")


def nicht_enthalten_text() -> str:
    """Bewusst nicht enthalten (ohne Link: dazu gibt es nichts Veröffentlichtes)."""
    return ("* **Überlaufrutsche und Rundenobergrenze** (höchstens R Verpasser je Paket, danach eine Überlaufstelle) fehlen: sie brauchen ein eigenes Prüfgerüst und sind nicht gebaut; "
            "12 der 47 Prüfungen des eingefrorenen Handbeispiels gehören dazu und sind hier nicht als Tests gebaut.\n"
            "* **Keine Branchendaten, keine Zeiten in Minuten**, keine Aussage über reale Anlagen; „Ringsorter kippen nie“ wird nicht behauptet, nur für diese Bauart (feste Plätze, Rutsche als Tor, Rückkehr nach einer Runde, "
            "Schlange ohne Platzgrenze vor dem Ring) und dieses Raster.\n"
            "* **Nicht modelliert:** mehr als 12 Rutschen oder 4 Stellen, ungleiche Rutschenabstände, Räumzeiten mit größerer Streuung als geometrisch, Lasten unter 0,5 und über 1,3.")
