"""Claims-Tests: jede Zahl der README und der Anzeigetexte steht in `data/*.json` (über `rsr_daten`), in einer Testkonstanten oder in einer Konstanten des Kerns, und die Texte enthalten keine verbotenen Wörter.

Tabelle, Kernfragen, „Nicht bestätigt“, Abschaltprüfung und Prüfer der README sind wortgleich aus den reinen Verdikt-Funktionen der App und den gespeicherten Messungen (`rsr_daten`).
Eine Zahl in der README, die in keiner dieser Quellen steht, lässt `test_jede_zahl_der_readme_hat_eine_quelle` scheitern. Die Zahlen der Abschaltprüfung und des Prüfers werden hier
aus den Tests und dem Kern selbst neu bestimmt (Zählen, nicht Abschreiben)."""

import json
import re
from pathlib import Path

import hilfen as HI
import rsr_constants as C
import rsr_daten as D
import rsr_evaluation as ev
import rsr_kette as K
import rsr_pruefer as P
from fractions import Fraction

DEMO = Path(__file__).resolve().parent.parent
README = (DEMO / "README.md").read_text(encoding="utf-8")
APP = (DEMO / "app.py").read_text(encoding="utf-8")
TESTS = DEMO / "tests"


def _quelle(name):
    return (TESTS / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------- wortgleich aus den Daten
def test_jede_zeile_der_bestaetigungstabelle_steht_mit_zahlen_und_urteil_in_der_readme():
    zeilen = D.bestaetigung()
    assert len(zeilen) == 18
    for r in zeilen:
        assert "| %s | %s | %s | %s |" % (r["nr"], r["aussage"], r["gemessen"], r["urteil"]) in README, r["nr"]
        assert "|" not in r["aussage"] + r["gemessen"]          # ein Pipe-Zeichen würde die Spalten der Tabelle brechen


def test_kernfragen_und_nicht_bestaetigt_stehen_wortgleich_in_der_readme():
    for titel, _, text in D.kernfragen():
        assert "* **%s** %s" % (titel, text) in README, titel
    for kennung, text in D.nicht_bestaetigt():
        assert "* **%s:** %s" % (kennung, text) in README, kennung
    assert D.gemeinsame_seeds_verdikt()[1] in README
    assert D.nicht_enthalten_text() in README and D.abschalt_text() in README and D.pruefer_text() in README


def test_alles_verschobene_knappe_und_ungeklaerte_steht_unter_nicht_bestaetigt_und_nirgends_als_bestaetigt():
    abschnitt = README.split("## Nicht bestätigt")[1].split("## Bewusst nicht enthalten")[0]
    for kennung in ("A5", "A2b", "Knapp", "A6c", "Verschoben", "Gemeinsame Zufalls-Seeds", "Lasten", "Nicht gemessen", "Zufalls-Seeds", "Grenzen des Kerns"):
        assert "**%s:**" % kennung in abschnitt, kennung
    urteil = {r["nr"]: r["urteil"] for r in D.bestaetigung()}
    assert urteil["A5"] == "knapp bestätigt" and urteil["A6"] == "knapp bestätigt" and urteil["A7"] == "knapp bestätigt" and urteil["N1-f"] == "knapp bestätigt"
    assert urteil["A2b"] == "verschoben" and urteil["E5-Falle"] == "verschoben" and urteil["A6c"] == "Lesart"
    assert all(urteil[n] == "verschoben" for n in ("E2-L960", "E2-r48", "E3-Rand"))
    assert set(urteil.values()) <= {"bestätigt", "knapp bestätigt", "verschoben", "Lesart"}         # nichts als „widerlegt“ oder anders geschönt
    # nicht verwässert: die Kernbotschaft nennt die Voraussetzung
    assert "Voraussetzung" in README.split("## Kern in drei Sätzen")[1].split("## Aufbau")[0]


def test_die_befunde_aus_der_messung_stehen_mit_ihren_zahlen_in_nicht_bestaetigt():
    nb = dict(D.nicht_bestaetigt())
    assert "1,5 bis 2,7 Pp über der Vormessung" in nb["A5"] and "105,9" in nb["A5"] and "nicht geklärt und nicht untersucht" in nb["A5"]
    assert "+4,5 bis +7,0" in nb["A2b"]
    assert "0,902 gegen die Schwelle 0,90 (Abstand 0,002)" in nb["Knapp"] and "0,855 gegen die Schwelle 0,85 (Abstand 0,005)" in nb["Knapp"]
    assert "Lesart" in nb["A6c"]
    assert "13 von 13 positive z-Werte" in nb["Gemeinsame Zufalls-Seeds"] and "+3,33" in nb["Gemeinsame Zufalls-Seeds"]
    assert "0,5 bis 1,3" in nb["Lasten"] and "12400 bis 12499" in nb["Zufalls-Seeds"]
    assert "Poisson" in nb["Grenzen des Kerns"] and "120 Zustände" in nb["Grenzen des Kerns"] and "Potenzverfahren" in nb["Grenzen des Kerns"]
    assert "93,8 statt 93,4" in nb["Verschoben"] and "82,9" in nb["Verschoben"] and "95,1" in nb["Verschoben"]
    assert C.RHO_WERTE[0] == 0.5 and C.RHO_WERTE[-1] == 1.3                                      # der Regler endet bei den vorgerechneten Lasten


def test_zaehlungen_der_kippbedingungen_stammen_aus_den_daten_und_nicht_aus_dem_plan():
    kz = D.kippen_zaehlung()
    assert (kz["ka"], kz["kb"], kz["kc"]) == (0, 0, 0)
    assert (kz["einstellungen_a"], kz["einstellungen_b"], kz["zellen_c"]) == (52, 25, 72)
    assert "in 0 von 52 Einstellungen" in README and "in 0 von 25" in README and "in 0 von 72 Zellen" in README
    for plan in ("0 von 54", "0 von 24", "von 54 "):
        assert plan not in README, plan
    assert kz["zellen_c_bis_09"] == 48 and kz["zellen_2se"] == 9 and round(100 * kz["groesster_unterschied_c"], 2) == 0.65


# ---------------------------------------------------------------- Abschaltprüfung und Prüfer, neu bestimmt
def test_abschaltpruefung_zahlen_gleich_den_tests():
    z = D.PRUEFZAHLEN
    ring = _quelle("test_kern_ring.py")
    for name, wert in (("N_BITGLEICH", z["bitgleich"]), ("N_ABSCHALT", z["q_unendlich"]), ("N_STROM", z["strom"]), ("N_VERKLEMMUNG", z["verklemmung"])):
        assert re.search(r"^%s = %d$" % (name, wert), ring, flags=re.M), name
    assert "for i in range(60):" in ring and z["negativ"] == 60
    import test_kern_ring as KR
    from rsr_rng import SplitMix64

    rng = SplitMix64(12453)                                                       # dieselbe Reihe wie die Negativkontrolle des Tests
    abw = n = 0
    for i in range(60):
        cfg = HI.zufallskonfig(rng, 2500, q=1 + rng.below(2))
        cfg["rho"] = 0.8 + 0.5 * rng.random()
        leer, gleich = KR._vorgaenger_gleich(cfg, i, cfg["q"])
        assert leer
        n += 1
        abw += not gleich
    assert (abw, n) == (z["negativ"], z["negativ"])                                # „60 von 60“ ist hier neu gezählt


def test_zweitumsetzung_220_konfigurationen_und_handbeispiel_35_handwerte():
    z = D.PRUEFZAHLEN
    assert len(json.loads((DEMO / "kern_abgleich_konfigs.json").read_text(encoding="utf-8"))["konfigurationen"]) == z["abgleich"] == 220
    vergleich = DEMO / "kern_zweit" / "VERGLEICH.md"
    if vergleich.exists():
        assert "220 von 220 Konfigurationen identisch" in vergleich.read_text(encoding="utf-8")
    assert "Die übrigen 35 stehen unten als eigene Tests" in _quelle("test_handbeispiel.py") and z["handwerte"] == 35
    assert "220 von 220" in README and "35 Handwerte" in README
    X, T, nz = K.kette_bruch(3, [1, 2], [0], 1, Fraction(1, 2), [Fraction(1, 2), Fraction(1, 2)])
    assert (X, nz) == (Fraction(6093, 9334), 43) and "6093/9334 mit 43 Zuständen" in README


def test_pruefer_zahlen_und_tabelle_je_pruefart_in_der_readme():
    z = D.PRUEFZAHLEN
    funde, abdeckung = HI.pruefer_richtige_laeufe(150)
    assert funde == 0 and z["pruefer_laeufe"] == 150 and z["pruefarten"] == len(P.ARTEN) == 11 == len(abdeckung)
    quelle = _quelle("test_pruefer.py")
    assert "gefunden == len(P.ARTEN)" in quelle and "N_LAEUFE = 150" in quelle                    # jede der 11 Verfälschungen wird gefunden
    for art, n in abdeckung.items():
        assert n > 0
        assert re.search(r"^\| `%s` \| %d \| " % (art, n), README, flags=re.M), art


def test_eingangspruefung_13_faelle_mit_je_200_eigenen_zufalls_seeds():
    eig, gem = D.nachpruefen_faelle()
    assert eig["n_faelle"] == len(eig["faelle"]) == D.PRUEFZAHLEN["eingang_faelle"] == 13
    assert {f["n"] for f in eig["faelle"]} == {D.PRUEFZAHLEN["eingang_seeds"]} and {f["n"] for f in gem["faelle"]} == {40}
    assert D.lade("nachpruefen")["auswertung"]["eigene_gleich_eingangspruefung"] is True
    assert eig["groesste_rel_abweichung"] <= C.EINGANG_BAND_REL and eig["groesster_abs_z"] <= C.EINGANG_Z_MAX
    assert (eig["anzahl_z_negativ"], gem["anzahl_z_positiv"], gem["n_faelle"]) == (6, 13, 13)
    assert round(gem["z_gepoolt"], 2) == 3.33 and round(eig["z_gepoolt"], 2) == 0.66


# ---------------------------------------------------------------- Modell, Zufalls-Seeds, Plateaus
def test_modellannahmen_der_readme_gleich_den_konstanten():
    assert (C.C_RUTSCHEN, C.D_ZIELE, C.K_STELLEN, C.G_ABSTAND) == (12, 36, 4, 4)
    assert "12 Rutschen" in README and "36 Ziele" in README and "4 Eingabestellen" in README and "mindestens 4 Ticks" in README
    assert (C.T_LAUF, C.WARM) == (30000, 6000) and "Lauflänge 30000 Ticks, davon 6000 Ticks Einschwingzeit" in README
    assert C.PLATEAU_LASTEN == (1.10, 1.15, 1.20, 1.25, 1.30) and "die Lasten 1,10 bis 1,30" in README
    assert C.L_WERTE == (30, 60, 120, 240) and "L Plätze (30, 60, 120 oder 240; Standard 60)" in README
    assert C.R_WERTE == (12, 16, 24, 32, 48) and "r = 12, 16, 24, 32 oder 48 Ticks" in README
    kern = (DEMO / "KERN.md").read_text(encoding="utf-8")
    assert re.search(r"^\| k \| Eingabestellen \| 4 \|$", kern, flags=re.M) and re.search(r"^\| g \| Mindestabstand .*\| 4 \|$", kern, flags=re.M)


def test_zufalls_seeds_der_readme_gleich_den_konstanten():
    assert (C.SEEDS_RASTER[0], C.SEEDS_RASTER[-1], C.SEEDS_WARTEN[0], C.SEEDS_WARTEN[-1], C.SEEDS_BESTAETIGUNG[0], C.SEEDS_BESTAETIGUNG[-1]) == (12400, 12415, 12416, 12427, 12428, 12439)
    assert (C.SEEDS_HYSTERESE[0], C.SEEDS_HYSTERESE[-1], C.SEEDS_TESTS[0], C.SEEDS_TESTS[-1], C.SEED_BLOCK_EINGANG) == (12440, 12449, 12450, 12499, 130000)
    assert "Raster (Hauptlauf) 12400 bis 12415, Warten 12416 bis 12427, Bestätigung 12428 bis 12439, Hysterese 12440 bis 12449, Tests 12450 bis 12499" in README
    assert C.SEED_BLOCK_EINGANG + 200 * 12 + 199 == 132599 and "130000 bis 132599" in README           # 13 Fälle zu je 200 Zufalls-Seeds, i = 0 bis 12


def test_jede_plateauzahl_in_readme_und_app_steht_mit_l_r_und_raeumzeitart():
    geprueft = 0
    for name, text in (("README", README), ("app", APP)):
        for zeile in text.splitlines():
            if re.search(r"Plateau[^.;?]{0,80}?(?<![0-9,])(?!100 %)[0-9]+(?:,[0-9]+)? ?%", zeile):
                assert "L = " in zeile and "r = " in zeile and ("geometrisch" in zeile or "konstant" in zeile or "Räumzeitart" in zeile), (name, zeile[:160])
                geprueft += 1
    assert geprueft >= 4                                                                         # die Prüfung ist nicht leer
    for nr, text in [(r["nr"], r["aussage"] + " " + r["gemessen"]) for r in D.bestaetigung() if "Plateau" in r["aussage"] + r["gemessen"]]:
        assert "L = " in text and "r = " in text and ("geometrisch" in text or "konstant" in text), nr
    for _, _, text in D.kernfragen():
        if "Plateau" in text and "%" in text and "„mehr Plateau“" not in text:
            assert "L = " in text and "r = " in text and ("geometrisch" in text or "konstant" in text), text[:120]


def test_plateauwerte_des_haupttextes_gleich_den_daten():
    p = {q: D.kurve_einstellung(60, q)["plateau"] for q in (1, 2, 4)}
    assert [round(p[q], 1) for q in (1, 2, 4)] == [65.0, 80.3, 86.7]
    assert "65,0 / 80,3 / 86,7 % der Nennkapazität für q = 1 / 2 / 4" in README
    g = D.warten_anteile()
    assert round(min(v for k, v in g.items() if k[0] >= 120), 3) == 0.902 and round(g[(30, 2)], 3) == 0.432 and round(g[(30, 4)], 3) == 0.379
    assert round(ev.heisseste_in_nennkapazitaet(100.0, D.kurve_einstellung(60, 2, 0.5)["max_anteil"]), 1) == 66.3


# ---------------------------------------------------------------- Zahlen ohne Quelle
# Zahlen, die in der README stehen und weder aus den gespeicherten Messungen noch aus den Tests stammen: je Zahl, woraus sie folgt
STRUKTUR = {
    "0": "Abweichungen, Funde, Hysterese", "2": "q, Wiederholungen", "3": "Zählgrenze 3, q, Länge des kleinsten Falls", "4": "q, Stellen, Mindestabstand", "5": "Rutschenzahl pro Schritt, Schwelle 5 Pp, Spalte",
    "6": "Ring der Länge 6", "12": "Rutschen, r", "13": "Fälle", "16": "r", "24": "r", "30": "L", "32": "r", "36": "Ziele", "48": "r", "60": "L, Konfigurationen", "120": "L, Zustände, Reihen",
    "240": "L", "960": "L", "10": "Ring L = 10, Reihen, Obergrenze der Laufzeit im Test", "100": "Prozent der Kapazität", "150": "Läufe des Prüfers", "200": "Zufalls-Seeds je Fall",
    "300": "Konfigurationen, Ticks des Ausschnitts der Draufsicht (SZENE_DAUER, geprüft in test_szene.py)", "220": "Konfigurationen", "35": "Handwerte", "47": "Prüfungen des eingefrorenen Handbeispiels", "11": "Prüfarten", 
    "30000": "Lauflänge", "6000": "Einschwingzeit", "0,5": "Last, Zipf-Schiefe, Anteil", "1,3": "Last", "1,10": "Last", "1,30": "Last",
    "0,3": "Band der Eingangsprüfung (EINGANG_BAND_REL)", "0,25": "Erwartung der Laufzeit eines Laufs (BAU_HYPOTHESEN K11)", "0,8": "Last der Negativkontrolle",
    "43": "Zustände der Kette für L = 3", "92": "Zustände (92 359)", "359": "Zustände (92 359)",
    "12400": "Zufalls-Seed", "12415": "Zufalls-Seed", "12416": "Zufalls-Seed", "12427": "Zufalls-Seed", "12428": "Zufalls-Seed", "12439": "Zufalls-Seed", "12440": "Zufalls-Seed",
    "12449": "Zufalls-Seed", "12450": "Zufalls-Seed", "12499": "Zufalls-Seed", "130000": "Zufalls-Seed", "132599": "Zufalls-Seed", "133000": "Zufalls-Seed", "133039": "Zufalls-Seed",
    "31000": "Zufalls-Seed des Abgleichs", "40": "gemeinsame Zufalls-Seeds", "52": "Einstellungen", "25": "Einstellungen", "72": "Zellen", 
    "1,5": "Pp", "2,7": "Pp", "106": "Bandgrenze", "97": "Bandgrenze", "0,97": "Bandgrenze", "0,88": "Band", "0,90": "Schwelle (WARTEN_SCHWELLE)", "0,85": "Schwelle",
    "0,83": "Band", "0,95": "Band", "4,0": "Band", "6,5": "Band", "63": "Band", "67": "Band", "78": "Band", "82,5": "Band", "84": "Band", "89": "Band", "0,10": "Schwelle K-b",
    
}
ZAHL = re.compile(r"(?<![\w,./])\d+(?:,\d+)?(?![\w/])")


def _readme_ohne_code_und_links():
    t = re.sub(r"```.*?```", "", README, flags=re.S)
    t = re.sub(r"`[^`]*`", "", t)
    t = re.sub(r"\]\([^)]*\)", "]", t)
    return t


def _zahlen_aus_den_daten():
    texte = [r[k] for r in D.bestaetigung() for k in ("aussage", "gemessen")] + [r["nr"] for r in D.bestaetigung()]
    texte += [t for _, _, t in D.kernfragen()] + [titel for titel, _, _ in D.kernfragen()] + [t for _, t in D.nicht_bestaetigt()] + [k for k, _ in D.nicht_bestaetigt()]
    texte += [D.abschalt_text(), D.pruefer_text(), D.nicht_enthalten_text(), D.gemeinsame_seeds_verdikt()[1]]
    _, abdeckung = HI.pruefer_richtige_laeufe(150)
    texte += [str(n) for n in abdeckung.values()]
    return {m for t in texte for m in ZAHL.findall(t)}


def test_jede_zahl_der_readme_hat_eine_quelle():
    quelle = _zahlen_aus_den_daten() | set(STRUKTUR)
    # Zeilen der Dateitabelle und die Testzahl (prüft readme_test_counts.py) gehören nicht zu den Aussagen
    text = "\n".join(z for z in _readme_ohne_code_und_links().splitlines() if not z.startswith("| `") and not re.search(r"\d+ Tests", z))
    ohne = sorted({m for m in ZAHL.findall(text.replace("−", "-").replace("SHA-256", "SHA")) if m.lstrip("-") not in quelle})
    assert not ohne, "Zahlen ohne Quelle in der README: %s" % ohne


def test_jede_zahl_der_struktur_liste_kommt_in_der_readme_vor():
    """Keine Vorratseinträge: eine Zahl in STRUKTUR muss in der README stehen, sonst verdeckt sie später eine Zahl ohne Quelle."""
    text = "\n".join(z for z in _readme_ohne_code_und_links().splitlines() if not z.startswith("| `") and not re.search(r"\d+ Tests", z)).replace("−", "-")
    vorhanden = set(ZAHL.findall(text))
    ueberfluessig = sorted(k for k in STRUKTUR if k not in vorhanden and k not in _zahlen_aus_den_daten())
    assert not ueberfluessig, "Einträge in STRUKTUR ohne Vorkommen in der README: %s" % ueberfluessig


def test_die_zahlen_der_struktur_liste_sind_nicht_beliebig():
    """Die Konstanten, die in STRUKTUR erklärt werden, stimmen mit dem Kern überein."""
    assert C.EINGANG_BAND_REL == 0.003 and C.WARTEN_SCHWELLE == 0.90 and C.K_B_SPRUNG == 0.10 and C.K_C_UNTERSCHIED == 0.05 and C.RING_PUFFER_PP == 1.0
    assert (D.BAND_A2[1], D.BAND_A2[2], D.BAND_A2[4]) == ((63.0, 67.0), (78.0, 82.5), (84.0, 89.0)) and D.BAND_A5 == (97.0, 106.0) and D.BAND_A7 == (0.83, 0.95) and D.BAND_N1F == (4.0, 6.5)
    zeit = _quelle("test_kern_ring.py")
    assert "Erwartung etwa 0,25 s" in zeit and "< 10.0" in zeit                                  # getestet wird nur die großzügige Obergrenze von 10 Sekunden


# ---------------------------------------------------------------- Wortwahl
def test_keine_verbotenen_woerter_in_readme_app_kern_und_modulen():
    dateien = [DEMO / "README.md", DEMO / "app.py", DEMO / "KERN.md"] + sorted(DEMO.glob("rsr_*.py"))
    for datei in dateien:
        t = datei.read_text(encoding="utf-8")
        assert not re.search(r"(trägt|tragen|tragend|Saatwert|Schwanz)", t, flags=re.I), datei.name
        assert not re.search(r"(?<!Zufalls-)Seeds?\b", t), datei.name


def test_digitaler_zwilling_nur_als_verneinung_und_keine_neuheitsaussage():
    for name, t in (("README", README), ("app", APP)):
        for m in re.finditer(r"digitale[rn]? Zwilling", t):
            assert t[max(0, m.start() - 5):m.start()] == "kein ", name
        assert not re.search(r"\b(erstmals|erstmalig|neuartig|als erste[rs]?|noch nie|einzigartig|bahnbrechend)\b", t, flags=re.I), name
    hinweis = "nicht an eine reale Anlage angebunden"
    assert README.count(hinweis) >= 1 and APP.count(hinweis) >= 2


def test_ueberlaufrutsche_und_rundenobergrenze_stehen_als_nicht_gebaut_ohne_link_und_ohne_stueckname():
    abschnitt = README.split("## Bewusst nicht enthalten")[1].split("## Quellenstufen")[0]
    assert "Überlaufrutsche und Rundenobergrenze" in abschnitt and "nicht gebaut" in abschnitt
    for text in (README, APP, D.nicht_enthalten_text()):
        assert not re.search(r"\bP1b?\b|\bP[24]\b|Paket-Hub|drehkreuz-(gesamt|zuordnung)", text)       # keine Namen unveröffentlichter Stücke, Linien oder Demos
    assert "](" not in abschnitt and "github.com" not in abschnitt                              # dazu gibt es nichts Veröffentlichtes: kein Link


def test_a5_die_umrechnung_auf_die_heisseste_rutsche_erklaert_den_unterschied_zur_eigenen_auslastung():
    """Plateau der heißesten Rutsche (Plateau × m × 12) mal Anteil/m gleich ihrer gezählten Auslastung (Räumungen × r); der Anteil an allen Räumungen ist kleiner als m."""
    anteil = D.heisseste_anteil_raeumungen()
    zipf = {(e["q"], e["L"]): e for e in D.lade("kurve")["auswertung"]["einstellungen"] if e["gruppe"] == "B"}
    m = zipf[(2, 30)]["max_anteil"]
    assert round(m, 4) == 0.1257
    for q in (2, 4):
        for L in (30, 60, 120):
            e = zipf[(q, L)]
            assert anteil[(L, q)] < m
            assert abs(e["plateau_pct_heisseste"] * anteil[(L, q)] / m - e["heisseste_auslastung_pct"]) < 0.5, (L, q)
    assert (round(100 * min(anteil[(L, q)] for q in (2, 4) for L in (30, 60, 120)), 2), round(100 * max(anteil[(L, q)] for q in (2, 4) for L in (30, 60, 120)), 2)) == (12.04, 12.47)
