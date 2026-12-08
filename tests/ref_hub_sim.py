"""Minimalmodell Paket-Hub (Ringsorter): Eingabestellen -> Ring -> Rutschen (Kapazität q, Räumzeit) -> Frist.
Modellannahmen, keine Branchendaten. Regeln siehe HYPOTHESEN.md, Abschnitt 0."""
import heapq
from collections import deque

import numpy as np

UNENDLICH = 10 ** 9


def strom(seed, zweck, nr=0):
    return np.random.default_rng([int(seed), int(zweck), int(nr)])


def orte(L=60, C=12, k=4):
    """Rutschen an 5c+2, Stellen an 5*round(j*C/k) (Standardring); sonst gleichmäßig."""
    if L == 60 and C == 12:
        cpos = [5 * c + 2 for c in range(C)]
        spos = [5 * int(round(j * 12 / k)) % 60 for j in range(k)]
    else:
        raise ValueError("Orte nur für den Standardring; sonst explizit angeben")
    return cpos, spos


def gewichte(s, D=36):
    w = 1.0 / (np.arange(D) + 1.0) ** s
    return w / w.sum()


def zuordnung(regel, w, C=12, seed=0):
    """Ziel -> Rutsche. 3 Ziele je Rutsche (D/C). Gleichstände: kleinste Rutschennummer / kleinster Zielindex."""
    D = len(w)
    per = D // C
    if regel == "K":
        return np.arange(D) // per
    if regel == "G":
        last = [0.0] * C
        zahl = [0] * C
        res = np.zeros(D, dtype=int)
        for d in sorted(range(D), key=lambda d: (-w[d], d)):
            c = min((c for c in range(C) if zahl[c] < per), key=lambda c: (last[c], c))
            res[d] = c
            last[c] += w[d]
            zahl[c] += 1
        return res
    if regel == "Z":
        perm = strom(seed, 4).permutation(D)
        res = np.zeros(D, dtype=int)
        for i, d in enumerate(perm):
            res[d] = i // per
        return res
    if regel == "P":
        return (5 * (np.arange(D) // per)) % C
    raise ValueError(regel)


def max_anteil(assign, w, C=12):
    return float(np.bincount(assign, weights=w, minlength=C).max())


def ankunft_quantil(u, P, profil=None):
    """u sortierte Gleichverteilte -> Ankunftszeiten (ganze Ticks) in [0,P). profil=None gleichmäßig, sonst (phi, w)."""
    if profil is None or profil[0] == 0:
        x = P * u
    else:
        phi, w = profil
        a = P * (0.5 - w / 2.0)
        b = P * (0.5 + w / 2.0)
        xs = np.array([0.0, a, b, float(P)])
        fs = np.array([0.0, (1 - phi) * a / P, (1 - phi) * b / P + phi, 1.0])
        x = np.interp(u, fs, xs)
    return np.minimum(np.floor(x).astype(np.int64), int(P) - 1)


def raeumzeiten(seed, C, r, art, n):
    """Räumzeitfolgen je Rutsche (Strom 3, Nummer c). Länge hängt nur von (r, T) ab."""
    laenge = int(n) + 200                       # eine Rutsche bedient höchstens alle n Pakete
    out = []
    for c in range(C):
        rng = strom(seed, 3, c)
        if art == "geo":
            out.append(rng.geometric(1.0 / r, size=laenge).astype(np.int64).tolist())
        elif art == "det":
            out.append([int(r)] * laenge)
        else:
            raise ValueError(art)
    return out


def eingaben(seed, *, T, N=None, lam=None, P=None, profil=None, assign, w, r=24, art="geo", C=12, saturiert=False):
    """Alle Zufallseingaben eines Laufs. N fest (mit P, profil) oder offen (lam, Horizont T)."""
    if saturiert:
        n_ziel = T + 20
        arr = []
    elif N is not None:
        u = np.sort(strom(seed, 1).random(N))
        arr = ankunft_quantil(u, P, profil).tolist()
        n_ziel = N
    else:
        n_pk = int(strom(seed, 5).poisson(lam * T))
        u = np.sort(strom(seed, 1).random(n_pk))
        arr = ankunft_quantil(u, T, None).tolist()
        n_ziel = n_pk
    uz = strom(seed, 2).random(n_ziel)
    zd = np.searchsorted(np.cumsum(w), uz * np.sum(w), side="right")
    zd = np.minimum(zd, len(w) - 1)
    chute = np.asarray(assign)[zd].tolist()
    return {"arr": arr, "chute": chute, "svc": raeumzeiten(seed, C, r, art, n_ziel), "zd": zd.tolist()}


def lauf(E, par, Tend, warm=0, bis_leer=False, kappe=None, saturiert=False, start_voll=False):
    """Ein Lauf. Ticks 0..Tend-1 (bei bis_leer bis zur Leerung, höchstens kappe). Gibt Zeitstempel je Paket zurück."""
    L, C, k, g, q = par["L"], par["C"], par["k"], par["g"], par["q"]
    cpos, spos = par["cpos"], par["spos"]
    arr, pchute, svc = E["arr"], E["chute"], E["svc"]
    Nn = len(pchute) if saturiert else len(arr)
    nreal = Nn
    # Platz für Vorlast-Pakete (Start mit vollem Ring)
    extra = (L + C * q) if start_voll else 0
    chute_of = list(pchute[:Nn]) + [0] * extra
    ind = [-1] * (Nn + extra)
    disc = [-1] * (Nn + extra)
    loaded = [-1] * (Nn + extra)
    miss = [0] * (Nn + extra)
    statn = [-1] * (Nn + extra)
    ring = [-1] * L
    n = [0] * C
    si = [0] * C
    cq = [deque() for _ in range(C)]
    ev = []
    queue = deque()
    ai = 0
    nxt = 0                      # nächstes Paket im gesättigten Modus
    last = [-10 ** 9] * k
    insys = 0
    summe_n = 0
    in_ring = 0
    t = 0
    zaehl_fenster = 0
    if start_voll:
        idx = Nn
        for c in range(C):
            for _ in range(q):
                chute_of[idx] = c
                cq[c].append(idx)
                idx += 1
            n[c] = q
            d = svc[c][si[c]]
            si[c] += 1
            heapq.heappush(ev, (d, c))
        for j in range(L):
            chute_of[idx] = j % C
            ring[j] = idx
            idx += 1
            in_ring += 1
    if kappe is None:
        kappe = Tend
    ende_grenze = kappe if bis_leer else Tend
    cposl = list(enumerate(cpos))
    sposl = list(enumerate(spos))
    hpush, hpop = heapq.heappush, heapq.heappop
    while t < ende_grenze:
        # Sprung bei Leerlauf
        if in_ring == 0 and not queue and not (saturiert):
            nxt_t = ende_grenze
            if ai < Nn and arr[ai] < nxt_t:
                nxt_t = arr[ai]
            if ev and ev[0][0] < nxt_t:
                nxt_t = ev[0][0]
            if nxt_t > t:
                summe_n += insys * (nxt_t - t)
                t = nxt_t
                if t >= ende_grenze:
                    break
        # 2 Räumungen enden
        while ev and ev[0][0] == t:
            _, c = hpop(ev)
            x = cq[c].popleft()
            loaded[x] = t
            n[c] -= 1
            if x < nreal:
                insys -= 1
            if warm <= t < Tend:
                zaehl_fenster += 1
            if n[c] > 0:
                d = svc[c][si[c]]
                si[c] += 1
                hpush(ev, (t + d, c))
        # 3 Ankünfte
        while ai < Nn and (not saturiert) and arr[ai] == t:
            queue.append(ai)
            ai += 1
            insys += 1
        # 4 Rutschen
        for c, pc in cposl:
            j = (pc - t) % L
            x = ring[j]
            if x >= 0 and chute_of[x] == c:
                if n[c] < q:
                    ring[j] = -1
                    in_ring -= 1
                    disc[x] = t
                    cq[c].append(x)
                    n[c] += 1
                    if n[c] == 1:
                        d = svc[c][si[c]]
                        si[c] += 1
                        hpush(ev, (t + d, c))
                else:
                    miss[x] += 1
        # 5 Stellen
        for s, ps in sposl:
            if t - last[s] >= g:
                j = (ps - t) % L
                if ring[j] < 0:
                    if saturiert:
                        if nxt >= Nn:
                            continue
                        x = nxt
                        nxt += 1
                        insys += 1
                    elif queue:
                        x = queue.popleft()
                    else:
                        continue
                    ring[j] = x
                    in_ring += 1
                    ind[x] = t
                    statn[x] = s
                    last[s] = t
        summe_n += insys
        t += 1
        if bis_leer and in_ring == 0 and not queue and not ev and ai >= Nn:
            break
    leer = (in_ring == 0 and not queue and not ev and ai >= Nn) if not saturiert else False
    return {"ind": ind[:nreal], "disc": disc[:nreal], "loaded": loaded[:nreal], "miss": miss[:nreal],
            "stat": statn[:nreal], "arr": list(arr[:nreal]) if not saturiert else None,
            "fenster": zaehl_fenster, "summe_n": summe_n, "t_ende": t, "leer": leer,
            "in_ring": in_ring, "queue": len(queue), "n_rutsche": list(n), "insys": insys,
            "loaded_dummy": loaded[nreal:], "chute_of": chute_of[:nreal]}


def std_par(k=4, g=4, q=2, L=60, C=12):
    cpos, spos = orte(L, C, k)
    return {"L": L, "C": C, "k": k, "g": g, "q": q, "cpos": cpos, "spos": spos}


def kennzahlen_offen(res, warm, T, tail=2000):
    """Durchsatz im Messfenster und Rezirkulationsanteil der im Fenster eingegebenen Pakete."""
    ind = np.asarray(res["ind"])
    miss = np.asarray(res["miss"])
    X = res["fenster"] / float(T - warm)
    sel = (ind >= warm) & (ind <= T - tail)
    f = float((miss[sel] > 0).mean()) if sel.any() else float("nan")
    m = float(miss[sel].mean()) if sel.any() else float("nan")
    return X, f, m


def verspaetung(res, D, N):
    """Anteil der N Pakete, die bis einschließlich Tick D nicht fertig verladen sind."""
    ld = np.asarray(res["loaded"])
    ok = (ld >= 0) & (ld <= D)
    return 1.0 - float(ok.sum()) / N
