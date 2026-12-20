"""Kennzahlen und Verdikt-Logik des Ringsorters als reine Funktionen (keine Simulation, keine Zufallszahlen): die App ruft st.<Art>(Text), die Tests prüfen jede
Schwelle und jede genannte Zahl an von Hand gesetzten Werten (tests/test_verdicts.py). Eine Plateauzahl steht nie ohne L, r und die Räumzeitart im selben Satz.

Zähleinheiten: X in Räumungen je Tick; „Prozent der Nennkapazität“ = X / (C / r) (C Rutschen, mittlere Räumzeit r); die Nennkapazität sinkt mit r.
Modellannahmen, keine Branchendaten."""

import math

import numpy as np

import rsr_constants as C


# ------------------------------------------------------------------------------------------------------------------------------------ Hilfen
def de(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def art_text(art: str) -> str:
    return "geometrisch" if art == C.ART_GEO else "konstant"


def raeum_text(r: float, art: str) -> str:
    return f"r = {int(r) if float(r).is_integer() else r} Ticks, {art_text(art)}"


def voraussetzung(L: int, r: float, art: str) -> str:
    """Die Voraussetzung, die jede Plateauzahl begleitet."""
    return f"L = {L}, {raeum_text(r, art)}"


def mittel_se(werte) -> tuple:
    """Mittel und Standardfehler des Mittels (ddof = 1; bei einem Wert SE 0)."""
    a = np.asarray(list(werte), dtype=float)
    se = float(a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else 0.0
    return float(a.mean()), se


# ------------------------------------------------------------------------------------------------------------------------------------ Kennzahlen eines Laufs
def nennkapazitaet(r: float, rutschen: int = C.C_RUTSCHEN) -> float:
    """Räumungen je Tick, wenn alle Rutschen immer räumen: C / r."""
    return rutschen / r


def durchsatz(res: dict, warm: int, T: int) -> float:
    """X: Räumungen je Tick im Messfenster [warm, T)."""
    return res["fenster"] / float(T - warm)


def in_prozent_nennkapazitaet(x: float, r: float, rutschen: int = C.C_RUTSCHEN) -> float:
    return 100.0 * x / nennkapazitaet(r, rutschen)


def rezirkulation(res: dict, warm: int, T: int, tail: int = C.TAIL) -> tuple:
    """(f, m): Anteil der Pakete mit mindestens einem Verpasser und mittlere Verpasser je Paket, für Pakete, die im Fenster [warm, T − tail] eingegeben wurden."""
    sel = [i for i, t in enumerate(res["ind"]) if warm <= t <= T - tail]
    if not sel:
        return float("nan"), float("nan")
    ms = [res["miss"][i] for i in sel]
    return sum(1 for m in ms if m > 0) / len(ms), sum(ms) / len(ms)


def plateau(x_je_last: dict, r: float, lasten=C.PLATEAU_LASTEN, rutschen: int = C.C_RUTSCHEN) -> tuple:
    """Plateau in Prozent der Nennkapazität: je Zufalls-Seed der Mittelwert von X über die Lasten `lasten`, danach Mittel und SE über die Zufalls-Seeds.
    x_je_last: {Last ρ: [X je Zufalls-Seed]}. Rückgabe (Mittel, SE, Werte je Zufalls-Seed)."""
    n = len(x_je_last[lasten[0]])
    je_seed = [100.0 * sum(x_je_last[rho][j] for rho in lasten) / len(lasten) / nennkapazitaet(r, rutschen) for j in range(n)]
    mu, se = mittel_se(je_seed)
    return mu, se, je_seed


def warteanteile(z: tuple, breite: float, L: int, rutschen: int = C.C_RUTSCHEN) -> dict:
    """Aus den Zählern `lauf(..., zaehle=True)["z"]`: Anteile der Rutschen-Ticks (belegt / frei mit Paket im Ring / frei ohne Paket), Anteil „mit Paket“ an allen freien
    Rutschen-Ticks, mittlere Ringbelegung (belegte Plätze / L), mittlere Leerzeit bis zur nächsten Entnahme. Zähleinheit: Rutschen-Ticks (C · Fensterlänge je Lauf)."""
    z_bel, z_mit, z_ohne, ring_summe, queue_summe, wait_summe, wait_n = z
    tot = float(z_bel + z_mit + z_ohne)
    if abs(tot - rutschen * breite) > 1e-9:
        raise ValueError("Zähler passen nicht zu Rutschenzahl und Fensterlänge")
    frei = z_mit + z_ohne
    return {"belegt": z_bel / tot, "frei_mit": z_mit / tot, "frei_ohne": z_ohne / tot,
            "anteil_mit": (z_mit / frei) if frei else float("nan"),
            "ringbelegung": ring_summe / (L * breite), "schlange": queue_summe / breite,
            "leerzeit": (wait_summe / wait_n) if wait_n else float("nan")}


def heisseste_in_nennkapazitaet(prozent_heisseste: float, m: float, rutschen: int = C.C_RUTSCHEN) -> float:
    """Prozent der Kapazität der heißesten Rutsche (Anteil m an allen Paketen) → Prozent der Nennkapazität: Faktor 1 / (m · C)."""
    return prozent_heisseste / (m * rutschen)


# ------------------------------------------------------------------------------------------------------------------------------------ Kippen (K-a, K-b, K-c)
def kippen(rhos: list, X: list, F: list, x_leer: dict, x_voll: dict) -> dict:
    """Die drei Bedingungen für „kippt“. X[i][j] und F[i][j]: Durchsatz und Rezirkulationsanteil bei Last rhos[i], Zufalls-Seed j. x_leer/x_voll: {Last: [X je Zufalls-Seed]} bei
    leerem und vollem Start (gleiche Zufalls-Seeds). K-a: X bei der größten Last unter 95 % des Höchstwerts und der Unterschied ≥ 2 SE; K-b: ein Schritt der Last erhöht f um ≥ 0,10;
    K-c: voller gegen leerer Start unterscheidet sich um ≥ 5 % und ≥ 2 SE (gepaart)."""
    X = np.asarray(X, dtype=float)
    F = np.asarray(F, dtype=float)
    n = X.shape[1]
    xm = X.mean(1)
    xs = X.std(1, ddof=1) / math.sqrt(n)
    ip = int(np.argmax(xm))
    ka = bool(xm[-1] < C.K_A_ANTEIL * xm[ip] and (xm[ip] - xm[-1]) >= 2 * math.hypot(xs[ip], xs[-1]))
    fm = F.mean(1)
    d_f = np.diff(fm)
    kb = bool((d_f >= C.K_B_SPRUNG).any())
    kc, groesster = False, 0.0
    for rho in x_leer:
        d = np.asarray(x_voll[rho], dtype=float) - np.asarray(x_leer[rho], dtype=float)
        rel = float(d.mean() / np.mean(x_leer[rho]))
        se = float(d.std(ddof=1) / math.sqrt(len(d)))
        groesster = max(groesster, abs(rel))
        kc = kc or bool(abs(d.mean()) >= 2 * se and abs(rel) >= C.K_C_UNTERSCHIED)
    return {"ka": ka, "kb": kb, "kc": kc, "kippt": ka or kb or kc, "groesster_f_schritt": float(d_f.max()),
            "x_ende_zu_max": float(xm[-1] / xm[ip]), "groesster_unterschied_start": groesster}


# ------------------------------------------------------------------------------------------------------------------------------------ Schranke „Ring voll“ (Näherung)
def verlust_q(a, q: int):
    """Verlustwahrscheinlichkeit der M/M/1/q-Schlange bei Last a (Erlang-Verlust für eine Bedienstelle): a^q / (1 + a + … + a^q), auch für a = 1 stabil
    (gleich (1 − a) a^q / (1 − a^(q+1)); für Brüche exakt)."""
    return a ** q / sum(a ** i for i in range(q + 1))


def wiederholungs_fixpunkt(rho: float, q: int):
    """Kleinste Lösung B in [0, 1) von B = verlust_q(ρ / (1 − B), q) (Wiederholungs-Fixpunkt ohne Rundenobergrenze; Näherung: unabhängige Durchfahrten);
    None, wenn es keine gibt."""
    n = 2000
    vorher = None
    for i in range(n + 1):
        b = i / (n + 1)
        if verlust_q(rho / (1 - b), q) - b <= 0:
            if vorher is None:
                return 0.0
            lo, hi = vorher, b
            for _ in range(70):
                mid = 0.5 * (lo + hi)
                if verlust_q(rho / (1 - mid), q) - mid > 0:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)
        vorher = b
    return None


def ringfuellung(rho: float, q: int, r: float, rutschen: int = C.C_RUTSCHEN) -> float:
    """Näherung der Ringbelegung φ = (ρ · C / r) · (1/2 + mittlere Verpasser) mit mittleren Verpassern B / (1 − B); unendlich, wenn es keinen Fixpunkt gibt."""
    b = wiederholungs_fixpunkt(rho, q)
    if b is None:
        return float("inf")
    return (rho * rutschen / r) * (0.5 + b / (1 - b))


def schranke_ring_voll(q: int, r: float, rutschen: int = C.C_RUTSCHEN) -> float:
    """Last ρ_P (in Nennkapazität), bei der die genäherte Ringbelegung φ = 1 wird; das Plateau kann nicht darüber liegen, solange der Ring voll ist (Näherung,
    nur geometrische Räumzeit). Für q = 1, r = 24: (√41 − 5)/2 = 0,7016."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if ringfuellung(mid, q, r, rutschen) < 1.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ------------------------------------------------------------------------------------------------------------------------------------ Verdikte (Art, Text)
def verdikt_kippen(n_ka: int, n_kb: int, n_kc: int, n_einstellungen_a: int, n_einstellungen_b: int, n_zellen_hysterese: int) -> tuple:
    """E1: kippt der Ring? n_ka = Einstellungen, in denen der Durchsatz bei Überlast abfällt, n_kb = Einstellungen mit f-Sprung, n_kc = Zellen mit Hysterese."""
    zahlen = (f"Durchsatz fällt bei Überlast ab in {n_ka} von {n_einstellungen_a} Einstellungen, Rezirkulationsanteil springt in {n_kb} von {n_einstellungen_b}, "
              f"Hysterese (voller gegen leerer Start) in {n_kc} von {n_zellen_hysterese} Zellen")
    if n_ka == 0 and n_kb == 0 and n_kc == 0:
        return "success", f"Der Ring kippt nicht, er sättigt: {zahlen}. Das gilt für diese Bauart und dieses Raster."
    return "warning", f"Der Ring kippt in diesem Raster: {zahlen}."


def verdikt_plateau(plateaus: dict, L: int, r: float, art: str, ziele: str = "") -> tuple:
    """E1: Plateau je Rutschenkapazität in Prozent der Nennkapazität, immer mit L, r und Räumzeitart im selben Satz (optional die Art der Ziele). plateaus: {q: Prozent}."""
    qs = sorted(plateaus)
    werte = " / ".join(de(plateaus[q], 0) for q in qs)
    return "info", (f"Bei Überlast bleibt der Durchsatz bei {werte} % der Nennkapazität ({voraussetzung(L, r, art)}{", " + ziele if ziele else ""}; "
                    f"q = {' / '.join(str(q) for q in qs)}).")


def erwartungen_ringgroesse(p: dict) -> dict:
    """E2: die beiden naheliegenden Erwartungen an den Ring, p = {L: Plateau in %} mit den Ringgrößen 30, 60 und 120 (bei q = 1 ist „kleiner Ring besser“ gemeint).
    „kein_puffer“ gilt, wenn P(120) ≤ P(60) + 1 Pp; „kleiner_besser“ gilt, wenn P(30) > P(60). Rückgabe: Differenzen und ob die Erwartung eingetreten ist."""
    d12 = p[120] - p[60]
    d30 = p[30] - p[60]
    return {"diff_120_60": d12, "diff_30_60": d30, "kein_puffer": d12 <= C.RING_PUFFER_PP, "kleiner_besser": d30 > 0}


def verdikt_ringgroesse(p: dict, q: int, r: float, art: str) -> tuple:
    """E2: Wirkung der Ringgröße auf das Plateau bei fester Rutschenkapazität; die beiden Erwartungen „Ring ist kein Puffer“ und „kleiner Ring ist besser“ werden mit den
    gepaarten Differenzen genannt, wenn sie nicht eintreten (ehrlicher Negativbefund). p = {L: Plateau in %}."""
    ls = sorted(p)
    e = erwartungen_ringgroesse(p)
    satz = (f"Bei q = {q} liegt das Plateau bei L = {ls[0]} bei {de(p[ls[0]])} % und bei L = {ls[-1]} bei {de(p[ls[-1]])} % der Nennkapazität "
            f"({raeum_text(r, art)}).")
    teile = []
    if not e["kein_puffer"]:
        teile.append(f"Erwartung „der Ring ist kein Puffer“ nicht eingetreten: P(120) − P(60) = {de(e['diff_120_60'], 2)} Pp (der größere Ring wirkt hier als kleiner Puffer)")
    else:
        teile.append(f"Der größere Ring wirkt bei q = {q} nicht als Puffer: P(120) − P(60) = {de(e['diff_120_60'], 2)} Pp")
    if not e["kleiner_besser"]:
        teile.append(f"Erwartung „ein kleiner Ring ist besser“ nicht eingetreten: P(30) − P(60) = {de(e['diff_30_60'], 2)} Pp")
    if teile:
        return "info", satz + " " + "; ".join(teile) + "."
    return "info", satz


def verdikt_raeumzeit(plateau_je_r: dict, absolut_je_r: dict, q: int, L: int, art: str) -> tuple:
    """E3: Plateau in Prozent der Nennkapazität und absoluter Durchsatz (Räumungen je Tick) über die mittlere Räumzeit r. Steigt das Plateau in Prozent und fällt der absolute
    Durchsatz, nennt der Satz die Falle: die Bezugsgröße C / r sinkt mit r."""
    rs = sorted(plateau_je_r)
    p0, p1 = plateau_je_r[rs[0]], plateau_je_r[rs[-1]]
    a0, a1 = absolut_je_r[rs[0]], absolut_je_r[rs[-1]]
    satz = (f"Das Plateau liegt bei q = {q} (L = {L}, {art_text(art)}) bei r = {rs[0]} bei {de(p0)} % und bei r = {rs[-1]} bei {de(p1)} % der Nennkapazität; "
            f"der absolute Durchsatz geht von {de(a0, 3)} auf {de(a1, 3)} Räumungen je Tick.")
    if p1 > p0 and a1 < a0:
        return "warning", satz + " Das Plateau in Prozent steigt, der absolute Durchsatz fällt: die Bezugsgröße (Nennkapazität C/r) sinkt mit r, ein Vergleich in Prozent über verschiedene r verschweigt das."
    return "info", satz


def verdikt_warten(anteile: dict, ring_belegung_min: float = None) -> tuple:
    """E4: Anteil „freie Rutsche, während ein Paket für sie im Ring ist“ an den freien Rutschen-Ticks. anteile: {(L, q): Anteil}. Ab L = 120 zählt der Satz bei einem
    Anteil von mindestens 0,90; Einstellungen darunter werden einzeln genannt (kleiner Ring: dort fehlt der Vorrat, eine Deutung). „Warten auf die Vorbeifahrt“ ist eine Lesart."""
    gross = {k: v for k, v in anteile.items() if k[0] >= 120}
    unter = {k: v for k, v in anteile.items() if v < C.WARTEN_SCHWELLE}
    if gross and all(v >= C.WARTEN_SCHWELLE for v in gross.values()):
        lo, hi = min(gross.values()), max(gross.values())
        satz = (f"Bei großem Ring (L ≥ 120) steht eine freie Rutsche fast immer, während ein Paket für sie im Ring kreist: {de(lo, 2)} bis {de(hi, 2)} der freien Rutschen-Ticks "
                "(Zähleinheit: Rutschen-Ticks, Last 1,3, r = 24 Ticks, geometrisch).")
    else:
        satz = "Auch bei großem Ring (L ≥ 120) liegt der Anteil „freie Rutsche mit Paket im Ring“ nicht überall bei mindestens 0,90."
    kleine = {k: v for k, v in unter.items() if k[0] < 120}
    if kleine:
        satz += " Nicht so im kleinen Ring: " + ", ".join(f"L = {k[0]}, q = {k[1]}: {de(v, 2)}" for k, v in sorted(kleine.items())) + " (eine Deutung, nicht gemessen: dort fehlt zusätzlich der Vorrat)."
    satz += " Dass die Pakete gerade vorbeigefahren sind, ist eine Lesart, kein Messwert."
    return "info", satz


def verdikt_nachpruefen(rel_abweichungen: list, z_werte: list, z_gepoolt: float, rel_gepoolt: float, rel_gepoolt_se: float) -> tuple:
    """E5: Simulation gegen exakte Kette, ein Fall je Eintrag. Vorab festgelegt: relative Abweichung des Durchsatzes höchstens 0,3 %, |z| ≤ 4 je Fall, gepoolt |z| ≤ 2."""
    n = len(rel_abweichungen)
    gr = max(abs(x) for x in rel_abweichungen)
    ok = gr <= C.EINGANG_BAND_REL and all(abs(z) <= C.EINGANG_Z_MAX for z in z_werte) and abs(z_gepoolt) <= 2.0
    zahlen = (f"{n} Fälle, größte Abweichung {de(100 * gr, 2)} %, gepoolt {de(100 * rel_gepoolt, 3)} ± {de(100 * rel_gepoolt_se, 3)} %")
    if ok:
        return "success", f"Simulation und exakte Kette stimmen im Durchsatz auf weniger als {de(100 * C.EINGANG_BAND_REL)} % überein ({zahlen})."
    return "warning", f"Simulation und exakte Kette weichen mehr ab als das vorab festgelegte Band von {de(100 * C.EINGANG_BAND_REL)} % ({zahlen})."


def verdikt_zaehleinheit(prozent_heisseste: float, m: float, rutschen: int = C.C_RUTSCHEN) -> tuple:
    """E1, Zipf-Ziele: Prozent der Kapazität der heißesten Rutsche und Prozent der Nennkapazität sind verschiedene Zähleinheiten; der Satz rechnet um."""
    nenn = heisseste_in_nennkapazitaet(prozent_heisseste, m, rutschen)
    return "warning", (f"{de(prozent_heisseste, 0)} % der Kapazität der heißesten Rutsche (Anteil {de(100 * m, 2)} % aller Pakete) sind {de(nenn)} % der Nennkapazität; "
                       "wer beide Zähleinheiten mischt, sieht bei schiefer Zielverteilung „mehr Plateau“.")


# ------------------------------------------------------------------------------------------------------------------------------------ Urteile gegen vorab gesetzte Bänder
def urteil_im_band(wert: float, lo: float, hi: float, knapp_rand: float = 0.0) -> str:
    """Urteil über einen gemessenen Wert gegen das vorab gesetzte Band [lo, hi] (BAU_HYPOTHESEN.md): „bestätigt“ im Band, „knapp bestätigt“ im Band, aber höchstens
    `knapp_rand` vom Rand entfernt, „verschoben“ außerhalb des Bandes (die Aussage kann trotzdem gelten). Randwerte gehören zum Band."""
    if wert < lo or wert > hi:
        return "verschoben"
    if knapp_rand > 0 and (wert - lo <= knapp_rand or hi - wert <= knapp_rand):
        return "knapp bestätigt"
    return "bestätigt"


def knapp_satz(wert: float, schwelle: float, stellen: int, was: str) -> str:
    """Satz für einen Wert dicht an der Schwelle: nennt beide Zahlen und den Abstand, damit „mindestens“ nicht ohne die Zahl steht."""
    return f"{was}: {de(wert, stellen)} gegen die Schwelle {de(schwelle, 2)} (Abstand {de(abs(wert - schwelle), stellen)})"


def verdikt_gemeinsame_seeds(z_gemeinsam: list, z_gepoolt_gemeinsam: float, rel_gepoolt_gemeinsam: float, rel_se_gemeinsam: float,
                             n_negativ_eigene: int, n_eigene: int, z_gepoolt_eigene: float, n_seeds: int) -> tuple:
    """E5, Falle der gemeinsamen Zufalls-Seeds: 13 Fälle mit denselben Zufalls-Seeds sind eine Ziehung, keine 13 unabhängigen Prüfungen. Der Satz nennt die Vorzeichen,
    den gepoolten z-Wert und den Vergleich mit eigenen Zufalls-Seeds je Fall."""
    n = len(z_gemeinsam)
    pos = sum(1 for z in z_gemeinsam if z > 0)
    groesster = max(abs(z) for z in z_gemeinsam)
    return "warning", (f"Mit denselben {n_seeds} Zufalls-Seeds in allen {n} Fällen sind {pos} von {n} z-Werten positiv, jeder einzelne mit |z| höchstens {de(groesster, 2)}, gepoolt "
                       f"z = {'+' if z_gepoolt_gemeinsam >= 0 else '−'}{de(abs(z_gepoolt_gemeinsam), 2)} ({'+' if rel_gepoolt_gemeinsam >= 0 else '−'}{de(100 * abs(rel_gepoolt_gemeinsam), 3)} ± "
                       f"{de(100 * rel_se_gemeinsam, 3)} %). Das ist kein Beweis einer Abweichung: die {n} Fälle teilen die Zufalls-Seeds und sind eine Ziehung; mit eigenen Zufalls-Seeds "
                       f"je Fall sind {n_negativ_eigene} von {n_eigene} z-Werte negativ, gepoolt z = {de(z_gepoolt_eigene, 2)}. Die Vormessung hatte alle z-Werte negativ: das Vorzeichen hängt an den Zufalls-Seeds.")
