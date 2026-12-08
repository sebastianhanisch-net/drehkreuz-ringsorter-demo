"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def _wenige_seeds() -> AppTest:
    """Frische App mit zwei Zufalls-Seeds für die Live-Rechnungen (der Smoke-Test prüft, dass jede Live-Rechnung läuft, nicht ihre Genauigkeit)."""
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    at.select_slider(key="seeds_regler").set_value(2).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _wenige_seeds()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    """Alle Regler sind Auswahlregler (`select_slider`, `radio`); jeder wird auf den ersten und den letzten Wert seiner Auswahl gestellt."""
    import rsr_constants as C

    schluessel = [k for k in C.OPTIONEN if k != "seeds_regler"]
    assert len(_fresh_app().select_slider) + len(_fresh_app().radio) >= len(schluessel), "Regler fehlen"
    for key in schluessel:
        optionen = C.OPTIONEN[key][2]
        for wert in (optionen[0], optionen[-1]):
            at = _fresh_app()
            regler = at.select_slider(key=key) if any(w.key == key for w in at.select_slider) else at.radio(key=key)
            regler.set_value(wert).run(timeout=TIMEOUT)
            assert not at.exception, (key, wert, [str(e) for e in at.exception])
