"""Szenario: Zufallsströme, Orte, Zielgewichte, Regel G mit Zählgrenze, Räumzeiten, Poisson-Ankünfte, Stromtrennung (KERN.md Abschnitte 2 bis 5)."""

import math

import pytest

import rsr_scenario as S
from rsr_rng import SplitMix64


# ------------------------------------------------------------------------------------------------------------------------------------ SplitMix64 und Ströme
def test_splitmix64_bekannte_folge_zum_zustand_null():
    """Veröffentlichte Prüffolge des Verfahrens (Zustand 0): drei Ausgaben."""
    g = SplitMix64(0)
    assert [g.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_random_liegt_in_null_bis_eins_mit_53_bit():
    g = SplitMix64(7)
    for _ in range(1000):
        u = g.random()
        assert 0.0 <= u < 1.0 and (u * (1 << 53)) == int(u * (1 << 53))


def test_stroeme_sind_bestimmt_und_je_seed_zweck_nummer_verschieden():
    ersten = {}
    for seed in range(5):
        for zweck in (1, 2, 3, 4):
            for nr in range(13):
                a = S.strom(seed, zweck, nr).next_u64()
                assert a == S.strom(seed, zweck, nr).next_u64()
                ersten.setdefault(a, (seed, zweck, nr))
    assert len(ersten) == 5 * 4 * 13


def test_negative_seeds_und_grosse_nummern_sind_erlaubt():
    assert S.strom(-1, 1, 0).next_u64() != S.strom(1, 1, 0).next_u64()
    assert isinstance(S.strom(2 ** 70, 3, 2 ** 65).random(), float)


# ------------------------------------------------------------------------------------------------------------------------------------ Orte
def test_standardring_hat_die_orte_der_vormessung():
    cpos, spos = S.orte_ring(60)
    assert cpos == [5 * c + 2 for c in range(12)] and spos == [0, 15, 30, 45]


@pytest.mark.parametrize("L", (30, 60, 120, 240))
@pytest.mark.parametrize("k", (1, 2, 3, 4, 6))
def test_orte_sind_kollisionsfrei(L, k):
    cpos, spos = S.orte_ring(L, 12, k)
    assert len(set(cpos)) == 12 and len(set(spos)) == k and not set(cpos) & set(spos)
    assert all(0 <= p < L for p in cpos + spos)


def test_kleinster_ring_und_klare_fehlermeldung_darunter():
    L = S.kleinster_ring()
    assert L >= 16                                    # 12 Rutschen und 4 Stellen brauchen mindestens 16 verschiedene Orte
    S.orte_ring(L)
    with pytest.raises(ValueError):
        S.orte_ring(L - 1)
    with pytest.raises(ValueError, match="keinen Platz"):
        S.orte_ring(10)


# ------------------------------------------------------------------------------------------------------------------------------------ Zielgewichte und Regel G
def test_gewichte_gleichverteilt_und_normiert():
    w = S.gewichte(0.0)
    assert len(w) == 36 and all(abs(x - 1 / 36) < 1e-15 for x in w)


def test_gewichte_zipf_von_hand():
    w = S.gewichte(1.0)
    assert abs(sum(w) - 1.0) < 1e-14
    assert abs(w[0] / w[3] - 4.0) < 1e-13 and abs(w[1] / w[2] - 1.5) < 1e-13          # 1/(d+1): 1 zu 1/4 und 1/2 zu 1/3
    w5 = S.gewichte(0.5)
    assert abs(w5[0] / w5[3] - 2.0) < 1e-13 and abs(w5[0] / w5[8] - 3.0) < 1e-13      # 1/sqrt(d+1)


def test_regel_g_gleichverteilt_gibt_rutsche_c_die_ziele_c_c_plus_12_c_plus_24():
    a = S.zuordnung_g(S.gewichte(0.0))
    assert a == [d % 12 for d in range(36)]


def test_regel_g_mini_instanz_von_hand():
    """6 Ziele, 3 Rutschen, Zählgrenze 2, Gewichte 0,4 0,3 0,1 0,1 0,05 0,05: Ziel 0 → Rutsche 0, 1 → 1, 2 → 2 (leerste), 3 → 2 (Last 0,1 gegen 0,3 und 0,4),
    Rutsche 2 ist jetzt voll, 4 → Rutsche 1 (0,3 gegen 0,4), 5 → Rutsche 0 (Rutsche 1 ist voll)."""
    assert S.zuordnung_g([0.4, 0.3, 0.1, 0.1, 0.05, 0.05], rutschen=3, zaehlgrenze=2) == [0, 1, 2, 2, 1, 0]


def test_regel_g_zaehlgrenze_wird_eingehalten_und_geprueft():
    for s in (0.0, 0.5, 1.0, 1.5):
        a = S.zuordnung_g(S.gewichte(s))
        assert all(a.count(c) == 3 for c in range(12))
    with pytest.raises(ValueError):
        S.zuordnung_g(S.gewichte(0.0), rutschen=12, zaehlgrenze=2)


def test_heisseste_rutsche_bei_zipf_halb():
    """Plan A5: größter Anteil 0,1257; 100 % dieser Rutsche sind 66,3 % der Nennkapazität (= 1 / (m · C))."""
    w = S.gewichte(0.5)
    m = S.max_anteil(S.zuordnung_g(w), w)
    assert f"{m:.4f}" == "0.1257"
    assert f"{100.0 / (m * 12):.1f}" == "66.3"


def test_last_zu_rate_ist_die_umkehrung_von_rho_gleich_lambda_m_r():
    assert S.last_zu_rate(1.0, 24, 1 / 12) == pytest.approx(0.5)
    assert S.last_zu_rate(0.65, 12, 0.25) == pytest.approx(0.65 / 3)


# ------------------------------------------------------------------------------------------------------------------------------------ Räumzeiten
def test_raeumzeit_tabelle_ist_aufsteigend_und_endet_unter_2_hoch_minus_54():
    tab = S._schwellen(24)
    assert tab[0] == -1.0 and all(a < b for a, b in zip(tab, tab[1:])) and -tab[-1] < 2.0 ** -54 < -tab[-2]


@pytest.mark.parametrize("r", (2, 12, 24, 48))
def test_geometrische_raeumzeit_hat_mittel_r_und_den_richtigen_schwanz(r):
    n = 200000
    f = S.RaeumFolge(12450, 0, r, "geo")
    xs = [f[i] for i in range(n)]
    assert min(xs) >= 1 and all(isinstance(x, int) for x in xs[:100])
    mu = sum(xs) / n
    sd = math.sqrt(r * r - r)                         # Standardabweichung der geometrischen Verteilung mit Mittel r: sqrt((1 - p) / p²)
    assert abs(mu - r) < 4 * sd / math.sqrt(n)
    for k in (r, 2 * r):
        p = (1 - 1 / r) ** k
        anteil = sum(1 for x in xs if x > k) / n
        assert abs(anteil - p) < 4 * math.sqrt(p * (1 - p) / n)


def test_raeumzeit_mit_mittel_eins_ist_immer_eins_und_konstante_ist_konstant():
    f = S.RaeumFolge(3, 2, 1, "geo")
    assert [f[i] for i in range(200)] == [1] * 200
    k = S.RaeumFolge(3, 2, 24, "det")
    assert [k[i] for i in range(50)] == [24] * 50
    with pytest.raises(ValueError):
        S.RaeumFolge(3, 2, 24.5, "det")
    with pytest.raises(ValueError):
        S.RaeumFolge(3, 2, 0.5, "geo")


def test_raeumzeit_folge_hangt_nicht_von_der_zugriffsreihenfolge_ab():
    a, b = S.RaeumFolge(5, 1, 24, "geo"), S.RaeumFolge(5, 1, 24, "geo")
    spaet = b[40]
    assert [a[i] for i in range(41)][40] == spaet and [b[i] for i in range(41)] == [a[i] for i in range(41)]


def test_raeumzeit_ist_je_rutsche_und_je_zufalls_seed_verschieden():
    folgen = {tuple(S.RaeumFolge(sd, c, 24, "geo")[i] for i in range(30)) for sd in (1, 2) for c in range(12)}
    assert len(folgen) == 24


# ------------------------------------------------------------------------------------------------------------------------------------ Ankünfte und Ziele
def test_poisson_summen_beginnen_bei_exp_minus_lambda_und_enden_bei_eins():
    for lam in (0.05, 0.65, 1.5, 6.0):
        tab = S.poisson_summen(lam)
        assert tab[0] == pytest.approx(math.exp(-lam), rel=1e-14)
        assert tab[-1] >= 1.0 - 2.0 ** -53 and all(a <= b for a, b in zip(tab, tab[1:]))
    assert S.poisson_summen(0.0) == [1.0]


def test_poisson_summen_von_hand_fuer_lambda_gleich_zwei():
    """p0 = e^−2, p1 = 2e^−2, p2 = 2e^−2, p3 = (4/3)e^−2: Summen e^−2 · (1, 3, 5, 19/3)."""
    tab = S.poisson_summen(2.0)
    e = math.exp(-2)
    for ist, soll in zip(tab, (1, 3, 5, 19 / 3)):
        assert ist == pytest.approx(soll * e, rel=1e-13)


def test_ankuenfte_sind_poisson_je_tick():
    lam, T = 0.65, 200000
    arr = S.ankuenfte(12451, lam, T)
    assert arr == sorted(arr) and arr[0] >= 0 and arr[-1] < T
    zaehl = [0] * T
    for t in arr:
        zaehl[t] += 1
    mu = len(arr) / T
    var = sum((x - mu) ** 2 for x in zaehl) / (T - 1)
    assert abs(len(arr) - lam * T) < 4 * math.sqrt(lam * T)
    assert abs(var / lam - 1) < 4 * math.sqrt((2 + 1 / lam) / T)
    assert abs(zaehl.count(0) / T - math.exp(-lam)) < 4 * math.sqrt(math.exp(-lam) * (1 - math.exp(-lam)) / T)


def test_ankuenfte_ohne_last_und_bei_lambda_null():
    assert S.ankuenfte(1, 0.0, 1000) == []
    assert S.ankuenfte(1, 0.5, 0) == []


def test_ankuenfte_sind_fuer_verschiedene_lasten_gekoppelt():
    kl, gr = S.ankuenfte(12452, 0.3, 5000), S.ankuenfte(12452, 0.9, 5000)
    ck, cg = {}, {}
    for t in kl:
        ck[t] = ck.get(t, 0) + 1
    for t in gr:
        cg[t] = cg.get(t, 0) + 1
    assert all(cg.get(t, 0) >= n for t, n in ck.items())


def test_ziele_sind_gleichverteilt_und_ihr_anfang_haengt_nicht_von_der_laenge_ab():
    w = S.gewichte(0.0)
    z = S.ziele(12453, 36000, w)
    assert set(z) == set(range(36))
    assert all(abs(z.count(d) - 1000) < 5 * math.sqrt(36000 / 36 * (1 - 1 / 36)) for d in range(36))
    assert S.ziele(12453, 100, w) == z[:100]


def test_ziele_bei_zipf_folgen_den_gewichten():
    w = S.gewichte(1.0)
    n = 100000
    z = S.ziele(12454, n, w)
    for d in (0, 1, 5, 35):
        p = w[d]
        assert abs(z.count(d) / n - p) < 4 * math.sqrt(p * (1 - p) / n)


def test_stromtrennung_ankuenfte_ziele_raeumzeiten_sind_voneinander_unabhaengig_erzeugt():
    w, w2 = S.gewichte(0.0), S.gewichte(1.0)
    a, a2 = S.zuordnung_g(w), S.zuordnung_g(w2)
    E1 = S.eingaben_offen(12455, T=2000, lam=0.4, assign=a, w=w, r=24, art="geo")
    E2 = S.eingaben_offen(12455, T=2000, lam=0.4, assign=a2, w=w2, r=48, art="det")
    E3 = S.eingaben_offen(12455, T=2000, lam=0.4, assign=a, w=w, r=24, art="geo")
    assert E1["arr"] == E2["arr"] == E3["arr"]                                     # Ankünfte hängen nur von Zufalls-Seed und λ ab
    assert [E1["svc"][3][i] for i in range(60)] == [E3["svc"][3][i] for i in range(60)]
    assert [E1["svc"][3][i] for i in range(60)] != [E2["svc"][3][i] for i in range(60)]
    E4 = S.eingaben_offen(12455, T=2000, lam=0.7, assign=a, w=w, r=24, art="geo")
    assert [E1["svc"][5][i] for i in range(60)] == [E4["svc"][5][i] for i in range(60)]      # Räumzeiten hängen nicht von λ ab
    n = min(len(E1["ziel"]), len(E4["ziel"]))
    assert E1["ziel"][:n] == E4["ziel"][:n]


def test_saturierte_eingaben_haben_t_plus_20_pakete_und_keine_ankunftszeiten():
    w = S.gewichte(0.0)
    E = S.eingaben_saturiert(12456, T=500, assign=S.zuordnung_g(w), w=w, r=2)
    assert E["arr"] == [] and len(E["chute"]) == 520 and set(E["chute"]) <= set(range(12))
