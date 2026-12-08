"""Zweitumsetzung des Ringsorter-Kerns, allein aus KERN.md gebaut (blind)."""

import bisect
import decimal
import hashlib
import math

MASK = (1 << 64) - 1
CTX = decimal.Context(prec=45)
NIE = -1
UNBEGRENZT = 10 ** 9


class SM64:
    def __init__(self, z):
        self.z = z & MASK

    def next(self):
        self.z = (self.z + 0x9E3779B97F4A7C15) & MASK
        w = self.z
        w = ((w ^ (w >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        w = ((w ^ (w >> 27)) * 0x94D049BB133111EB) & MASK
        return w ^ (w >> 31)

    def unif(self):
        return (self.next() >> 11) / float(1 << 53)


def strom(seed, zweck, nr):
    z0 = SM64(seed).next()
    z1 = SM64(z0 ^ zweck).next()
    z2 = SM64(z1 ^ nr).next()
    return SM64(z2)


def orte_ring(L, C, k):
    spos = [(s * L) // k for s in range(k)]
    for a in (2, 1, 3, 4, 5):
        cpos = [((c * L) // C + a) % L for c in range(C)]
        if len(set(cpos)) == C and not (set(cpos) & set(spos)):
            return cpos, spos
    raise ValueError("ungueltige Anordnung")


def gewichte(s, D):
    roh = []
    for d in range(D):
        if s == 0:
            roh.append(1.0)
        else:
            p = CTX.power(decimal.Decimal(d + 1), decimal.Decimal(s))
            roh.append(float(CTX.divide(decimal.Decimal(1), p)))
    summe = 0.0
    for x in roh:
        summe += x
    return [x / summe for x in roh]


def regel_g(w, C, grenze=3):
    D = len(w)
    ordnung = sorted(range(D), key=lambda d: (-w[d], d))
    summen = [0.0] * C
    anz = [0] * C
    zuo = [0] * D
    for d in ordnung:
        best = None
        for c in range(C):
            if anz[c] >= grenze:
                continue
            if best is None or summen[c] < summen[best]:
                best = c
        zuo[d] = best
        summen[best] += w[d]
        anz[best] += 1
    return zuo, max(summen)


def poisson_tabelle(lam):
    p = float(CTX.exp(decimal.Decimal(-lam)))
    c = p
    tab = [c]
    k = 0
    grenze = 1.0 - 2.0 ** -53
    while not (c >= grenze or k == 2000):
        k += 1
        p = p * lam / k
        c = c + p
        tab.append(c)
    return tab


def schwellen_geo(r):
    f = 1.0 - 1.0 / r
    t = 1.0
    a = []
    while True:
        a.append(-t)
        if t < 2.0 ** -54:
            break
        t = t * f
    return a


class Raeumzeit:
    def __init__(self, seed, c, art, r):
        self.st = strom(seed, 3, c)
        self.art = art
        self.r = r
        self.tab = schwellen_geo(r) if art == "geo" else None

    def naechste(self):
        u = self.st.unif()
        if self.art == "det":
            return self.r
        return bisect.bisect_left(self.tab, -u)


def eingaben(cfg, C=12, D=36):
    L, k = cfg["L"], cfg["k"]
    cpos, spos = orte_ring(L, C, k)
    w = gewichte(cfg["s"], D)
    cum = []
    acc = 0.0
    for x in w:
        acc += x
        cum.append(acc)
    zuo, m = regel_g(w, C)
    T = cfg["T"]
    seed = cfg["seed"]
    if cfg["modus"] == "saturiert":
        arr = []
        N = T + 20
    else:
        lam = cfg["rho"] / (cfg["r"] * m)
        tab = poisson_tabelle(lam)
        st = strom(seed, 1, 0)
        arr = []
        for t in range(T):
            u = st.unif()
            n = bisect.bisect_right(tab, u)
            arr.extend([t] * n)
        N = len(arr)
    sz = strom(seed, 2, 0)
    ziel = []
    for i in range(N):
        u = sz.unif()
        ziel.append(min(bisect.bisect_right(cum, u), D - 1))
    chute = [zuo[z] for z in ziel]
    svc = []
    for c in range(C):
        rz = Raeumzeit(seed, c, cfg["art"], cfg["r"])
        svc.append([rz.naechste() for _ in range(60)])
    return dict(cpos=cpos, spos=spos, zuo=zuo, m=m, arr=arr, ziel=ziel, chute=chute, svc=svc, N=N)


def lauf(cfg, E, C=12):
    L, k, g, q = cfg["L"], cfg["k"], cfg["g"], cfg["q"]
    modus = cfg["modus"]
    Tend, warm = cfg["T"], cfg["warm"]
    cpos, spos = E["cpos"], E["spos"]
    arr, chute = E["arr"], E["chute"]
    N = E["N"]
    sat = modus == "saturiert"
    bis_leer = modus == "bis_leer"
    grenze = 100000 if bis_leer else Tend
    rz = [Raeumzeit(cfg["seed"], c, cfg["art"], cfg["r"]) for c in range(C)]

    ind = [NIE] * N
    disc = [NIE] * N
    loaded = [NIE] * N
    miss = [0] * N
    stat = [NIE] * N

    ring = [-1] * L  # je Tray: -1 leer, >=0 Paket, <=-2 Vorlast mit Ziel -(x+2)
    fifo = [[] for _ in range(C)]  # Listen von Paketen (<0 = Vorlast)
    n = [0] * C
    raeum = [None] * C  # (Paket, Endtick)
    last = [-10 ** 9] * k
    queue_head = 0  # Zeiger in arr-Reihenfolge (Pakete 0..N-1 angekommen bis arrived)
    arrived = 0
    next_sat = 0
    in_ring = 0
    fenster = 0
    summe_n = 0
    loaded_count = 0
    inserted = 0
    leer = 0

    if modus == "start_voll":
        for c in range(C):
            for _ in range(q):
                fifo[c].append(-2)
            n[c] = q
        for j in range(L):
            ring[j] = -(2 + (j % C))
        in_ring = L

    t_ende = grenze
    for t in range(grenze):
        # 1 Raeumungen enden
        for c in range(C):
            rr = raeum[c]
            if rr is not None and rr[1] == t:
                n[c] -= 1
                if rr[0] >= 0:
                    loaded[rr[0]] = t
                    loaded_count += 1
                raeum[c] = None
                if warm <= t < Tend:
                    fenster += 1
        # 2 Ankuenfte
        if not sat:
            while arrived < N and arr[arrived] == t:
                arrived += 1
        # 3 Rutschen
        for c in range(C):
            tray = (cpos[c] - t) % L
            pk = ring[tray]
            if pk == -1:
                continue
            ziel_c = chute[pk] if pk >= 0 else -(pk + 2)
            if ziel_c != c:
                continue
            if n[c] < q:
                if pk >= 0:
                    disc[pk] = t
                in_ring -= 1
                ring[tray] = -1
                n[c] += 1
                fifo[c].append(pk if pk >= 0 else -2)
            else:
                if pk >= 0:
                    miss[pk] += 1
        # 4 Stellen
        for s in range(k):
            if t - last[s] < g:
                continue
            tray = (spos[s] - t) % L
            if ring[tray] != -1:
                continue
            if sat:
                if next_sat >= N:
                    continue
                pk = next_sat
                next_sat += 1
                inserted += 1
            else:
                if queue_head >= arrived:
                    continue
                pk = queue_head
                queue_head += 1
            ring[tray] = pk
            in_ring += 1
            ind[pk] = t
            stat[pk] = s
            last[s] = t
        # 5 Raeumungen beginnen
        for c in range(C):
            if raeum[c] is None and fifo[c]:
                pk = fifo[c].pop(0)
                d = rz[c].naechste()
                raeum[c] = (pk, t + d)
        # Leerpruefung
        if bis_leer:
            if (arrived == N and in_ring == 0 and queue_head == arrived
                    and all(x is None for x in raeum) and all(len(f) == 0 for f in fifo)):
                leer = 1
                t_ende = t + 1
                # 6 Messung (summe_n addiert 0, System leer)
                insys_now = (arrived if not sat else inserted) - loaded_count
                summe_n += insys_now
                break
        # 6 Messung
        insys_now = (inserted if sat else arrived) - loaded_count
        summe_n += insys_now
    queue_len = 0 if sat else arrived - queue_head
    insys = (inserted if sat else arrived) - loaded_count
    return dict(ind=ind, disc=disc, loaded=loaded, miss=miss, stat=stat, fenster=fenster,
                summe_n=summe_n, t_ende=t_ende, in_ring=in_ring, queue=queue_len,
                n_rutsche=list(n), insys=insys, leer=leer)


def _liste(name, v):
    return name + ":" + ",".join(str(x) for x in v)


def hash_ein(E, C=12):
    teile = [_liste("arr", E["arr"]), _liste("ziel", E["ziel"]), _liste("chute", E["chute"])]
    for c in range(C):
        teile.append(_liste("svc%d" % c, E["svc"][c]))
    return ";".join(teile)


def text_erg(R):
    teile = [_liste(x, R[x]) for x in ("ind", "disc", "loaded", "miss", "stat")]
    teile += ["fenster:%d" % R["fenster"], "summe_n:%d" % R["summe_n"], "t_ende:%d" % R["t_ende"],
              "in_ring:%d" % R["in_ring"], "queue:%d" % R["queue"], _liste("n_rutsche", R["n_rutsche"]),
              "insys:%d" % R["insys"], "leer:%d" % R["leer"]]
    return ";".join(teile)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
