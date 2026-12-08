"""Szene der Draufsicht (`rsr_szene.py`): sie bildet nur das Protokoll eines Laufs ab und rechnet nichts Neues. Geprüft wird gegen den Lauf selbst, nicht gegen die Szene:
jedes Paket des Ausschnitts genau einmal, Reihenfolge der Ereignisse, Ort jedes Pakets zu jedem Tick, Füllstand höchstens q und gleich der Zählung aus den Zeitstempeln,
Zähler gleich den Zählern des Laufs und dem Prüfer, Räumbeginn gegen die Räumzeitfolge des Zufallsstroms, Determinismus (Hash), Randfälle (q = 1, q = ∞, leerer Ausschnitt,
gesättigter Lauf, Ausschnitt ab Tick 0), und dass die Szene nicht von der Länge des Laufs abhängt."""

import ast
import json
import re
from pathlib import Path

import hilfen as HI
import pytest
import rsr_algorithm as A
import rsr_constants as C
import rsr_live as LV
import rsr_pruefer as P
import rsr_scenario as S
import rsr_szene as Z

DEMO = Path(__file__).resolve().parent.parent
VON, DAUER = 1500, 300
BIS = VON + DAUER
# Hash der kanonischen Textform der Szene von L = 60, q = 2, r = 24 Ticks geometrisch, gleichverteilte Ziele, Last 1,2, Zufalls-Seed 12400, Ticks 1500 bis 1799 (SHA-256);
# er gilt auf jeder Plattform (nur Ganzzahlen und IEEE-Grundrechenarten im Kern), ein Linux-Lauf muss denselben Wert liefern
HASH_REFERENZ = "6c5340a770a6c8cefcc0c86fe0c630c4903d5b4af1ae2ca7d4a004477e27444e"


def _cfg(L=60, q=2, s=0.0, rho=1.2, r=24, art="geo", T=BIS):
    return dict(L=L, q=q, k=C.K_STELLEN, g=C.G_ABSTAND, r=r, art=art, s=s, rho=rho, T=T)


def _lauf(cfg, seed=12400, warm=VON, T=None):
    cfg = dict(cfg, T=T or cfg["T"])
    par = HI.par_zu(cfg)
    E = HI.eingaben_zu(cfg, seed)
    return E, par, A.lauf(E, par, cfg["T"], warm=warm)


@pytest.fixture(scope="module")
def basis():
    E, par, res = _lauf(_cfg())
    sz = Z.szene(par, res, VON, DAUER, {"seed": 12400})
    return E, par, res, sz


# ---------------------------------------------------------------- Pakete
def test_jedes_paket_des_ausschnitts_genau_einmal(basis):
    E, par, res, sz = basis
    soll = [i for i in range(len(res["ind"])) if res["arr"][i] < BIS and not (0 <= res["loaded"][i] < VON)]
    nummern = [p["nr"] for p in sz["pakete"]]
    assert nummern == soll and len(set(nummern)) == len(nummern) and len(nummern) > 100
    assert sz["von"] == VON and sz["bis"] == BIS


def test_ereignisreihenfolge_je_paket(basis):
    E, par, res, sz = basis
    L = par["L"]
    gesehen = {"verpasser": 0, "abnahme": 0, "verladen": 0, "rb": 0}
    for p in sz["pakete"]:
        i = p["nr"]
        assert p["an"] == res["arr"][i] and p["ziel"] == res["chute_of"][i]
        if p["ein"] is None:
            assert p["ab"] is None and p["ve"] is None and p["vp"] == [] and p["platz"] is None and p["rb"] is None
            continue
        assert p["an"] <= p["ein"] < BIS and p["stelle"] == res["stat"][i]
        kette = [p["ein"]] + p["vp"] + ([p["ab"]] if p["ab"] is not None else [])
        assert all(a < b for a, b in zip(kette, kette[1:])), kette
        assert all(b - a == L for a, b in zip(kette[1:], kette[2:]))                      # jede Vorbeifahrt eine Runde nach der letzten
        dist = (par["cpos"][p["ziel"]] - par["spos"][p["stelle"]]) % L
        assert not p["vp"] or p["vp"][0] == p["ein"] + dist
        if p["ab"] is not None:
            assert p["ab"] == p["ein"] + dist + L * res["miss"][i] and len(p["vp"]) == res["miss"][i]
            gesehen["abnahme"] += 1
            if p["rb"] is not None:
                assert p["ab"] <= p["rb"] and (p["ve"] is None or p["rb"] < p["ve"])
                gesehen["rb"] += 1
        else:
            assert p["ve"] is None and p["rb"] is None
        if p["ve"] is not None:
            assert p["rb"] is not None and p["ve"] > p["rb"]
            gesehen["verladen"] += 1
        gesehen["verpasser"] += len(p["vp"])
    assert all(v > 20 for v in gesehen.values()), gesehen                                  # jede Art von Ereignis kommt im Ausschnitt vor


def test_ort_jedes_pakets_zu_jedem_tick_ist_platz_plus_tick_mod_l(basis):
    E, par, res, sz = basis
    L, cpos, spos = par["L"], par["cpos"], par["spos"]
    belegt_je_tick = {}
    for p in sz["pakete"]:
        if p["ein"] is None:
            continue
        ende = p["ab"] if p["ab"] is not None else BIS - 1
        assert (p["platz"] + p["ein"]) % L == spos[p["stelle"]]                            # bei der Eingabe an der Stelle
        for v in p["vp"]:
            assert (p["platz"] + v) % L == cpos[p["ziel"]]                                 # bei jedem Verpasser an der Rutsche des Ziels
        if p["ab"] is not None:
            assert (p["platz"] + p["ab"]) % L == cpos[p["ziel"]]                           # bei der Abnahme an der Rutsche
        for t in range(p["ein"], ende + (0 if p["ab"] is not None else 1)):                # auf dem Ring bis zum Tick vor der Abnahme
            belegt_je_tick.setdefault(t, []).append((p["platz"] + t) % L)
    assert len(belegt_je_tick) > 250
    for t, orte in belegt_je_tick.items():
        assert len(orte) == len(set(orte)), t                                              # nie zwei Pakete auf einem Ort
    # der Stand am Ende des Ausschnitts: Zahl auf dem Ring und in der Schlange gleich den Zählern des Laufs
    assert sz["ende"]["ring"] == res["in_ring"] and sz["ende"]["schlange"] == res["queue"]


def test_die_szene_ist_vom_pruefer_gedeckt(basis):
    """Der Prüfer (nur aus Zeitstempeln) findet im Lauf nichts: die Szene bildet also ein richtiges Protokoll ab."""
    E, par, res, sz = basis
    assert P.pruefe(E, par, res) == []


# ---------------------------------------------------------------- Füllstand
def _belegung(res, c, t):
    """Pakete in der Rutsche c am Ende des Ticks t, nur aus den Zeitstempeln des Laufs."""
    return sum(1 for i in range(len(res["disc"])) if res["chute_of"][i] == c and 0 <= res["disc"][i] <= t and (res["loaded"][i] < 0 or res["loaded"][i] > t))


@pytest.mark.parametrize("q", [1, 2, 4])
def test_fuellstand_hoechstens_q_und_gleich_der_zaehlung_aus_den_zeitstempeln(q):
    E, par, res = _lauf(_cfg(q=q), warm=VON)
    sz = Z.szene(par, res, VON, DAUER)
    assert len(sz["fuell"]) == par["C"] and all(len(z) == DAUER + 1 for z in sz["fuell"])
    for c in range(par["C"]):
        for j, n in enumerate(sz["fuell"][c]):
            assert 0 <= n <= q
            if j % 7 == 0 or j == DAUER:
                assert n == _belegung(res, c, VON - 1 + j), (c, j)
    assert [z[-1] for z in sz["fuell"]] == res["n_rutsche"]                                # Stand am Ende gleich den Zählern des Laufs
    assert any(n == q for z in sz["fuell"] for n in z)                                     # volle Rutschen kommen vor


def test_verpasser_nur_bei_voller_rutsche_und_abnahme_nur_bei_belegung_im_ausschnitt(basis):
    E, par, res, sz = basis
    q = par["q"]
    pruefungen = 0
    for p in sz["pakete"]:
        f = sz["fuell"][p["ziel"]]
        for v in p["vp"]:
            if v >= VON - 1:
                assert f[v - (VON - 1)] == q                                               # beim Vorbeifahren ist die Rutsche voll
                pruefungen += 1
        if p["ab"] is not None and p["ab"] >= VON:
            assert 1 <= f[p["ab"] - (VON - 1)] <= q
            assert f[p["ab"] - (VON - 1)] == f[p["ab"] - VON] + 1 - sum(1 for x in sz["pakete"] if x["ziel"] == p["ziel"] and x["ve"] == p["ab"])
    assert pruefungen > 100


def test_raeumer_segmente_ueberlappen_nicht_und_dauer_gleich_der_raeumzeit_aus_dem_strom(basis):
    E, par, res, sz = basis
    for liste in sz["raeumer"]:
        for a, b in zip(liste, liste[1:]):
            assert a[1] is not None and a[1] <= b[0]
    # Räumbeginn aus dem ganzen Protokoll: Verladung − Beginn = n-te Räumzeit der Rutsche (n = Platz in der FIFO-Liste)
    rb = Z.raeumbeginne(res, par["C"])
    geprueft = 0
    for c in range(par["C"]):
        fifo = sorted((i for i in range(len(res["disc"])) if res["chute_of"][i] == c and res["disc"][i] >= 0), key=lambda i: res["disc"][i])
        for n, i in enumerate(fifo):
            if res["loaded"][i] >= 0:
                assert res["loaded"][i] - rb[i] == E["svc"][c][n], (c, n)
                geprueft += 1
    assert geprueft > 500


# ---------------------------------------------------------------- Zähler
def test_zaehler_der_szene_gleich_den_zaehlern_des_laufs():
    """Ausschnitt = ganzer Lauf: Zähler der Szene gleich den Zählern des Laufs (Eingaben, Entnahmen, Verladungen, Verpasser) und dem Prüfer."""
    T = 600
    E, par, res = _lauf(_cfg(T=T), warm=0)
    sz = Z.szene(par, res, 0, T)
    assert sz["summe"]["aufgegeben"] == sum(1 for t in res["ind"] if t >= 0)
    assert sz["summe"]["abgenommen"] == sum(1 for t in res["disc"] if t >= 0)
    assert sz["summe"]["verpasser"] == sum(res["miss"])
    assert sz["summe"]["verladen"] == res["fenster"] == sum(1 for t in res["loaded"] if t >= 0)
    assert sz["summe"]["rutschen_ticks_voll"] == sum(1 for c in range(par["C"]) for j in range(1, T + 1) if sz["fuell"][c][j] == par["q"]) > 0
    assert sz["ende"] == {"schlange": res["queue"], "ring": res["in_ring"], "rutschen": res["n_rutsche"]}
    assert P.pruefe(E, par, res) == []
    assert len(sz["pakete"]) == len(res["ind"]) and sz["fuell"][0][0] == 0                  # Ausschnitt ab Tick 0: Anfangsstand leer


def test_zaehler_im_ausschnitt_gleich_den_zaehlern_aus_dem_protokoll(basis):
    E, par, res, sz = basis
    L = par["L"]
    ind, disc, loaded, miss, stat, ziel = res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"], res["chute_of"]
    vp = 0
    for i in range(len(ind)):
        if ind[i] >= 0:
            dist = (par["cpos"][ziel[i]] - par["spos"][stat[i]]) % L
            vp += sum(1 for k in range(miss[i]) if VON <= ind[i] + dist + L * k < BIS)
    s = sz["summe"]
    assert s["aufgegeben"] == sum(1 for t in ind if VON <= t < BIS)
    assert s["abgenommen"] == sum(1 for t in disc if VON <= t < BIS)
    assert s["verladen"] == sum(1 for t in loaded if VON <= t < BIS) == res["fenster"]    # Messfenster des Laufs = Ausschnitt (warm = VON)
    assert s["verpasser"] == vp > 100


# ---------------------------------------------------------------- Determinismus, Länge des Laufs, Herkunft
def test_szene_ist_deterministisch_und_haengt_vom_zufalls_seed_ab():
    a = Z.szene_live(60, 2, 0.0, 24, "geo", 1.2, 12400, von=VON, dauer=DAUER)
    b = Z.szene_live(60, 2, 0.0, 24, "geo", 1.2, 12400, von=VON, dauer=DAUER)
    c = Z.szene_live(60, 2, 0.0, 24, "geo", 1.2, 12401, von=VON, dauer=DAUER)
    assert a == b and Z.szene_hash(a) == Z.szene_hash(b) and Z.szene_text(a) == Z.szene_text(b)
    assert Z.szene_hash(a) != Z.szene_hash(c)
    assert json.loads(Z.szene_text(a)) == a                                                  # nur JSON-Typen, verlustfrei


def test_hash_der_referenzszene_ist_auf_jeder_plattform_gleich():
    sz = Z.szene_live(60, 2, 0.0, 24, "geo", 1.2, 12400, von=VON, dauer=DAUER)
    assert Z.szene_hash(sz) == HASH_REFERENZ


def test_szene_haengt_nicht_von_der_laenge_des_laufs_ab(basis):
    """Ein längerer Lauf hat bis zum Ende des Ausschnitts dieselben Zeitstempel; die Szene schneidet alles ab `bis` ab und ist dieselbe."""
    E, par, res, sz = basis
    cfg = _cfg(T=BIS + 2500)
    par2 = HI.par_zu(cfg)
    res2 = A.lauf(HI.eingaben_zu(cfg, 12400), par2, cfg["T"], warm=VON)
    assert Z.szene(par2, res2, VON, DAUER, {"seed": 12400}) == sz


def test_szene_ist_der_anfang_des_einzellaufs_aus_e1():
    """Die App sagt, der Lauf sei derselbe wie der Einzellauf in E1 (Last aus dem Regler, erster Zufalls-Seed, 30 000 Ticks), nur kürzer."""
    L, q, s, r, art, rho, seed = 60, 2, 0.0, 24, "geo", 1.2, C.LIVE_SEEDS[0]
    par, w, a, m, lam = LV.grundlage(L, q, s, rho, r)
    E = S.eingaben_offen(seed, T=C.T_LAUF, lam=lam, assign=a, w=w, r=r, art=art)
    lang = A.lauf(E, par, C.T_LAUF, warm=C.WARM)
    kopf = {"r": r, "art": art, "s": s, "rho": rho, "seed": seed}
    assert Z.szene(par, lang, Z.SZENE_AB, Z.SZENE_DAUER, kopf) == Z.szene_live(L, q, s, r, art, rho, seed)


def test_ausschnitt_der_app_liegt_im_messfenster():
    assert Z.SZENE_AB == C.WARM == 6000 and Z.SZENE_DAUER == 300 and Z.SZENE_AB + Z.SZENE_DAUER <= C.T_LAUF


def test_die_zahlen_des_readme_abschnitts_draufsicht_sind_die_konstanten():
    readme = (DEMO / "README.md").read_text(encoding="utf-8")
    abschnitt = readme.split("## Draufsicht")[1].split("## Modell und Annahmen")[0]
    assert "%d Ticks ab dem Beginn des Messfensters (Tick %d)" % (Z.SZENE_DAUER, Z.SZENE_AB) in abschnitt
    assert "der erste des Rasters, %d" % C.LIVE_SEEDS[0] in abschnitt and "die %d Rutschen" % C.C_RUTSCHEN in abschnitt
    assert "rechnet nichts" in abschnitt and "Der Kern bleibt unverändert" in abschnitt


# ---------------------------------------------------------------- Randfälle
def test_q_gleich_1_jede_besetzte_rutsche_ist_voll():
    E, par, res = _lauf(_cfg(q=1))
    sz = Z.szene(par, res, VON, DAUER)
    assert sz["kopf"]["q"] == 1 and not sz["kopf"]["unbegrenzt"]
    assert all(n in (0, 1) for z in sz["fuell"] for n in z)
    assert sz["summe"]["rutschen_ticks_voll"] == sum(n for z in sz["fuell"] for n in z[1:]) > 0      # bei q = 1 ist „belegt“ gleich „voll“
    assert sz["summe"]["verpasser"] > 0


def test_q_unendlich_nie_voll_und_nie_ein_verpasser():
    cfg = dict(_cfg(), q=C.UNENDLICH)
    E, par, res = _lauf(cfg)
    sz = Z.szene(par, res, VON, DAUER)
    assert sz["kopf"]["unbegrenzt"] and sz["kopf"]["q"] == C.UNENDLICH
    assert sz["summe"]["verpasser"] == 0 and sz["summe"]["rutschen_ticks_voll"] == 0 and all(p["vp"] == [] for p in sz["pakete"])
    assert max(n for z in sz["fuell"] for n in z) >= 2                                        # mehrere Pakete je Rutsche zugleich möglich
    assert P.pruefe(E, par, res) == []
    # mit Verpassern gerechnet ist die Szene dieselbe Abbildung: abgenommen = Eingabe + Abstand
    for p in sz["pakete"]:
        if p["ab"] is not None:
            assert p["ab"] == p["ein"] + (par["cpos"][p["ziel"]] - par["spos"][p["stelle"]]) % par["L"]


def test_leerer_ausschnitt():
    par = S.par_ring(60, 4, 4, 2)
    E = S.eingaben_fest([100], [0], [[5] * 10 for _ in range(12)])
    res = A.lauf(E, par, 50)
    sz = Z.szene(par, res, 0, 50)
    assert sz["pakete"] == [] and sz["raeumer"] == [[] for _ in range(12)] and all(set(z) == {0} for z in sz["fuell"])
    assert sz["summe"] == {"aufgegeben": 0, "abgenommen": 0, "verpasser": 0, "verladen": 0, "rutschen_ticks_voll": 0} and sz["ende"]["rutschen"] == [0] * 12
    json.dumps(sz)
    # ein Ausschnitt nach der Räumung des einzigen Pakets ist ebenfalls leer
    res2 = A.lauf(S.eingaben_fest([3], [0], [[5] * 10 for _ in range(12)]), par, 400)
    assert res2["loaded"][0] > 0
    assert Z.szene(par, res2, 300, 50)["pakete"] == []
    assert [p["nr"] for p in Z.szene(par, res2, res2["loaded"][0], 10)["pakete"]] == [0]       # Verladung im ersten Tick des Ausschnitts: noch dabei
    assert Z.szene(par, res2, res2["loaded"][0] + 1, 10)["pakete"] == []


def test_gesaettigter_lauf_hat_keine_schlange_und_ankunft_gleich_eingabe():
    cfg = _cfg(T=400)
    par = HI.par_zu(cfg)
    E = HI.eingaben_saturiert_zu(cfg, 12452)
    res = A.lauf(E, par, 400, saturiert=True)
    sz = Z.szene(par, res, 100, 300)                                                           # bis = Ende des Laufs: der Stand am Ende ist der des Laufs
    assert sz["pakete"] and all(p["ein"] is not None and p["an"] == p["ein"] for p in sz["pakete"])
    assert sz["ende"]["schlange"] == 0 and sz["ende"]["ring"] == res["in_ring"]


def test_fehler_bei_unmoeglichem_ausschnitt_und_bei_widerspruch_im_protokoll(basis):
    E, par, res, sz = basis
    with pytest.raises(ValueError):
        Z.szene(par, res, 0, 0)
    with pytest.raises(ValueError):
        Z.szene(par, res, -1, 10)
    falsch = dict(res, disc=[t + 1 if t >= 0 else t for t in res["disc"]])
    with pytest.raises(ValueError, match="Entnahme"):
        Z.szene(par, falsch, VON, DAUER)
    gleich = dict(par, cpos=[par["spos"][0]] + par["cpos"][1:])                                # Rutsche 0 am Ort der Stelle 0: nicht erlaubt
    res_g = A.lauf(HI.eingaben_zu(_cfg(), 12400), gleich, BIS, warm=VON)
    with pytest.raises(ValueError, match="selben Ort"):
        Z.szene(gleich, res_g, VON, DAUER)


# ---------------------------------------------------------------- Form der Szene, Plattform
def test_nur_ganzzahlen_in_paketen_fuellstand_und_raeumern(basis):
    E, par, res, sz = basis

    def ganz(x):
        if isinstance(x, list):
            return all(ganz(y) for y in x)
        return x is None or (isinstance(x, int) and not isinstance(x, bool))

    assert all(ganz([p[k] for k in p]) for p in sz["pakete"]) and ganz(sz["fuell"]) and ganz(sz["raeumer"]) and ganz(sz["ring"]["cpos"]) and ganz(sz["ring"]["spos"])
    assert set(sz) == {"format", "kopf", "von", "bis", "ring", "pakete", "fuell", "raeumer", "summe", "ende"}
    assert set(sz["pakete"][0]) == {"nr", "ziel", "an", "ein", "stelle", "platz", "ab", "rb", "ve", "vp"}


def test_szenenbau_benutzt_keine_gleitkomma_funktionen_der_c_bibliothek():
    """Kein `**`, kein pow, exp, log und kein math im Szenenbau (DEMO-PLAYBOOK §5, Letztes-Bit-Fallen unter Linux)."""
    baum = ast.parse((DEMO / "rsr_szene.py").read_text(encoding="utf-8"))
    for knoten in ast.walk(baum):
        assert not (isinstance(knoten, ast.BinOp) and isinstance(knoten.op, ast.Pow))
        assert not (isinstance(knoten, ast.Name) and knoten.id in ("pow", "exp", "log", "math"))
        assert not (isinstance(knoten, ast.Attribute) and knoten.attr in ("pow", "exp", "log"))
        assert not (isinstance(knoten, ast.Import) and any(a.name == "math" for a in knoten.names))
    text = (DEMO / "rsr_szene.py").read_text(encoding="utf-8")
    assert not re.search(r"(trägt|tragen|Saatwert|Schwanz)", text, flags=re.I) and not re.search(r"(?<!Zufalls-)Seeds?\b", text)


def test_der_kern_bleibt_unveraendert():
    """Die Szene hängt am Kern, ändert ihn aber nicht: Prüfsummen der kopierten Teile gelten weiter (siehe test_kern_kopie), und kein Kernmodul importiert die Szene."""
    for name in ("rsr_algorithm.py", "rsr_scenario.py", "rsr_pruefer.py", "rsr_takt.py", "rsr_rng.py"):
        assert "rsr_szene" not in (DEMO / name).read_text(encoding="utf-8"), name
