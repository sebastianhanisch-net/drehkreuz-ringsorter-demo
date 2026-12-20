"""Konstanten des Ringsorters: Modellannahmen, Raster der Vorrechnung, Schwellen der Verdikte, Auswahl der Regler, Presets und Farben.

Alles Modellannahmen, keine Branchendaten. Die Auswahl der Regler (`OPTIONEN`) ist endlich, damit die Adresszeile nur Werte übernimmt, für die es eine Vorrechnung
oder eine Live-Rechnung gibt. Die Kern-Prüfsumme (tests/kern_pruefsummen.json) gilt nicht für diese Datei."""

UNENDLICH = 10 ** 9                 # Rutschenkapazität q = ∞
C_RUTSCHEN = 12                     # Zahl der Rutschen
D_ZIELE = 36                        # Zahl der Ziele
ZAEHLGRENZE = 3                     # Regel G: höchstens 3 Ziele je Rutsche (fixiert die Zuordnung)
K_STELLEN, G_ABSTAND = 4, 4         # Eingabestellen und Mindestabstand zwischen zwei Eingaben einer Stelle (Ticks)
L_STANDARD, R_STANDARD = 60, 24     # Ringplätze und mittlere Räumzeit (Ticks)
L_WERTE = (30, 60, 120, 240)
R_WERTE = (12, 16, 24, 32, 48)
Q_WERTE = (1, 2, 3, 4)
ART_GEO, ART_KONSTANT = "geo", "det"

# Zwecke der Zufallsströme: ein Strom je (Zufalls-Seed, Zweck, Nummer)
ZW_ANKUNFT, ZW_ZIEL, ZW_RAEUMZEIT = 1, 2, 3

# Messfenster eines offenen Laufs und Plateau
T_LAUF, WARM, TAIL = 30000, 6000, 2000
PLATEAU_LASTEN = (1.10, 1.15, 1.20, 1.25, 1.30)
LASTEN_RASTER = tuple(round(0.5 + 0.05 * i, 2) for i in range(17))

# Zufalls-Seeds des Baus (BAU_HYPOTHESEN.md): Raster, Warten, Bestätigung, Hysterese, Tests
SEEDS_RASTER = tuple(range(12400, 12416))
SEEDS_WARTEN = tuple(range(12416, 12428))
SEEDS_BESTAETIGUNG = tuple(range(12428, 12440))
SEEDS_HYSTERESE = tuple(range(12440, 12450))
SEEDS_TESTS = tuple(range(12450, 12500))
SEED_BLOCK_EINGANG = 130000         # Eingangsprüfung: 130000 + 200·i + j

# Schwellen der Verdikte (vorab festgelegt, BAU_HYPOTHESEN.md)
K_A_ANTEIL = 0.95                   # K-a: X(1,30) unter 95 % des Höchstwerts und ≥ 2 SE
K_B_SPRUNG = 0.10                   # K-b: f steigt je 0,05 in ρ um ≥ 0,10
K_C_UNTERSCHIED = 0.05              # K-c: voller gegen leerer Start ≥ 5 % und ≥ 2 SE
RING_PUFFER_PP = 1.0                # „Ring ist kein Puffer“: P(120) ≤ P(60) + 1 Pp
WARTEN_SCHWELLE = 0.90              # Anteil „frei, Paket im Ring“ ab L = 120
EINGANG_BAND_REL = 0.003            # Eingangsprüfung: relative Abweichung des Durchsatzes höchstens 0,3 %
EINGANG_Z_MAX = 4.0


# ======================================================================================================================================================
# Regler der App (Auswahl endlich), Presets, Farben. Schlüssel -> (Adressparameter, Standardwert, Auswahl)
# ======================================================================================================================================================
RHO_WERTE = LASTEN_RASTER           # Lasten, für die es eine Vorrechnung gibt (0,5 bis 1,3, nicht 0,3 bis 1,5); darüber und darunter ist nichts vorgerechnet
OPTIONEN = {
    "l_regler": ("l", 60, L_WERTE),
    "q_regler": ("q", 2, (1, 2, 4)),
    "r_regler": ("r", 24, R_WERTE),
    "art_regler": ("art", ART_GEO, (ART_GEO, ART_KONSTANT)),
    "s_regler": ("s", 0.0, (0.0, 0.5)),
    "rho_regler": ("rho", 1.2, RHO_WERTE),
    "seeds_regler": ("n", 4, (2, 3, 4, 6, 8)),
    "q5_regler": ("q5", 1, (1, 2)),
    "p0_regler": ("p0", 0.5, (0.5, 0.7)),
}
LIVE_SEEDS = SEEDS_RASTER           # Live: die ersten n Zufalls-Seeds des Rasters

PRESETS = {
    "Standardring": {},
    "Großer Ring (L = 240, q = 4)": {"l_regler": 240, "q_regler": 4},
    "Kleiner Ring (L = 30)": {"l_regler": 30},
    "Langsamer Räumer (r = 48)": {"r_regler": 48},
    "Konstante Räumzeit (q = 4)": {"art_regler": ART_KONSTANT, "q_regler": 4},
    "Schiefe Ziele (Zipf s = 0,5)": {"s_regler": 0.5, "q_regler": 4},
    "Kleiner Fall von Hand": {"q_regler": 1, "q5_regler": 2, "p0_regler": 0.7},
}
PRESET_HELP = {
    "Standardring": "60 Plätze, 12 Rutschen, Kapazität q = 2, mittlere Räumzeit 24 Ticks geometrisch, gleichverteilte Ziele, Last 1,2.",
    "Großer Ring (L = 240, q = 4)": "Vierfach größerer Ring bei Rutschenkapazität 4: das Plateau liegt dort am höchsten (unter den zwölf vorgerechneten Einstellungen bei r = 24 Ticks, geometrisch, gleichverteilte Ziele).",
    "Kleiner Ring (L = 30)": "Halber Ring: bei q = 2 und 4 liegt das Plateau niedriger, bei q = 1 kaum.",
    "Langsamer Räumer (r = 48)": "Doppelt so lange Räumzeit: die Nennkapazität C/r halbiert sich, das Plateau in Prozent steigt trotzdem.",
    "Konstante Räumzeit (q = 4)": "Räumzeit konstant 24 Ticks statt geometrisch verteilt mit Mittel 24, Rutschenkapazität 4: bei q = 2 und 4 liegt das Plateau höher als bei geometrischer Räumzeit, bei q = 1 niedriger.",
    "Schiefe Ziele (Zipf s = 0,5)": "Ziele nach Zipf mit s = 0,5 und q = 4: bei L = 30 bis 120 (r = 24 Ticks, geometrisch) bekommt die heißeste Rutsche rechnerisch 102 bis 106 % ihrer Kapazität zugeteilt (aus dem Plateau mit dem Anteil 12,57 % umgerechnet, nicht in Nennkapazität); gemessen läuft sie (q = 2 und 4) mit 99,7 bis 101,4 % Auslastung, ihr Anteil an den Räumungen ist kleiner als 12,57 %, warum, ist nicht geklärt.",
    "Kleiner Fall von Hand": "Der Ring der Länge 6 mit zwei Rutschen (E5): Rutschenkapazität 2 und Anteil 0,7 / 0,3 in der exakten Kette.",
}

COLOR_Q = {1: "#d62728", 2: "#ff7f0e", 3: "#8c564b", 4: "#2F6B65", "inf": "#7f7f7f"}
COLOR_GEO, COLOR_DET = "#4c78a8", "#e45756"
COLOR_SCHRANKE = "rgba(120,120,120,0.9)"
COLOR_BELEGT, COLOR_MIT, COLOR_OHNE = "#2F6B65", "#f2a900", "#bbbbbb"
