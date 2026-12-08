"""Ring-Simulator auf Takt und Plaetze: bitgleich zur eingefrorenen Referenz, Abschaltprüfung gegen den Vorgänger, Stromtrennung, Verklemmungssuche,
Randfälle, Zähler der Wartemessung (KERN.md Abschnitte 6 bis 9). Zahlen der Prüfungen stehen in BAUSTAND.md."""

import time
from bisect import bisect_right

import pytest

import ref_hub_sim as H
from ref_v0_vorgaenger import v0_lauf

import hilfen as HI
import rsr_algorithm as A
import rsr_constants as C
import rsr_scenario as S
from rsr_rng import SplitMix64

N_BITGLEICH = 300
N_ABSCHALT = 200
N_STROM = 300
N_VERKLEMMUNG = 100


# ------------------------------------------------------------------------------------------------------------------------------------ bitgleich zur Referenz
def _lauf_beide(cfg, i, modus):
    par = HI.par_zu(cfg)
    T, warm = cfg["T"], 400
    if modus == "saturiert":
        E = HI.eingaben_saturiert_zu(dict(cfg, g=1), 9000 + i)
        par = dict(par, k=1, g=1, spos=[par["spos"][0]])
        return A.lauf(E, par, T, warm=warm, saturiert=True), H.lauf(E, par, T, warm=warm, saturiert=True), None
    E = HI.eingaben_zu(cfg, 9000 + i)
    if modus == "bis_leer":
        kw = dict(bis_leer=True, kappe=T + 100000)
        return A.lauf(E, par, T, warm=warm, **kw), H.lauf(E, par, T, warm=warm, **kw), None
    if modus == "start_voll":
        a, b = A.lauf(E, par, T, warm=warm, start_voll=True), H.lauf(E, par, T, warm=warm, start_voll=True)
        return a, b, (a["loaded_dummy"], b["loaded_dummy"])
    return A.lauf(E, par, T, warm=warm), H.lauf(E, par, T, warm=warm), None


def test_takt_kern_ist_bitgleich_zur_eingefrorenen_referenz_in_300_konfigurationen():
    rng = SplitMix64(12450)
    modi = ("offen", "offen", "bis_leer", "saturiert", "start_voll")
    abw, je_modus, pakete = [], {m: 0 for m in modi}, 0
    for i in range(N_BITGLEICH):
        modus = modi[i % len(modi)]
        cfg = HI.zufallskonfig(rng, 2500)
        a, b, extra = _lauf_beide(cfg, i, modus)
        je_modus[modus] += 1
        pakete += len(a["ind"])
        d = HI.abweichungen(a, b) + (["loaded_dummy"] if extra and extra[0] != extra[1] else [])
        if d:
            abw.append((i, modus, d))
    assert not abw, abw[:5]
    assert pakete > 100000 and min(je_modus.values()) >= 60


def test_negativkontrolle_der_bitgleich_pruefung_findet_andere_parameter():
    """Die Prüfung schlägt an: gleiche Eingaben, aber q + 1 in der Referenz weicht in fast allen Konfigurationen mit Rückstau ab."""
    rng = SplitMix64(12451)
    abw = n = 0
    for i in range(40):
        cfg = HI.zufallskonfig(rng, 2500, q=1)
        cfg["rho"] = 1.2
        E = HI.eingaben_zu(cfg, 9500 + i)
        a = A.lauf(E, HI.par_zu(cfg), 2500, warm=400)
        b = H.lauf(E, HI.par_zu(cfg, q=2), 2500, warm=400)
        n += 1
        abw += bool(HI.abweichungen(a, b))
    assert abw >= 0.9 * n


# ------------------------------------------------------------------------------------------------------------------------------------ Abschaltprüfung: q = ∞ gleich Vorgänger
def _vorgaenger_gleich(cfg, i, q):
    par = HI.par_zu(cfg, q=q)
    E = HI.eingaben_zu(cfg, 8000 + i)
    res = A.lauf(E, par, cfg["T"], bis_leer=True, kappe=cfg["T"] + 200000)
    ref = v0_lauf(E, HI.par_zu(cfg, q=C.UNENDLICH))
    return res["leer"], list(res["loaded"]) == list(ref)


def test_abschaltpruefung_q_unendlich_ist_bitgleich_zum_vorgaenger_in_200_konfigurationen():
    rng = SplitMix64(12452)
    abw = nicht_leer = pakete = 0
    for i in range(N_ABSCHALT):
        cfg = HI.zufallskonfig(rng, 2500)
        par = HI.par_zu(cfg, q=C.UNENDLICH)
        E = HI.eingaben_zu(cfg, 8000 + i)
        res = A.lauf(E, par, cfg["T"], bis_leer=True, kappe=cfg["T"] + 200000)
        ref = v0_lauf(E, par)
        pakete += len(ref)
        nicht_leer += not res["leer"]
        abw += list(res["loaded"]) != list(ref)
        assert sum(res["miss"]) == 0                       # ohne Rutschengrenze gibt es keine Verpasser
    assert nicht_leer == 0 and abw == 0 and pakete > 50000


def test_negativkontrolle_der_abschaltpruefung_endliches_q_weicht_ab():
    rng = SplitMix64(12453)
    abw = n = 0
    for i in range(60):
        cfg = HI.zufallskonfig(rng, 2500, q=1 + rng.below(2))
        cfg["rho"] = 0.8 + 0.5 * rng.random()
        leer, gleich = _vorgaenger_gleich(cfg, i, cfg["q"])
        assert leer
        n += 1
        abw += not gleich
    assert abw >= 0.9 * n


# ------------------------------------------------------------------------------------------------------------------------------------ Stromtrennung
def test_stromtrennung_eingaben_aendern_sich_nicht_durch_laeufe_und_nicht_mit_l_q_k_g():
    rng = SplitMix64(12454)
    abw = 0
    for i in range(N_STROM):
        cfg = HI.zufallskonfig(rng, 600)
        E = HI.eingaben_zu(cfg, 7000 + i)
        h0 = HI.hash_eingaben(E)
        for q in (1, 4, C.UNENDLICH):                      # derselbe Lauf mit anderem q verbraucht dieselben Eingaben
            A.lauf(E, HI.par_zu(cfg, q=q), cfg["T"], warm=100)
        cfg2 = dict(cfg, L=wahl_l(cfg["L"]), q=1, k=cfg["k"], g=1)
        E2 = HI.eingaben_zu(cfg2, 7000 + i)               # andere Ringgröße, q, g: gleiche Eingaben
        abw += HI.hash_eingaben(E) != h0 or HI.hash_eingaben(E2) != h0
    assert abw == 0


def wahl_l(L):
    return 120 if L != 120 else 60


# ------------------------------------------------------------------------------------------------------------------------------------ Verklemmungssuche
def test_keine_verklemmung_100_laeufe_leeren_sich_vollstaendig():
    rng = SplitMix64(12455)
    laengste = 0
    for i in range(N_VERKLEMMUNG):
        cfg = HI.zufallskonfig(rng, 1500, q=1 + rng.below(4))
        cfg["rho"] = 0.6 + 0.9 * rng.random()
        E = HI.eingaben_zu(cfg, 6000 + i)
        res = A.lauf(E, HI.par_zu(cfg), cfg["T"], bis_leer=True, kappe=cfg["T"] + 150000)
        assert res["leer"] and all(x >= 0 for x in res["loaded"])
        laengste = max(laengste, res["t_ende"])
    assert laengste > 1500


def test_bis_leer_mit_zu_kleiner_kappe_endet_nicht_leer():
    cfg = dict(L=60, q=1, k=4, g=4, r=24, art="geo", s=0.0, rho=1.3, T=1500)
    E = HI.eingaben_zu(cfg, 12456)
    res = A.lauf(E, HI.par_zu(cfg), 1500, bis_leer=True, kappe=1600)
    assert not res["leer"] and res["t_ende"] == 1600 and res["queue"] > 0


# ------------------------------------------------------------------------------------------------------------------------------------ Randfälle
def test_ohne_last_gibt_es_keine_pakete_und_nichts_geschieht():
    w = S.gewichte(0.0)
    E = S.eingaben_offen(1, T=500, lam=0.0, assign=S.zuordnung_g(w), w=w)
    res = A.lauf(E, S.par_ring(60, 4, 4, 2), 500)
    assert res["ind"] == [] and res["fenster"] == 0 and res["leer"] and res["t_ende"] == 500 and res["summe_n"] == 0


def test_ein_tick_laufzeit_und_ungueltige_laufzeit():
    w = S.gewichte(0.0)
    E = S.eingaben_offen(1, T=1, lam=5.0, assign=S.zuordnung_g(w), w=w)
    res = A.lauf(E, S.par_ring(60, 4, 4, 1), 1)
    assert res["t_ende"] == 1
    with pytest.raises(ValueError):
        A.lauf(E, S.par_ring(60, 4, 4, 1), 0)


def test_kleinster_ring_mit_eingabegrenze_r_12_und_eine_stelle():
    L = S.kleinster_ring()
    cfg = dict(L=L, q=1, k=4, g=4, r=12, art="det", s=0.0, rho=1.3, T=3000)
    E = HI.eingaben_zu(cfg, 12457)
    res = A.lauf(E, HI.par_zu(cfg), 3000, warm=500)
    assert HI.abweichungen(res, H.lauf(E, HI.par_zu(cfg), 3000, warm=500)) == []
    cfg1 = dict(cfg, L=60, k=1, g=4)
    r1 = A.lauf(HI.eingaben_zu(cfg1, 12458), HI.par_zu(cfg1), 3000, warm=500)
    assert sum(1 for x in r1["stat"] if x >= 0) <= 3000 // 4 + 1          # eine Stelle mit g = 4 gibt höchstens jeden vierten Tick ein Paket auf


def test_eingabegrenze_bei_r_12_vier_stellen_geben_hoechstens_ein_paket_je_tick_auf():
    cfg = dict(L=60, q=4, k=4, g=4, r=12, art="geo", s=0.0, rho=1.5, T=3000)
    res = A.lauf(HI.eingaben_zu(cfg, 12459), HI.par_zu(cfg), 3000, warm=500)
    eingaben = [t for t in res["ind"] if t >= 0]
    assert len(eingaben) <= 3000                                            # k/g = 1 Paket je Tick
    assert res["fenster"] / 2500 <= 1.0                                     # Durchsatz höchstens Nennkapazität C/r = 1


def test_ein_ring_mit_q_unendlich_kennt_keinen_verpasser_und_q_eins_viele():
    cfg = dict(L=60, q=1, k=4, g=4, r=24, art="geo", s=0.0, rho=1.2, T=3000)
    E = HI.eingaben_zu(cfg, 12460)
    assert sum(A.lauf(E, HI.par_zu(cfg, q=C.UNENDLICH), 3000)["miss"]) == 0
    assert sum(A.lauf(E, HI.par_zu(cfg), 3000)["miss"]) > 100


def test_voller_start_ring_und_rutschen_sind_voll_und_q_unendlich_ist_dafuer_verboten():
    cfg = dict(L=60, q=2, k=4, g=4, r=24, art="geo", s=0.0, rho=1.0, T=100)
    E = HI.eingaben_zu(cfg, 12461)
    res = A.lauf(E, HI.par_zu(cfg), 1, start_voll=True)
    assert res["in_ring"] == 60 and res["n_rutsche"] == [2] * 12             # nach Tick 0: alle Plätze des Rings und der Rutschen belegt, nichts wurde eingegeben
    assert all(x == -1 for x in res["ind"]) and all(x == -1 for x in res["disc"]) and res["fenster"] == 0
    with pytest.raises(ValueError):
        A.lauf(E, HI.par_zu(cfg, q=C.UNENDLICH), 10, start_voll=True)
    with pytest.raises(ValueError):
        A.lauf(E, HI.par_zu(cfg), 10, start_voll=True, zaehle=True)


def test_zeitbedarf_eines_offenen_laufs_mit_30000_ticks():
    """K11 der Hypothesen: Erwartung etwa 0,25 s, Schwelle unter 2 s; hier großzügig 10 s, damit ein langsamer Rechner den Test nicht kippt (Messwert in BAUSTAND.md)."""
    w = S.gewichte(0.0)
    a = S.zuordnung_g(w)
    E = S.eingaben_offen(12462, T=30000, lam=S.last_zu_rate(1.2, 24, 1 / 12), assign=a, w=w)
    t0 = time.perf_counter()
    A.lauf(E, S.par_ring(60, 4, 4, 2), 30000, warm=6000)
    assert time.perf_counter() - t0 < 10.0


def test_groessenordnung_des_plateaus_bei_ueberlast_rauchprobe():
    """Nur eine Rauchprobe (3 Zufalls-Seeds, ρ = 1,2): Plateau liegt in der Größenordnung der Vormessung; die Messung selbst ist Aufgabe von S2."""
    import rsr_evaluation as V
    w = S.gewichte(0.0)
    a = S.zuordnung_g(w)
    soll = {1: (60.0, 70.0), 2: (75.0, 86.0), 4: (82.0, 92.0)}
    for q, (lo, hi) in soll.items():
        xs = [V.in_prozent_nennkapazitaet(V.durchsatz(A.lauf(S.eingaben_offen(sd, T=12000, lam=S.last_zu_rate(1.2, 24, 1 / 12), assign=a, w=w),
                                                               S.par_ring(60, 4, 4, q), 12000, warm=3000), 3000, 12000), 24) for sd in (12463, 12464, 12465)]
        assert lo < sum(xs) / 3 < hi, (q, xs)


# ------------------------------------------------------------------------------------------------------------------------------------ Zähler der Wartemessung
def _zaehler_aus_zeitstempeln(res, cfg, warm, Tend):
    """Rutschen-Ticks belegt / frei mit Paket / frei ohne Paket aus den Zeitstempeln (ohne den Simulator zu benutzen)."""
    par = HI.par_zu(cfg)
    C_, chute = par["C"], res["chute_of"]
    bel = mit = ohne = 0
    for c in range(C_):
        pk = [i for i in range(len(chute)) if chute[i] == c]
        d = sorted(res["disc"][i] for i in pk if res["disc"][i] >= 0)
        f = sorted(res["loaded"][i] for i in pk if res["loaded"][i] >= 0)
        e = sorted(res["ind"][i] for i in pk if res["ind"][i] >= 0)
        for t in range(warm, Tend):
            n = bisect_right(d, t) - bisect_right(f, t)
            im_ring = bisect_right(e, t) - bisect_right(d, t)
            if n > 0:
                bel += 1
            elif im_ring > 0:
                mit += 1
            else:
                ohne += 1
    return bel, mit, ohne


@pytest.mark.parametrize("L,q,rho", [(30, 2, 1.3), (60, 1, 1.0), (120, 4, 1.3)])
def test_zaehler_gleichen_den_aus_den_zeitstempeln_neu_gezaehlten(L, q, rho):
    cfg = dict(L=L, q=q, k=4, g=4, r=24, art="geo", s=0.0, rho=rho, T=2500)
    E = HI.eingaben_zu(cfg, 12466)
    res = A.lauf(E, HI.par_zu(cfg), 2500, warm=500, zaehle=True)
    bel, mit, ohne, ring_summe, queue_summe, wait_summe, wait_n = res["z"]
    assert (bel, mit, ohne) == _zaehler_aus_zeitstempeln(res, cfg, 500, 2500)
    assert bel + mit + ohne == 12 * 2000
    ref = H.lauf(E, HI.par_zu(cfg), 2500, warm=500)
    assert HI.abweichungen(res, ref) == []                              # das Zählen verändert den Lauf nicht
    assert wait_n > 0 and wait_summe >= 0


def test_belegte_rutschen_ticks_sind_gleich_x_mal_r_durch_c():
    """Eigenschaft (Plan Abschnitt 8): belegt · C = X · r, also Anteil belegt = 2 X bei r = 24, C = 12; Toleranz 0,02."""
    import rsr_evaluation as V
    cfg = dict(L=120, q=2, k=4, g=4, r=24, art="geo", s=0.0, rho=1.3, T=8000)
    E = HI.eingaben_zu(cfg, 12467)
    res = A.lauf(E, HI.par_zu(cfg), 8000, warm=2000, zaehle=True)
    w = V.warteanteile(res["z"], 6000, 120)
    assert abs(w["belegt"] - 2 * V.durchsatz(res, 2000, 8000)) < 0.02
    assert 0.8 < w["ringbelegung"] <= 1.0
