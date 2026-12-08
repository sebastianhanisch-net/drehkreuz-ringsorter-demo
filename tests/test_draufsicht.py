"""Draufsicht (`rsr_draufsicht.html`, gebaut mit `rsr_szene.seite`): die Seite ist selbstgenügend (keine Bibliothek, keine Adresse), die Szene lässt sich ohne Fehler im Datenblock
einbetten, das Skript wird mit Node gegen eine unabhängige Zählung aus den Rohfeldern der Szene und gegen ein nachgebautes document/window geprüft (überspringt sich ohne Node),
und die App bettet die Draufsicht mit der Szene zu den Reglern der Seitenleiste ein."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import rsr_constants as C
import rsr_szene as Z
import streamlit
from streamlit.testing.v1 import AppTest

NODE = shutil.which("node")
DEMO = Path(__file__).resolve().parent.parent
VORLAGE = (DEMO / "rsr_draufsicht.html").read_text(encoding="utf-8")
NACHRICHT = "streamlit:iframe:setSize"
APP_PFAD = str(DEMO / "app.py")
TIMEOUT = 300


def _szene(**kw):
    args = dict(L=60, q=2, s=0.0, r=24, art="geo", rho=1.2, seed=12400, von=0, dauer=150)
    args.update(kw)
    return Z.szene_live(**args)


def _block(seite, id_):
    return re.search(r'<script id="%s"[^>]*>(.*?)</script>' % id_, seite, flags=re.S).group(1)


# ---------------------------------------------------------------- Seite
def test_seite_ist_selbstgenuegend_ohne_bibliothek_und_ohne_adresse():
    seite = Z.seite([("Test", _szene())], False)
    for text in (VORLAGE, seite):
        assert not re.search(r"https?:|//[a-z]|src\s*=|href\s*=|<link|<img|<iframe|<object|<embed|@import|url\(|import\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(", text, flags=re.I)
        assert text.count("<script") == 3 and text.count("</script>") == 3 and text.count("<style>") == 1
    assert "__DATEN__" not in seite and VORLAGE.count("__DATEN__") == 1


def test_szene_ist_ohne_fehler_im_datenblock_einbettbar():
    """Ein Titel mit `</script>` oder `<!--` beendet den Block nicht: `<` steht als JSON-Escape; der Block liest sich verlustfrei zurück."""
    sz = _szene()
    boeser = '</script><script>alert(1)</script><!-- & "x"  '
    seite = Z.seite([(boeser, sz)], True)
    assert seite.count("</script>") == 3 and "<!--" not in _block(seite, "daten") and "<" not in _block(seite, "daten")
    daten = json.loads(_block(seite, "daten"))
    assert daten["dunkel"] is True and daten["felder"][0]["titel"] == boeser and daten["felder"][0]["szene"] == sz
    zwei = json.loads(_block(Z.seite([("A", sz), ("B", _szene(q=1))], False), "daten"))
    assert [f["titel"] for f in zwei["felder"]] == ["A", "B"] and zwei["dunkel"] is False


def test_seite_meldet_ihre_hoehe_mit_der_nachricht_die_streamlit_versteht():
    assert NACHRICHT in VORLAGE
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def test_hell_und_dunkel_reduzierte_bewegung_und_tastatur_stehen_in_der_seite():
    assert "html.dunkel" in VORLAGE and "classList.add(\"dunkel\")" in VORLAGE and "prefers-reduced-motion: reduce" in VORLAGE
    for taste in ("ArrowLeft", "ArrowRight", "Home", "End", "Space", "keydown"):
        assert taste in VORLAGE, taste
    for knopf in ("b-anfang", "b-zurueck", "b-spiel", "b-vor", "tempo", "regler", "hervor"):
        assert 'id="%s"' % knopf in VORLAGE, knopf
    assert 'aria-live="off"' in VORLAGE and "sr-only" in VORLAGE and "tabindex" in VORLAGE
    assert not re.search(r"(trägt|tragen|Saatwert|Schwanz)", VORLAGE, flags=re.I)
    assert not re.search(r"(?<!Zufalls-)Seeds?\b", VORLAGE)


def test_palette_hat_je_rutsche_eine_eigene_farbe_und_die_nummer_steht_im_paket():
    farben = re.search(r"var FARBEN = \[(.*?)\];", VORLAGE, flags=re.S).group(1)
    liste = re.findall(r'"(#[0-9A-Fa-f]{6})"', farben)
    assert len(liste) == len(set(liste)) >= C.C_RUTSCHEN
    assert "String(ziel + 1)" in VORLAGE                                                        # Farbe plus Nummer (Farbblinde)
    assert '"R" + (c + 1)' in VORLAGE                                                           # Beschriftung der Rutsche
    # nicht nur Farbe: volle Rutsche mit Schraffur und dickem Rand, Verpasser mit Rand und Kreuz
    assert "schraffur(ctx, 0, -g.breite / 2, g.laenge, g.breite, pal.voll" in VORLAGE and "pal.verpasser" in VORLAGE


# ---------------------------------------------------------------- Skript mit Node
SZENEN = [
    ("standard", dict(von=1500, dauer=300)),
    ("q1_hoch", dict(q=1, rho=1.3, seed=12402, von=0, dauer=200)),
    ("q_unendlich", dict(q=C.UNENDLICH, seed=12403, von=200, dauer=200)),
    ("zipf_ring240", dict(L=240, q=4, s=0.5, art="det", seed=12404, von=0, dauer=150)),
    ("ring30_niedrige_last", dict(L=30, q=2, rho=0.5, r=12, seed=12405, von=100, dauer=250)),
]


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("name,kw", SZENEN, ids=[n for n, _ in SZENEN])
def test_skript_der_draufsicht(tmp_path, name, kw):
    seite = tmp_path / "seite.html"
    seite.write_text(Z.seite([(name, _szene(**kw))], name == "q1_hoch"), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_mit_zwei_feldern_und_dunklem_design(tmp_path):
    seite = tmp_path / "seite.html"
    seite.write_text(Z.seite([("A", _szene(q=1, dauer=200)), ("B", _szene(q=4, dauer=180))], True), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_nimmt_die_vorgegebene_hervorhebung_aus_dem_kopf(tmp_path):
    sz = _szene(dauer=100)
    sz["kopf"]["hervor"] = 3
    seite = tmp_path / "seite.html"
    seite.write_text(Z.seite([("Hervor", sz)], False), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert 'Vorgabe kopf.hervor' not in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_eine_verfaelschte_szene(tmp_path):
    """Negativkontrolle: stimmt der Füllstand der Szene nicht mit ihren Paketen überein, schlägt die JS-Prüfung an (sie prüft also wirklich)."""
    sz = _szene(dauer=100)
    sz["fuell"][0][50] += 1
    seite = tmp_path / "seite.html"
    seite.write_text(Z.seite([("kaputt", sz)], False), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert lauf.returncode != 0 and "Füllstand" in lauf.stdout


# ---------------------------------------------------------------- Einbindung in die App
def _iframe_szene(at):
    rahmen = [e for e in at.main if e.type == "iframe"]
    assert len(rahmen) == 1
    return json.loads(_block(rahmen[0].proto.srcdoc, "daten"))


def test_app_bettet_die_draufsicht_mit_dem_lauf_der_seitenleiste_ein():
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    daten = _iframe_szene(at)
    sz = daten["felder"][0]["szene"]
    assert (sz["kopf"]["L"], sz["kopf"]["q"], sz["kopf"]["r"], sz["kopf"]["art"], sz["kopf"]["s"], sz["kopf"]["rho"], sz["kopf"]["seed"]) == (60, 2, 24, "geo", 0.0, 1.2, C.LIVE_SEEDS[0])
    assert (sz["von"], sz["bis"]) == (Z.SZENE_AB, Z.SZENE_AB + Z.SZENE_DAUER)
    assert sz == Z.szene_live(60, 2, 0.0, 24, "geo", 1.2, C.LIVE_SEEDS[0])
    assert daten["dunkel"] is False
    texte = " ".join(c.value for c in at.caption)
    assert "Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab; Zähler gelten nur für diesen Ausschnitt" in texte
    assert any("Draufsicht" in m.value for m in at.markdown)


def test_app_zeigt_nach_einem_reglerwechsel_den_neuen_lauf():
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    at.select_slider(key="q_regler").set_value(4)
    at.select_slider(key="l_regler").set_value(120)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    kopf = _iframe_szene(at)["felder"][0]["szene"]["kopf"]
    assert (kopf["L"], kopf["q"]) == (120, 4)
