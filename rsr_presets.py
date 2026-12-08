"""Permalink (nur gültige Auswahlwerte), Presets und Schnellstart in der Seitenleiste (Standardmuster aus dem Demo-Portfolio).

Alle Regler der App haben endlich viele Werte (`rsr_constants.OPTIONEN`); eine Adresszeile mit einem anderen Wert wird übergangen, damit nie ein Wert außerhalb der
Auswahl im Session State steht."""

from dataclasses import dataclass

import streamlit as st

import rsr_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    options: tuple


SETTING_SPECS = {key: SettingSpec(param, type(default), default, options) for key, (param, default, options) in C.OPTIONEN.items()}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    """Kleinster und größter erlaubter Wert eines Zahlenreglers."""
    options = SETTING_SPECS[state_key].options
    return min(options), max(options)


def parse_wert(spec, text):
    """Wert aus der Adresszeile; None, wenn er nicht zur Auswahl gehört."""
    try:
        value = spec.caster(text)
    except (ValueError, TypeError):
        return None
    return value if value in spec.options else None


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, soweit sie zur Auswahl des Reglers gehören."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_wert(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def preset_wert(name, state_key):
    """Wert eines Reglers im Preset; fehlt er dort, gilt der Standard des Reglers."""
    return C.PRESETS[name].get(state_key, SETTING_SPECS[state_key].default)


def apply_preset(name):
    for state_key in SETTING_SPECS:
        st.session_state[state_key] = preset_wert(name, state_key)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert) mit dem Session State.
    tests/test_layout.py prüft, dass jeder Regler der Seitenleiste in SETTING_SPECS steht."""
    for name in C.PRESETS:
        if all(st.session_state.get(state_key, spec.default) == preset_wert(name, state_key) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden (setzt alle Regler):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
