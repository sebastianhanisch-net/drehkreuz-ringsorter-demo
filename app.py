"""Wann verliert ein Ringsorter Durchsatz? Plateau, Ringgröße, Räumzeit und Warten - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ausgedachtes Modell, keine Branchendaten. Gemessene Zahlen stehen in data/*.json (Vorrechnung mit `tools/`), die Live-Rechnungen sind kleine Fassungen davon.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import rsr_constants as C
import rsr_daten as D
import rsr_evaluation as ev
import rsr_live as LV
import rsr_szene as SZ
from rsr_evaluation import de
from rsr_layout import dunkles_design, kopf_css
from rsr_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from rsr_visualization import (
    build_f,
    build_kurve,
    build_plateau_l,
    build_plateau_r,
    build_warten,
    build_z,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wann verliert ein Ringsorter Durchsatz? – Sebastian Hanisch", layout="wide")


# ---------------------------------------------------------------- Live-Rechnungen (gecacht, im Spinner)
@st.cache_data(show_spinner=False)
def _einzellauf(L, q, s, r, art, rho, seed):
    return LV.lauf_offen(L, q, s, r, art, rho, seed, zaehle=True, pruefen=True)


@st.cache_data(show_spinner=False)
def _szene(L, q, s, r, art, rho, seed):
    """Szene der Draufsicht: ein Lauf bis zum Ende des Ausschnitts (Bruchteil einer Sekunde), die Szene bildet nur sein Protokoll ab."""
    return SZ.szene_live(L, q, s, r, art, rho, seed)


@st.cache_data(show_spinner=False)
def _plateau(L, q, s, r, art, n):
    return LV.plateau_live(L, q, s, r, art, n)


@st.cache_data(show_spinner=False)
def _plateau_je_l(q, s, r, art, n):
    return {L: LV.kurve_live(L, q, s, r, art, C.PLATEAU_LASTEN, n) for L in C.L_WERTE}


@st.cache_data(show_spinner=False)
def _plateau_je_art(L, q, s, r, n):
    return {art: LV.kurve_live(L, q, s, r, art, C.PLATEAU_LASTEN, n) for art in (C.ART_GEO, C.ART_KONSTANT)}


@st.cache_data(show_spinner=False)
def _warten(L, q, r, art, rho, n):
    return LV.warten_live(L, q, r, art, rho, n)


@st.cache_data(show_spinner=False)
def _kette(q, p0):
    return LV.kette_live(q, p0)


@st.cache_data(show_spinner=False)
def _hand(q):
    return LV.handtabelle(q)


def zeige(verdikt):
    """Verdikt aus den reinen Funktionen von rsr_evaluation: (Art, Text) -> st.success / st.info / st.warning."""
    art, text = verdikt
    getattr(st, art)(text)


def live_block(key, knopf, args, rechne, zeichne, dauer):
    """Live-Rechnung auf Knopfdruck: das Ergebnis bleibt stehen, solange die Einstellungen dieselben sind (eigener Knopf, Spinner, Prüfung gegen die aktuelle Einstellung)."""
    if st.button(knopf, key="start_" + key, help="Rechnet mit den Reglern der Seitenleiste. " + dauer):
        st.session_state["live_" + key] = args
    if st.session_state.get("live_" + key) == args:
        with st.spinner("Rechne live (%s) ..." % dauer):
            erg = rechne(*args)
        zeichne(erg)
    elif "live_" + key in st.session_state:
        st.caption("Die Einstellungen haben sich geändert: Knopf erneut drücken, um neu zu rechnen.")


def sekunden(laeufe):
    """Ungefähre Dauer in Sekunden (ein Lauf mit 30 000 Ticks braucht 0,3 bis 0,5 s)."""
    return "etwa %d bis %d Sekunden" % (max(1, round(0.3 * laeufe)), max(2, round(0.5 * laeufe)))


def komma1(v):
    return de(float(v), 1)


def art_name(a):
    return {C.ART_GEO: "geometrisch (Mittel r)", C.ART_KONSTANT: "konstant (r)"}[a]


# ---------------------------------------------------------------- Kopf und Einleitung
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎡 Wann verliert ein Ringsorter Durchsatz?")
st.markdown(
    """
Ein **Ringsorter** fährt Pakete auf einem umlaufenden Ring an **Rutschen** vorbei; ist die Rutsche des Pakets voll, fährt es eine Runde weiter (**Verpasser**). Kommen mehr Pakete,
als der Ring abfertigen kann, stellt sich die Frage: **Kippt** der Ring (der Durchsatz fällt, Pakete kreisen immer länger), oder **sättigt** er auf einem Plateau? Die Demo misst das in einem
**ausgedachten Modell** (keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden) und zeigt, wovon das Plateau abhängt: von der Rutschenkapazität, der Ringgröße und der Räumzeit, und warum es unter 100 % der
Nennkapazität bleibt.

Weiter unten: die **Kernfragen** mit gemessenen Verdikten, die **Draufsicht** eines Laufs zum Abspielen, fünf **Reiter** (E1, E2, E3, E4, E5) mit Live-Rechnung, die **Bestätigung auf anderen Zufalls-Seeds**, die **Abschaltprüfung**,
was **nicht bestätigt** ist, und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ringsorter-durchsatz-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein **Ringsorter** führt Pakete auf einem umlaufenden Ring an **Rutschen** vorbei. Ist die Rutsche eines Pakets voll, fährt es eine Runde weiter. Kommen mehr Pakete, als die Anlage abfertigen kann, fragt die Demo: Kippt der Ring, bricht also die Leistung ein, oder pendelt sie sich auf einem **Plateau** ein? In diesem ausgedachten Modell kippt er nicht, das Plateau liegt aber unter der rechnerischen Höchstleistung. Wie hoch es liegt, hängt von der Ringlänge, der Räumzeit (der Zeit, bis eine Rutsche wieder frei ist) und dem Platz in den Rutschen ab. Die Parameter sind selbst gesetzt, es gibt keine Branchendaten und keine Anbindung an eine echte Anlage. Alle Ergebnisse gelten nur für dieses Modell mit den gezeigten Einstellungen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/ringsorter-durchsatz-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.warning(
    "**Ausgedachtes Modell, keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden.** Alle Zahlen sind Ergebnisse dieses Modells bei den genannten Einstellungen (12 Rutschen, 36 Ziele, 4 Eingabestellen); "
    "sie sagen nichts über reale Anlagen. Ein Plateau steht immer mit Ringplätzen L, mittlerer Räumzeit r und Räumzeitart. Quellenstufen: das Modell und seine Zahlen sind eigene Messungen "
    "(Stufe: gemessen); die Schranke „Ring voll“ ist eine Näherung (unabhängige Durchfahrten, nur geometrische Räumzeit); die exakte Kette ist gerechnet und gegen die Simulation geprüft; "
    "Aussagen über reale Ringsorter stützen sich auf keine Quelle."
)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Ring und Rutschen")
    L = st.select_slider("Ringplätze L", options=list(C.L_WERTE), key="l_regler", help="Zahl der Plätze auf dem Ring; 12 Rutschen und 4 Eingabestellen liegen gleichmäßig verteilt.")
    q = st.select_slider("Rutschenkapazität q", options=[1, 2, 4], key="q_regler", help="Wie viele Pakete gleichzeitig in einer Rutsche sein dürfen (das geräumte eingeschlossen). Ein Räumer je Rutsche. "
                         "Vorgerechnet sind q = 1, 2, 4 (q = 3 und q = ∞ nur bei L = 60 und r = 24 Ticks).")
    r = st.select_slider("Mittlere Räumzeit r (Ticks)", options=list(C.R_WERTE), key="r_regler", help="Die Nennkapazität ist 12/r Räumungen je Tick: sie sinkt, wenn r steigt. Bei r = 12 geben die vier Stellen höchstens ein Paket je Tick auf.")
    art = st.radio("Räumzeit", options=[C.ART_GEO, C.ART_KONSTANT], key="art_regler", format_func=art_name, help="Geometrisch verteilt (Werte 1, 2, 3, ...) oder konstant, jeweils mit Mittel r.")
    s = st.radio("Ziele", options=[0.0, 0.5], key="s_regler", format_func=lambda v: "gleichverteilt (s = 0)" if v == 0.0 else "Zipf-Gewichte mit s = 0,5",
                 help="Zipf: das Gewicht des Ziels d ist proportional zu 1/(d+1)^s. Bei s = 0,5 hat die heißeste Rutsche (Regel G, höchstens 3 Ziele je Rutsche) 12,57 % aller Pakete.")
    st.header("📈 Last und Live-Rechnung")
    rho = st.select_slider("Last ρ (Live-Einzellauf)", options=list(C.RHO_WERTE), key="rho_regler", format_func=lambda v: de(v, 2),
                           help="Zufluss in Einheiten der Nennkapazität der heißesten Rutsche. Vorgerechnet sind die Lasten 0,5 bis 1,3; der Regler endet dort.")
    n_seeds = st.select_slider("Zufalls-Seeds live", options=[2, 3, 4, 6, 8], key="seeds_regler",
                               help="Die Live-Rechnungen nehmen die ersten n Zufalls-Seeds des Rasters (12400 bis 12415), für alle Lasten dieselben. Mehr Zufalls-Seeds: genauer, aber langsamer.")
    st.header("🔬 Kleiner Fall (E5)")
    q5 = st.radio("Kapazität q (kleiner Fall)", options=[1, 2], key="q5_regler", horizontal=True, help="Ring der Länge 6 mit zwei Rutschen auf den Plätzen 2 und 5 (Handtabelle); für die exakte Kette der Ring der Länge 3.")
    p0 = st.radio("Anteil der Rutsche 0 (Kette)", options=[0.5, 0.7], key="p0_regler", format_func=lambda v: de(v, 1), horizontal=True, help="Anteil der Pakete, die zu Rutsche 0 gehören; der Rest zu Rutsche 1.")

sync_query_params({k: st.session_state[k] for k in C.OPTIONEN})

# ---------------------------------------------------------------- Annahmen
with st.expander("📋 Annahmen des Modells (alle Zahlen gelten nur dafür)", expanded=True):
    st.markdown(
        """
* **Ring:** L Plätze (30, 60, 120 oder 240; im Standardfall 60), ein Ringschritt je Tick; **12 Rutschen** gleichmäßig am Ring; **4 Eingabestellen** mit gemeinsamer Warteschlange und mindestens 4 Ticks zwischen zwei Eingaben einer Stelle.
* **Rutschen:** Kapazität q, ein Räumer je Rutsche; ist die Rutsche beim Vorbeifahren voll, fährt das Paket eine Runde weiter. Die Räumzeit ist geometrisch verteilt oder konstant, jeweils mit Mittel r Ticks.
* **Ziele:** 36 Ziele, gleichverteilt oder nach Zipf; jedes Ziel gehört zu genau einer Rutsche (Regel G: höchstens 3 Ziele je Rutsche, Last gleichmäßig verteilt).
* **Zufluss:** Poisson-Ankünfte je Tick. Die Last ρ misst den Zufluss in Einheiten dessen, was die heißeste Rutsche räumen kann; die **Nennkapazität** ist 12/r Räumungen je Tick. Lauflänge 30 000 Ticks, davon 6 000 Einschwingzeit.
* **Plateau:** Mittel des Durchsatzes über die Lasten 1,10 bis 1,30 je Zufalls-Seed, dann Mittel und Standardfehler über die Zufalls-Seeds; in **Prozent der Nennkapazität 12/r**. Bei verschiedenen r ist das eine andere Bezugsgröße (E3).
* **Zählungen** zählen Einstellungen, Zellen oder Fälle, nie Läufe. Alle Zahlen stehen mit ihrer Voraussetzung im Satz.
"""
    )

# ---------------------------------------------------------------- Kernfragen
st.markdown("## ❓ Kernfragen und gemessene Verdikte")
st.caption("Vorgerechnet mit `tools/rsr_make_*.py` (Zufalls-Seeds 12400 bis 12439, Eingangsprüfung ab 130000). Jede Zahl steht mit Bezug und Voraussetzung im Satz.")
for titel, art_k, text in D.kernfragen():
    st.markdown("**%s**" % titel)
    getattr(st, art_k)(text)

# ---------------------------------------------------------------- Draufsicht
ziele_text_kurz = "Zipf-Ziele s = 0,5" if s == 0.5 else "gleichverteilte Ziele"
st.markdown("## 🗺️ Draufsicht")
st.caption(
    "Gezeigt wird ein Lauf mit den Reglern der Seitenleiste (%s, %s, Last ρ = %s) und dem ersten Zufalls-Seed des Rasters (%d): die Ticks %d bis %d, also der Beginn des Messfensters. "
    "Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab; Zähler gelten nur für diesen Ausschnitt. Die Farbe eines Pakets ist seine Zielrutsche, ein Paket mit rotem Rand ist an einer vollen Rutsche "
    "vorbeigefahren (Verpasser). Der Lauf ist derselbe wie der Einzellauf in E1, nur kürzer." % (ev.voraussetzung(L, r, art), ziele_text_kurz, de(rho, 2), C.LIVE_SEEDS[0], SZ.SZENE_AB, SZ.SZENE_AB + SZ.SZENE_DAUER - 1)
)
with st.spinner("Rechne den Lauf für die Draufsicht ..."):
    szene = _szene(L, q, s, r, art, rho, C.LIVE_SEEDS[0])
st.iframe(SZ.seite([("%s, q = %d, Last %s, Zufalls-Seed %d" % (ev.voraussetzung(L, r, art), q, de(rho, 2), C.LIVE_SEEDS[0]), szene)], dunkles_design()), height="content")

st.markdown("---")

# ---------------------------------------------------------------- Reiter
tab1, tab2, tab3, tab4, tab5 = st.tabs(["E1 Kippt der Ring?", "E2 Ringgröße", "E3 Räumzeit", "E4 Warten", "E5 Kleiner Fall"])
vg = D.vorgerechnet(L, q, s, r, art)
voraus = ev.voraussetzung(L, r, art)
ziele_text = "Zipf-Ziele s = 0,5" if s == 0.5 else "gleichverteilte Ziele"
voraus_z = "%s, %s" % (voraus, ziele_text)      # Bezug eines Plateaus aus E1, E2 und E3 (live): auch die Ziele

# ---- E1
with tab1:
    st.subheader("🔬 E1: Kippt der Ring bei Überlast?")
    st.markdown(
        "**Frage:** Fällt der Durchsatz ab, wenn der Zufluss die Nennkapazität übersteigt, oder bleibt er auf einem Plateau? „Kippt“ heißt hier: K-a (Durchsatz bei Last 1,3 unter 95 % des Höchstwerts und mindestens zwei Standardfehler darunter), "
        "K-b (der Anteil der Pakete mit Verpasser springt je 0,05 Last um mindestens 0,10) oder K-c (voller gegen leerer Start unterscheidet sich um mindestens 5 % und mindestens zwei Standardfehler)."
    )
    kz = D.kippen_zaehlung()
    zeige(ev.verdikt_kippen(kz["ka"], kz["kb"], kz["kc"], kz["einstellungen_a"], kz["einstellungen_b"], kz["zellen_c"]))
    st.caption("Hysterese (gemessen nur für L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch): der größte Unterschied zwischen vollem und leerem Start ist %s %% (L = 240, q = 1, Last 0,9; Schwelle 5 %%); %d der %d Zellen haben mindestens zwei Standardfehler. K-b ist am knappsten bei q = 4 "
               "(größter Sprung %s, Schwelle 0,10)." % (de(100 * kz["groesster_unterschied_c"], 2), kz["zellen_2se"], kz["zellen_c"], de(D.groesster_f_schritt(), 3)))
    st.markdown("**Vorgerechnet für Ihre Einstellung** (%s):" % voraus_z)
    if vg is None:
        st.info("Für diese Einstellung ist nichts vorgerechnet. Vorgerechnet sind: r = 24 Ticks geometrisch mit L = 30 bis 240 und q = 1, 2, 4 (Zipf s = 0,5 nur bis L = 120), und L = 60 mit gleichverteilten "
                "Zielen bei r = 12 bis 48 für beide Räumzeitarten. Mit dem Knopf unten rechnen Sie die Einstellung live.")
    else:
        st.plotly_chart(build_kurve(vg["lasten"], vg["x_pct"], vg["plateau"], vg["schranke"]), width="stretch", key="e1_kurve")
        st.caption("Plateau %s (Standardfehler %s) %% der Nennkapazität (%s)%s." % (de(vg["plateau"]), de(vg["se"]), voraus_z,
                                                                                    "; Schranke „Ring voll“ %s %%" % de(vg["schranke"]) if vg["schranke"] else ""))
        if vg["f"]:
            st.plotly_chart(build_f(vg["lasten"], vg["f"]), width="stretch", key="e1_f")
        if s == 0.5:
            e_z = D.kurve_einstellung(L, q, s)
            st.caption("Zipf-Ziele: die heißeste Rutsche arbeitet zu %s %% ihrer Kapazität und ist zu %s der Zeit belegt (Plateau %s %% ihrer Kapazität, umgerechnet als Plateau × Anteil ihrer Pakete × 12, %s)." % (
                de(e_z["heisseste_auslastung_pct"]), de(e_z["heisseste_belegt"], 3), de(e_z["plateau_pct_heisseste"]), voraus_z))
            zeige(ev.verdikt_zaehleinheit(100.0, e_z["max_anteil"]))
    st.markdown("**Live mit Ihren Einstellungen** (Einzellauf bei Last %s, erster Zufalls-Seed %d):" % (de(rho, 2), C.LIVE_SEEDS[0]))
    with st.spinner("Rechne einen Lauf (etwa 1 Sekunde) ..."):
        e1 = _einzellauf(L, q, s, r, art, rho, C.LIVE_SEEDS[0])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Durchsatz (Räumungen je Tick)", de(e1["x"], 3))
    c2.metric("Prozent der Nennkapazität 12/%d" % r, de(e1["prozent"]))
    c3.metric("Anteil mit Verpasser f", de(e1["f"], 2))
    c4.metric("Verpasser je Paket", de(e1["verpasser"], 2))
    st.caption("Der Protokollprüfer fand in diesem Lauf %d Verstöße (Prüfung nur aus den Zeitstempeln, ohne den Simulator). Ein einzelner Zufalls-Seed ist eine Probe, kein Plateau." % e1["funde"])
    args1 = (L, q, s, r, art, n_seeds)

    def zeichne1(e):
        st.plotly_chart(build_kurve(vg["lasten"] if vg else (), vg["x_pct"] if vg else None, vg["plateau"] if vg else None, vg["schranke"] if vg else None,
                                    live={k: v for k, v in e["punkte"].items()}), width="stretch", key="e1_live")
        st.info("**Live-Plateau:** %s (Standardfehler %s) %% der Nennkapazität (%s, Lasten 1,10 bis 1,30, %d Zufalls-Seeds)." % (de(e["plateau"]), de(e["plateau_se"]), voraus_z, e["n"]))

    live_block("plateau", "Plateau live rechnen", args1, _plateau, zeichne1, sekunden(8 * n_seeds))
    st.info(
        "**Falle:** Ein Plateau in Prozent der Nennkapazität ist nicht „der Ring schafft so viel“, solange r nicht dabeisteht (E3). **Grenzen:** Kippen ist für diese Bauart und dieses Raster geprüft (Lasten 0,5 bis 1,3, "
        "Rutschenkapazität bis 4, Ringe bis 960 Plätze bei q = 4); Hysterese und K-b sind nur für r = 24 Ticks und geometrische Räumzeit gemessen."
    )

# ---- E2
with tab2:
    st.subheader("🔬 E2: Hängt das Plateau an der Ringgröße?")
    st.markdown("**Frage:** Hilft ein größerer Ring (mehr Platz zum Kreisen) beim Plateau, oder ist er (wie bei q = 1) kein Puffer? Gleichverteilte Ziele, geometrische Räumzeit, vorgerechnet für r = 12, 24 und 48 Ticks.")
    r_gezeigt = r if r in (12, 24, 48) else 24
    if r_gezeigt != r:
        st.caption("Für r = %d ist die Ringgröße nicht vorgerechnet; gezeigt wird r = 24 Ticks." % r)
    daten2 = {qq: D.plateau_je_l(qq, r_gezeigt) for qq in (1, 2, 4)}
    st.plotly_chart(build_plateau_l(daten2), width="stretch", key="e2_l")
    for qq in (1, 2, 4):
        pl = {LL: v[0] for LL, v in daten2[qq].items()}
        zeige(ev.verdikt_ringgroesse(pl, qq, r_gezeigt, C.ART_GEO))
    st.markdown("**Große Ringe** (q = 4, r = 24 Ticks, geometrisch, gleichverteilte Ziele):")
    gr = D.grosse_ringe()
    st.dataframe([{"Ringplätze L": LL, "Plateau (% der Nennkapazität)": round(v[0], 1), "Standardfehler": round(v[1], 2)} for LL, v in gr.items()], hide_index=True)
    st.caption("Gepaarte Differenzen (gleiche Zufalls-Seeds): " + "; ".join("P(%d) − P(%d) = %s ± %s Pp" % (d["nach"], d["von"], de(d["diff_pp"], 2), de(d["se"], 2)) for d in D.lade("ring")["auswertung"]["grosse_ringe_diffs"]) + ".")
    st.markdown("**Live mit Ihren Einstellungen** (q = %d, %s, vier Ringgrößen, Lasten 1,10 bis 1,30):" % (q, voraus_z.split(", ", 1)[1]))
    args2 = (q, s, r, art, n_seeds)

    def zeichne2(e):
        daten = {q: {LL: (v["plateau"], v["plateau_se"]) for LL, v in e.items()}}
        st.plotly_chart(build_plateau_l(daten), width="stretch", key="e2_live")
        zeige(ev.verdikt_ringgroesse({LL: v["plateau"] for LL, v in e.items()}, q, r, art))

    live_block("ring", "Ringgrößen live rechnen", args2, _plateau_je_l, zeichne2, sekunden(4 * 5 * n_seeds))
    st.info(
        "**Falle:** „Ein kleinerer Ring ist besser“ und „der Ring ist kein Puffer“ klingen plausibel; die erste trat im Modell nicht ein, die zweite nicht bei q = 2 und 4 (bei q = 1 gilt sie; siehe Verdikte oben). **Grenzen:** Nur 12 Rutschen und 4 Stellen; "
        "bei q = 1 hängt das Plateau bei r = 24 Ticks kaum an L, bei r = 48 Ticks um etwa 5 Pp; r = 12 ist durch die Eingabe auf höchstens ein Paket je Tick begrenzt."
    )

# ---- E3
with tab3:
    st.subheader("🔬 E3: Hängt das Plateau an der Räumzeit?")
    st.markdown("**Frage:** Wie ändert sich das Plateau mit der mittleren Räumzeit r, und was ändert die Räumzeitart (geometrisch gegen konstant bei gleichem Mittel)? L = 60, gleichverteilte Ziele.")
    q3 = q
    geo, det = D.plateau_je_r(q3, C.ART_GEO), D.plateau_je_r(q3, C.ART_KONSTANT)
    c1, c2 = st.columns(2)
    with c1:
        st.caption("Plateau in Prozent der Nennkapazität 12/r (q = %d)" % q3)
        st.plotly_chart(build_plateau_r(geo, det), width="stretch", key="e3_pct")
    with c2:
        st.caption("Absoluter Durchsatz in Räumungen je Tick (q = %d)" % q3)
        st.plotly_chart(build_plateau_r(geo, det, absolut=True), width="stretch", key="e3_abs")
    zeige(ev.verdikt_raeumzeit({rr: v[0] for rr, v in geo.items() if rr in (12, 48)}, {rr: v[2] for rr, v in geo.items() if rr in (12, 48)}, q3, 60, C.ART_GEO))
    kmg = [x for x in D.lade("raeumer")["auswertung"]["konstant_minus_geo"] if x["q"] == q3]
    st.dataframe([{"r (Ticks)": x["r"], "konstant minus geometrisch (Pp)": round(x["konstant_minus_geo_pp"], 2), "Standardfehler": round(x["se"], 2)} for x in kmg], hide_index=True)
    st.caption("Gepaart über dieselben Zufalls-Seeds (L = 60, q = %d). Bei q = 1 liegt die konstante Räumzeit niedriger, bei q = 2 und 4 höher; der Betrag bei q = 4 und r = 48 ist kleiner als „5 bis 9 Pp“ (siehe Nicht bestätigt)." % q3)
    st.markdown("**Live mit Ihren Einstellungen** (q = %d, r = %d, L = %d, beide Räumzeitarten, Lasten 1,10 bis 1,30):" % (q, r, L))
    args3 = (L, q, s, r, n_seeds)

    def zeichne3(e):
        for a_, v in e.items():
            st.metric("Plateau, %s, %s" % (ev.voraussetzung(L, r, a_), ziele_text), "%s %%" % de(v["plateau"]), help="Standardfehler %s, %d Zufalls-Seeds" % (de(v["plateau_se"], 2), v["n"]))
        st.caption("Konstant minus geometrisch: %s Pp (nur eine kleine Zahl von Zufalls-Seeds, kein Ersatz für die vorgerechnete gepaarte Differenz)." % de(e[C.ART_KONSTANT]["plateau"] - e[C.ART_GEO]["plateau"], 2))

    live_block("raeumzeit", "Beide Räumzeitarten live rechnen", args3, _plateau_je_art, zeichne3, sekunden(2 * 5 * n_seeds))
    st.info(
        "**Falle (Zähleinheit):** Das Plateau in Prozent steigt mit r, weil die Bezugsgröße C/r sinkt; der absolute Durchsatz fällt. Wer Prozent über verschiedene r vergleicht, sieht „mehr Plateau“ bei weniger Durchsatz. "
        "**Grenzen:** Gemessen ist nur L = 60 und gleichverteilte Ziele; bei r = 12 begrenzt die Eingabe (höchstens ein Paket je Tick) und ob sie das Plateau mitbestimmt, ist nicht getrennt gemessen."
    )

# ---- E4
with tab4:
    st.subheader("🔬 E4: Warum nicht 100 % der Nennkapazität?")
    st.markdown(
        "**Frage:** Bei Überlast bleibt das Plateau unter der Nennkapazität. Sind die Rutschen dann frei, obwohl kein Paket für sie da ist (dann fehlt Vorrat), oder obwohl eines im Ring kreist (dann verpasst es die Rutsche)? "
        "Gezählt werden Rutschen-Ticks (12 Rutschen mal Messfenster) bei Last 1,3, r = 24 Ticks, geometrisch. Eine Überlaufrutsche gehört nicht zu dieser Demo (siehe „Bewusst nicht enthalten“)."
    )
    st.plotly_chart(build_warten(D.lade("warten")["auswertung"]["einstellungen"]), width="stretch", key="e4_warten")
    zeige(ev.verdikt_warten(D.warten_anteile()))
    wa = D.warten_anteile()
    st.caption("Knapp: der kleinste Anteil bei L ≥ 120 ist %s (L = 120, q = 4), %s über der Schwelle 0,90. Belegte Rutschen-Ticks gleichen im Mittel über die Zufalls-Seeds X · r/C auf %s (größte Abweichung des Mittels), die Ringbelegung liegt bei %s bis %s (Plätze je Ringplatz)." % (
        de(min(v for k, v in wa.items() if k[0] >= 120), 3), de(min(v for k, v in wa.items() if k[0] >= 120) - C.WARTEN_SCHWELLE, 3), de(D.lade("warten")["auswertung"]["groesste_abweichung_belegt_x"], 4),
        de(D.lade("warten")["auswertung"]["kleinste_ringbelegung"], 3), de(D.lade("warten")["auswertung"]["groesste_ringbelegung"], 3)))
    st.markdown("**Live mit Ihren Einstellungen** (Last %s, %s, Rutschen-Ticks):" % (de(rho, 2), voraus))
    args4 = (L, q, r, art, rho, n_seeds)

    def zeichne4(e):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("belegt", de(e["belegt"], 3))
        c2.metric("frei, Paket im Ring", de(e["frei_mit"], 3))
        c3.metric("frei, kein Paket im Ring", de(e["frei_ohne"], 3))
        c4.metric("Ringbelegung (Plätze je Ringplatz)", de(e["ringbelegung"], 3))
        st.caption("Anteil „frei, Paket im Ring“ an den freien Rutschen-Ticks: %s (Mittel über %d Zufalls-Seeds)." % (de(e["anteil_mit"], 3), e["n"]))

    live_block("warten", "Warten live zählen", args4, _warten, zeichne4, sekunden(n_seeds))
    st.info(
        "**Falle:** „Warten auf die Vorbeifahrt“ ist eine Lesart: die Zähler trennen nicht zwischen „gerade vorbeigefahren“ und „kommt gleich“. **Grenzen:** Gemessen ist nur die Last 1,3 bei r = 24 Ticks, geometrisch; "
        "im kleinen Ring (L = 30) liegt der Anteil deutlich niedriger; dass dort zusätzlich der Vorrat fehlt, ist eine Deutung und nicht gemessen."
    )

# ---- E5
with tab5:
    st.subheader("🔬 E5: Kleiner Fall von Hand und exakt")
    st.markdown(
        "**Frage:** Stimmt die Simulation mit einer Rechnung überein, die man von Hand nachvollziehen kann? Kleinster Fall: Ring der Länge 6, Rutschen auf den Plätzen 2 und 5, eine Eingabestelle auf Platz 0, "
        "Räumzeit 4 Ticks, sechs Pakete (fünf für Rutsche 0, eines für Rutsche 1)."
    )
    st.markdown("**Handtabelle** (läuft auf dem Kern, q = %d):" % q5)
    st.dataframe(_hand(q5), hide_index=True)
    st.caption("Entnahme = Erstankunft + 6 · Verpasser (ein Ringumlauf dauert 6 Ticks). Die Tabellen für q = 1 und q = 2 stehen als Tests gegen die Handrechnung.")
    st.markdown("**Exakter Durchsatz der Markow-Kette** (Ring der Länge 3, Räumzeit geometrisch mit Mittel 2, eine gesättigte Stelle, q = %d, Anteil Rutsche 0 = %s):" % (q5, de(p0, 1)))
    ek = _kette(q5, p0)
    c1, c2 = st.columns(2)
    c1.metric("Durchsatz (Räumungen je Tick)", de(ek["x"], 6))
    c2.metric("Zustände der Kette", ek["zustaende"])
    st.caption("Als Bruch: %d/%d; Räumungen und Entnahmen je Tick sind gleich: %s." % (ek["bruch"].numerator, ek["bruch"].denominator, "ja" if ek["entnahmen_gleich"] else "nein") if len(str(ek["bruch"])) < 40
               else "Als Bruch mit %d Stellen im Nenner; Räumungen und Entnahmen je Tick sind gleich: %s." % (len(str(ek["bruch"].denominator)), "ja" if ek["entnahmen_gleich"] else "nein"))
    eig, gem = D.nachpruefen_faelle()
    st.markdown("**Simulation gegen exakte Kette** (13 Fälle, gespeichert):")
    st.plotly_chart(build_z(eig["faelle"], gem["faelle"]), width="stretch", key="e5_z")
    zeige(ev.verdikt_nachpruefen([f["rel"] for f in eig["faelle"]], [f["z"] for f in eig["faelle"]], eig["z_gepoolt"], eig["rel_gepoolt"], eig["rel_gepoolt_se"]))
    zeige(D.gemeinsame_seeds_verdikt())
    st.dataframe([{"L": f["L"], "q": f["q"], "Anteil Rutsche 0": f["p0"], "r": f["r"], "exakt": round(f["x_exakt"], 5), "Simulation (eigene Zufalls-Seeds)": round(f["x_sim"], 5), "z": round(f["z"], 2),
                   "z (gemeinsame Zufalls-Seeds)": round(g["z"], 2)} for f, g in zip(eig["faelle"], gem["faelle"])], hide_index=True)
    st.info(
        "**Falle:** Mit gemeinsamen Zufalls-Seeds sind die 13 Fälle eine Ziehung (siehe Verdikt). **Grenzen:** Die exakte Aussage gilt für diese kleinen Fälle (eine gesättigte Stelle, zwei Rutschen, L = 3 bis 10, "
        "q = 1 und 2, geometrische Räumzeit); sie ist kein Beweis für den Ring mit 60 Plätzen und 12 Rutschen. Die Kette in Brüchen reicht bis etwa 120 Zustände, L = 10 rechnet in Gleitkomma."
    )

st.markdown("---")

# ---------------------------------------------------------------- Bestätigung
st.markdown("## ✅ Bestätigung auf anderen Zufalls-Seeds")
st.markdown(
    "Die 12 Einstellungen aus L = 30, 60, 120, 240 und q = 1, 2, 4 (r = 24 Ticks, geometrisch, gleichverteilte Ziele) wurden auf anderen Zufalls-Seeds (12428 bis 12439) noch einmal gerechnet. "
    "Alle Plateaus in Prozent der Nennkapazität; Unterschied = Bestätigung minus Hauptlauf (Zufalls-Seeds 12400 bis 12415)."
)
haupt = {(e["L"], e["q"]): e for e in D.lade("kurve")["auswertung"]["einstellungen"] if e["gruppe"] == "A"}
st.dataframe(
    [{"L": b["L"], "q": b["q"], "Hauptlauf": round(haupt[(b["L"], b["q"])]["plateau"], 1), "Bestätigung": round(b["plateau"], 1), "Unterschied (Pp)": round(b["plateau"] - haupt[(b["L"], b["q"])]["plateau"], 2),
      "Standardfehler Haupt / Bestätigung": "%s / %s" % (de(haupt[(b["L"], b["q"])]["plateau_se"], 2), de(b["plateau_se"], 2))} for b in D.lade("ring")["auswertung"]["bestaetigung"]],
    hide_index=True,
)
st.markdown(
    "Jede Hypothese hatte vorab ein Band (`BAU_HYPOTHESEN.md`, vor dem ersten Messlauf geschrieben); das Urteil heißt „bestätigt“ (im Band), „knapp bestätigt“ (im Band, dicht an der genannten Schwelle) "
    "oder „verschoben“ (außerhalb des Bandes; die Aussage kann trotzdem gelten). Widerlegt wurde keine Aussage."
)
st.dataframe([{"Nr": z["nr"], "Aussage": z["aussage"], "Gemessen": z["gemessen"], "Urteil": z["urteil"]} for z in D.bestaetigung()], hide_index=True)

# ---------------------------------------------------------------- Abschaltprüfung und Prüfer
st.markdown("## 🧪 Abschaltprüfung und Prüfer")
st.markdown(D.abschalt_text())
st.markdown(D.pruefer_text())

# ---------------------------------------------------------------- Nicht bestätigt
st.markdown("## ⚠️ Nicht bestätigt")
st.markdown("Hier steht, was im Bau **nicht** wie erwartet eingetreten ist, was knapp ist und was offen bleibt; es begrenzt die Aussagen oben:")
for kennung, text in D.nicht_bestaetigt():
    st.warning("**%s:** %s" % (kennung, text))

# ---------------------------------------------------------------- Bewusst nicht enthalten
st.markdown("## 🚫 Bewusst nicht enthalten")
st.markdown(D.nicht_enthalten_text())

# ---------------------------------------------------------------- Formeln
with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ringsorter-durchsatz-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $C$ Rutschen mit mittlerer Räumzeit $r$, der Zufluss (die Last $\rho$) und die Rutschenkapazität $q$; gesucht ist der Durchsatz bei Überlast, gemessen als Plateau in Prozent der Nennkapazität. Die Formeln sind eine Näherungsskizze und kein vollständiges Modell des Ringsorters.

| Symbol | Bedeutung |
|---|---|
| $C$, $r$ | Zahl der Rutschen und mittlere Räumzeit in Ticks |
| $X$, $N$ | Durchsatz (Räumungen je Tick im Messfenster) und Nennkapazität |
| $P$ | Plateau in Prozent der Nennkapazität; in der Kettengleichung die Übergangsmatrix |
| $\rho$, $q$ | Last (Zufluss in Einheiten der Nennkapazität der heißesten Rutsche) und Rutschenkapazität |
| $a$, $V_q(a)$ | Last einer Rutsche und ihre Verlustwahrscheinlichkeit bei Kapazität $q$ (Näherung) |
| $B$ | Wahrscheinlichkeit, dass ein Paket an einer Rutsche vorbeifährt (Verpasser) |
| $\varphi$ | genäherte Ringbelegung; die Schranke „Ring voll“ ist die Last, bei der sie 1 wird |
| $\pi$, $z$, $e_z$ | stationäre Verteilung der Zustände $z$ der exakten Kette und Räumungen je Tick im Zustand $z$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/ringsorter-durchsatz-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("Nennkapazität und Plateau in Prozent der Nennkapazität:")
    st.latex(r"N = \frac{C}{r}, \qquad P = 100\,\frac{X}{N}\ \%")
    st.markdown("Verlust einer Rutsche mit Kapazität $q$ bei Last $a$ (Näherung unabhängiger Durchfahrten) und Wiederholungs-Fixpunkt:")
    st.latex(r"V_q(a) = \frac{a^{q}}{1 + a + \dots + a^{q}}")
    st.latex(r"B = V_q\!\left(\frac{\rho}{1-B}\right)")
    st.markdown("Genäherte Ringbelegung; die Schranke „Ring voll“ ist die Last, bei der sie 1 wird:")
    st.latex(r"\varphi = \frac{\rho\,C}{r}\left(\frac12 + \frac{B}{1-B}\right)")
    st.markdown("Exakte Kette des kleinen Falls: stationäre Verteilung $\\pi$ der Zustände, Durchsatz als Erwartung der Räumungen je Tick $e_z$:")
    st.latex(r"\pi P = \pi, \qquad X = \sum_z \pi_z\, e_z")
    st.markdown("Die Schranke ist eine Näherung, das Plateau eine Messung: die Schranke liegt in %d von %d Einstellungen über dem gemessenen Plateau." % (sum(1 for a_ in D.schranke_abstaende() if a_ < 0), len(D.schranke_abstaende())))

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
