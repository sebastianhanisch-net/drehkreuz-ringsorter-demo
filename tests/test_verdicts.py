"""Kennzahlen und Verdikte (rsr_evaluation) an von Hand gesetzten Werten: jede Schwelle auf beiden Seiten, jede genannte Zahl, Voraussetzung im selben Satz,
verbotene Wörter in Quelltexten und Texten."""

import math
import pathlib
import re

import pytest

import rsr_constants as C
import rsr_evaluation as V

WURZEL = pathlib.Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------------------------------------------------------- Hilfen
def test_zahlen_mit_dezimalkomma_und_voraussetzung():
    assert V.de(0.5) == "0,5" and V.de(65.04, 0) == "65" and V.de(1.005, 2) in ("1,00", "1,01")
    assert V.voraussetzung(60, 24, C.ART_GEO) == "L = 60, r = 24 Ticks, geometrisch"
    assert V.voraussetzung(120, 12.5, C.ART_KONSTANT) == "L = 120, r = 12.5 Ticks, konstant"


def test_mittel_und_standardfehler():
    m, se = V.mittel_se([1.0, 2.0, 3.0, 4.0])
    assert m == 2.5 and se == pytest.approx(math.sqrt(5 / 3) / 2)
    assert V.mittel_se([7.0]) == (7.0, 0.0)


def test_nennkapazitaet_durchsatz_und_prozent():
    assert V.nennkapazitaet(24) == 0.5 and V.nennkapazitaet(12, 6) == 0.5
    assert V.durchsatz({"fenster": 300}, 1000, 2000) == 0.3
    assert V.in_prozent_nennkapazitaet(0.325, 24) == pytest.approx(65.0)
    assert V.heisseste_in_nennkapazitaet(100.0, 0.1257) == pytest.approx(66.3, abs=0.05)


def test_plateau_mittelt_ueber_lasten_dann_ueber_zufalls_seeds():
    x = {1.1: [0.30, 0.32], 1.3: [0.32, 0.34], 1.5: [0.34, 0.36]}
    mu, se, je = V.plateau(x, 24, lasten=(1.1, 1.3, 1.5))
    assert je == pytest.approx([64.0, 68.0]) and mu == pytest.approx(66.0) and se == pytest.approx(2.0)


def test_rezirkulation_zaehlt_nur_pakete_im_fenster():
    res = {"ind": [0, 10, 20, 30, 95, 99], "miss": [0, 1, 3, 0, 5, 5]}
    assert V.rezirkulation(res, 10, 100, tail=5) == (3 / 4, 9 / 4)       # Pakete 10, 20, 30, 95
    assert V.rezirkulation(res, 10, 100, tail=0)[0] == 4 / 5


def test_warteanteile_summen_und_fehler():
    z = (60, 30, 10, 500, 200, 300, 6)                                      # belegt, frei mit Paket, frei ohne, Ringsumme, Schlange, Warte, Warte-n
    a = V.warteanteile(z, breite=10, L=50, rutschen=10)
    assert a["belegt"] == 0.6 and a["frei_mit"] == 0.3 and a["frei_ohne"] == 0.1 and a["anteil_mit"] == 0.75
    assert a["ringbelegung"] == 1.0 and a["schlange"] == 20.0 and a["leerzeit"] == 50.0
    with pytest.raises(ValueError):
        V.warteanteile(z, breite=11, L=50, rutschen=10)
    z0 = (100, 0, 0, 0, 0, 0, 0)
    a0 = V.warteanteile(z0, 10, 50, 10)
    assert math.isnan(a0["anteil_mit"]) and math.isnan(a0["leerzeit"])


# ---------------------------------------------------------------------------------------------------------------------------- Kippen
def _kipp(x_ende, f_schritt=0.0, start_unterschied=0.0, n=5, se=0.001):
    rhos = [0.9, 1.1, 1.3]
    X = [[0.30 + se * (j - 2) for j in range(n)], [0.32 + se * (j - 2) for j in range(n)], [x_ende + se * (j - 2) for j in range(n)]]
    F = [[0.1] * n, [0.1] * n, [0.1 + f_schritt] * n]
    leer = {1.3: [x_ende] * 5}
    voll = {1.3: [x_ende * (1 + start_unterschied) + 1e-4 * (j - 2) for j in range(5)]}
    return V.kippen(rhos, X, F, leer, voll)


def test_kippen_keine_bedingung_trifft_bei_sattem_verlauf():
    k = _kipp(0.32)
    assert not k["kippt"] and k["x_ende_zu_max"] == pytest.approx(1.0)


def test_k_a_grenze_95_prozent_und_zwei_se():
    assert _kipp(0.32 * 0.9496)["ka"] and not _kipp(0.32 * 0.9504)["ka"]
    assert not _kipp(0.32 * 0.9496, se=0.05)["ka"]                          # Unterschied kleiner als 2 SE


def test_k_b_grenze_f_sprung_0_10():
    assert _kipp(0.32, f_schritt=0.10)["kb"] and not _kipp(0.32, f_schritt=0.0999)["kb"]


def test_k_c_grenze_5_prozent_und_zwei_se():
    assert _kipp(0.32, start_unterschied=0.051)["kc"] and not _kipp(0.32, start_unterschied=0.049)["kc"]
    assert not _kipp(0.32, start_unterschied=-0.051 * 0)["kc"]
    assert _kipp(0.32, start_unterschied=-0.06)["kc"]                         # auch nach unten


def test_verdikt_kippen_beide_zweige_mit_zahlen():
    art, text = V.verdikt_kippen(0, 0, 0, 4, 4, 8)
    assert art == "success" and "kippt nicht" in text and "0 von 4" in text and "0 von 8" in text
    art, text = V.verdikt_kippen(1, 0, 0, 4, 4, 8)
    assert art == "warning" and "kippt in diesem Raster" in text and "1 von 4" in text
    assert V.verdikt_kippen(0, 0, 1, 4, 4, 8)[0] == "warning" and V.verdikt_kippen(0, 2, 0, 4, 4, 8)[0] == "warning"


# ---------------------------------------------------------------------------------------------------------------------------- Plateau und Ringgröße
def test_plateautext_nennt_l_r_und_art_im_selben_satz():
    art, text = V.verdikt_plateau({1: 64.9, 2: 80.4, 4: 87.4}, 60, 24, C.ART_GEO)
    assert art == "info" and "65 / 80 / 87 %" in text and "L = 60, r = 24 Ticks, geometrisch" in text and "q = 1 / 2 / 4" in text
    assert "konstant" in V.verdikt_plateau({1: 70.0}, 30, 12, C.ART_KONSTANT)[1]


def test_erwartungen_ringgroesse_grenzen():
    assert V.erwartungen_ringgroesse({30: 60, 60: 60, 120: 61.0})["kein_puffer"] is True
    assert V.erwartungen_ringgroesse({30: 60, 60: 60, 120: 61.01})["kein_puffer"] is False
    assert V.erwartungen_ringgroesse({30: 60.01, 60: 60, 120: 60})["kleiner_besser"] is True
    assert V.erwartungen_ringgroesse({30: 60.0, 60: 60, 120: 60})["kleiner_besser"] is False


def test_verdikt_ringgroesse_nennt_nicht_eingetretene_erwartungen():
    _, t = V.verdikt_ringgroesse({30: 59.0, 60: 65.0, 120: 65.5}, 1, 24, C.ART_GEO)
    assert "nicht eingetreten: P(30)" in t and "kein Puffer" not in t and "q = 1" in t and "r = 24 Ticks, geometrisch" in t
    _, t = V.verdikt_ringgroesse({30: 65.0, 60: 60.0, 120: 63.0}, 1, 24, C.ART_GEO)
    assert "kein Puffer“ nicht eingetreten: P(120) − P(60) = 3,00 Pp" in t and "kleiner Ring ist besser" not in t
    _, t = V.verdikt_ringgroesse({30: 65.0, 60: 60.0, 120: 60.5}, 1, 24, C.ART_GEO)
    assert "nicht eingetreten" not in t


# ---------------------------------------------------------------------------------------------------------------------------- Räumzeit, Warten
def test_verdikt_raeumzeit_nennt_die_falle_nur_wenn_prozent_steigt_und_absolut_faellt():
    art, t = V.verdikt_raeumzeit({12: 60.0, 48: 70.0}, {12: 0.30, 48: 0.10}, 1, 60, C.ART_GEO)
    assert art == "warning" and "Bezugsgröße" in t and "0,300 auf 0,100" in t and "L = 60" in t
    assert V.verdikt_raeumzeit({12: 60.0, 48: 70.0}, {12: 0.30, 48: 0.35}, 1, 60, C.ART_GEO)[0] == "info"
    assert V.verdikt_raeumzeit({12: 70.0, 48: 60.0}, {12: 0.30, 48: 0.10}, 1, 60, C.ART_GEO)[0] == "info"
    assert V.verdikt_raeumzeit({12: 60.0, 48: 60.0}, {12: 0.30, 48: 0.10}, 1, 60, C.ART_GEO)[0] == "info"      # Gleichstand: keine Falle


def test_verdikt_warten_schwelle_090_ab_l_120():
    _, t = V.verdikt_warten({(120, 1): 0.90, (240, 1): 0.97})
    assert "steht eine freie Rutsche fast immer" in t and "0,90 bis 0,97" in t and "Lesart" in t
    _, t = V.verdikt_warten({(120, 1): 0.8999, (240, 1): 0.97})
    assert "nicht überall bei mindestens 0,90" in t
    _, t = V.verdikt_warten({(30, 1): 0.40, (120, 1): 0.95})
    assert "Nicht so im kleinen Ring: L = 30, q = 1: 0,40" in t
    assert "Nicht so" not in V.verdikt_warten({(30, 1): 0.91, (120, 1): 0.95})[1]


# ---------------------------------------------------------------------------------------------------------------------------- Nachprüfen, Zähleinheit
def test_verdikt_nachpruefen_grenzen():
    ok = V.verdikt_nachpruefen([0.002, -0.001], [1.0, -2.0], 1.5, 0.0005, 0.0003)
    assert ok[0] == "success" and "2 Fälle" in ok[1] and "0,20 %" in ok[1]
    assert V.verdikt_nachpruefen([0.0030], [1.0], 0.0, 0.0, 0.0001)[0] == "success"             # Grenze selbst gilt noch
    assert V.verdikt_nachpruefen([0.0031], [1.0], 0.0, 0.0, 0.0001)[0] == "warning"
    assert V.verdikt_nachpruefen([0.001], [4.01], 0.0, 0.0, 0.0001)[0] == "warning"
    assert V.verdikt_nachpruefen([0.001], [4.0], 0.0, 0.0, 0.0001)[0] == "success"
    assert V.verdikt_nachpruefen([0.001], [1.0], 2.01, 0.0, 0.0001)[0] == "warning"
    assert V.verdikt_nachpruefen([-0.004], [1.0], 0.0, 0.0, 0.0001)[0] == "warning"             # nach unten ebenso


def test_verdikt_zaehleinheit_rechnet_um():
    art, t = V.verdikt_zaehleinheit(100.0, 0.1257)
    assert art == "warning" and "sind 66,3 % der Nennkapazität" in t and "Anteil 12,57 % aller Pakete" in t and t.startswith("100 % der Kapazität der heißesten")


# ---------------------------------------------------------------------------------------------------------------------------- Schranke „Ring voll“
def test_wiederholungs_fixpunkt_und_schranke_gegen_geschlossene_formeln():
    assert V.verlust_q(0.5, 1) == pytest.approx(1 / 3) and V.verlust_q(1.0, 3) == pytest.approx(0.25)
    assert V.wiederholungs_fixpunkt(0.5, 1) == pytest.approx(0.5, abs=1e-6)                   # q = 1: B = rho, wenn rho / (1 − B) ≤ 1 …
    assert V.wiederholungs_fixpunkt(0.0, 1) == 0.0
    sch = [V.schranke_ring_voll(q, 24) for q in (1, 2, 4)]
    assert round(100 * sch[0], 1) == 70.2 and round(100 * sch[1], 1) == 89.4 and round(100 * sch[2], 1) == 98.4
    assert sch[0] == pytest.approx((math.sqrt(41) - 5) / 2, abs=1e-9)
    assert V.ringfuellung(2.0, 1, 24) == float("inf")                                        # Überlast: kein Fixpunkt


# ---------------------------------------------------------------------------------------------------------------------------- verbotene Wörter
VERBOTEN = re.compile(r"\b(trägt|tragen|tragend\w*|Saatwert\w*|Schwanz\w*|(?<!kein )digitale[rnms]? Zwilling\w*)\b|[Ww]ie neu\b", re.IGNORECASE)


def _quellen():
    return sorted(p for p in WURZEL.glob("*.py")) + sorted(WURZEL.glob("*.md"))


def test_keine_verbotenen_woerter_in_quelltexten_readme_und_app():
    treffer = []
    for p in _quellen():
        for n, zeile in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for m in VERBOTEN.finditer(zeile):
                if p.name in ("BAU_HYPOTHESEN.md",):
                    continue
                treffer.append((p.name, n, m.group(0)))
    assert treffer == [], treffer


def test_texte_der_verdikte_enthalten_keine_verbotenen_woerter_und_keine_neuheitsbehauptung():
    texte = [V.verdikt_kippen(0, 0, 0, 4, 4, 8)[1], V.verdikt_kippen(1, 1, 1, 4, 4, 8)[1], V.verdikt_plateau({1: 65.0}, 60, 24, C.ART_GEO)[1],
             V.verdikt_ringgroesse({30: 59.0, 60: 65.0, 120: 70.0}, 1, 24, C.ART_GEO)[1],
             V.verdikt_raeumzeit({12: 60.0, 48: 70.0}, {12: 0.3, 48: 0.1}, 1, 60, C.ART_GEO)[1], V.verdikt_warten({(30, 1): 0.4, (120, 1): 0.95})[1],
             V.verdikt_nachpruefen([0.001], [1.0], 0.0, 0.0, 0.0001)[1], V.verdikt_zaehleinheit(100.0, 0.1257)[1]]
    for t in texte:
        assert not VERBOTEN.search(t), t
        assert not re.search(r"\b(erstmals|als Erste[rn]?|neuartig|einzigartig)\b", t, re.IGNORECASE), t


def test_jeder_plateausatz_nennt_voraussetzung():
    for L, r, art in [(30, 12, C.ART_GEO), (60, 24, C.ART_KONSTANT), (240, 48, C.ART_GEO)]:
        t = V.verdikt_plateau({1: 50.0, 2: 60.0}, L, r, art)[1]
        assert f"L = {L}" in t and f"r = {r} Ticks" in t and ("geometrisch" if art == C.ART_GEO else "konstant") in t


# ---------------------------------------------------------------------------------------------------------------------------- Urteile gegen Bänder, knappe Werte, gemeinsame Zufalls-Seeds
def test_urteil_im_band_bestaetigt_knapp_und_verschoben():
    assert V.urteil_im_band(65.0, 63.0, 67.0) == "bestätigt"
    assert V.urteil_im_band(63.0, 63.0, 67.0) == "bestätigt" and V.urteil_im_band(67.0, 63.0, 67.0) == "bestätigt"        # Randwerte gehören zum Band
    assert V.urteil_im_band(62.99, 63.0, 67.0) == "verschoben" and V.urteil_im_band(67.01, 63.0, 67.0) == "verschoben"
    assert V.urteil_im_band(105.9, 97.0, 106.0, knapp_rand=0.5) == "knapp bestätigt"
    assert V.urteil_im_band(100.0, 97.0, 106.0, knapp_rand=0.5) == "bestätigt"
    assert V.urteil_im_band(97.4, 97.0, 106.0, knapp_rand=0.5) == "knapp bestätigt"


def test_knapp_satz_nennt_wert_schwelle_und_abstand():
    assert V.knapp_satz(0.902, 0.90, 3, "Anteil") == "Anteil: 0,902 gegen die Schwelle 0,90 (Abstand 0,002)"


def test_verdikt_gemeinsame_seeds_nennt_vorzeichen_gepoolten_wert_und_vergleich():
    art, t = V.verdikt_gemeinsame_seeds([0.4, 1.5, 1.2], 3.33, 0.00069, 0.00021, 6, 13, 0.66, 40)
    assert art == "warning"
    assert "3 von 3 z-Werten positiv" in t and "|z| höchstens 1,50" in t and "z = +3,33" in t and "+0,069 ± 0,021 %" in t and "40 Zufalls-Seeds" in t
    assert "6 von 13 z-Werte negativ" in t and "z = 0,66" in t and "eine Ziehung" in t
    _, t2 = V.verdikt_gemeinsame_seeds([-0.4, 1.5], -2.0, -0.0007, 0.0002, 6, 13, 0.66, 40)
    assert "1 von 2 z-Werten positiv" in t2 and "z = −2,00" in t2 and "−0,070 ± 0,020 %" in t2
    assert not VERBOTEN.search(t) and not VERBOTEN.search(t2)
