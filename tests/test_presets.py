"""Presets (Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen) und Permalink (nur Werte aus der Auswahl)."""

import pytest

import rsr_constants as C
import rsr_presets as P


def test_jedes_preset_hat_einen_hilfetext_und_nur_bekannte_regler():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.SETTING_SPECS), name
        assert C.PRESET_HELP[name]


def test_presetwerte_liegen_in_der_auswahl_des_reglers():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            assert wert in P.SETTING_SPECS[key].options, (name, key, wert)


def test_standard_preset_ist_das_erste_und_gleich_den_standardeinstellungen():
    erstes = next(iter(C.PRESETS))
    assert C.PRESETS[erstes] == {}
    assert all(P.preset_wert(erstes, k) == spec.default for k, spec in P.SETTING_SPECS.items())


def test_kein_preset_gleicht_einem_anderen_in_allen_reglern():
    vollstaendig = [tuple(P.preset_wert(n, k) for k in P.SETTING_SPECS) for n in C.PRESETS]
    assert len(set(vollstaendig)) == len(vollstaendig)


def test_standardwerte_liegen_in_der_auswahl_und_die_standardeinstellung_ist_der_standardring():
    for key, spec in P.SETTING_SPECS.items():
        assert spec.default in spec.options, key
    assert (P.SETTING_SPECS["l_regler"].default, P.SETTING_SPECS["r_regler"].default, P.SETTING_SPECS["art_regler"].default) == (C.L_STANDARD, C.R_STANDARD, C.ART_GEO)


def test_auswahl_der_regler_gleicht_den_rastern_der_vorrechnung():
    assert P.SETTING_SPECS["l_regler"].options == C.L_WERTE == (30, 60, 120, 240)
    assert P.SETTING_SPECS["r_regler"].options == C.R_WERTE == (12, 16, 24, 32, 48)
    assert P.SETTING_SPECS["rho_regler"].options == C.LASTEN_RASTER and (min(C.LASTEN_RASTER), max(C.LASTEN_RASTER)) == (0.5, 1.3)   # nur 0,5 bis 1,3 vorgerechnet
    assert P.bounds("q_regler") == (1, 4) and P.bounds("seeds_regler") == (2, 8)
    assert set(P.SETTING_SPECS["seeds_regler"].options) <= set(range(1, len(C.SEEDS_RASTER) + 1))


@pytest.mark.parametrize("key, text, erwartet", [
    ("l_regler", "240", 240), ("l_regler", "100", None), ("l_regler", "abc", None), ("q_regler", "4", 4), ("q_regler", "3", None),
    ("art_regler", "det", "det"), ("art_regler", "x", None), ("s_regler", "0.5", 0.5), ("s_regler", "1.0", None),
    ("rho_regler", "1.3", 1.3), ("rho_regler", "1.5", None), ("rho_regler", "0.3", None), ("p0_regler", "0.7", 0.7), ("r_regler", "48", 48),
])
def test_permalink_uebernimmt_nur_gueltige_werte(key, text, erwartet):
    assert P.parse_wert(P.SETTING_SPECS[key], text) == erwartet


def test_url_parameter_sind_eindeutig():
    parameter = [spec.url_param for spec in P.SETTING_SPECS.values()]
    assert len(set(parameter)) == len(parameter)


def test_jedes_preset_ist_eine_vorgerechnete_oder_live_rechenbare_einstellung():
    """Jedes Preset liegt auf einem Wert, den der Kern rechnen kann (L ≥ 16, q ≥ 1, r ≥ 12); die Schiefe s und die Auswahl von q sind die vorgerechneten."""
    for name in C.PRESETS:
        l, q, r = (P.preset_wert(name, k) for k in ("l_regler", "q_regler", "r_regler"))
        assert l >= 16 and q in (1, 2, 4) and r >= 12, name
        assert P.preset_wert(name, "s_regler") in (0.0, 0.5)
