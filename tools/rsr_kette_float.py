"""Exakte Kette des kleinsten Falls in Gleitkomma mit scipy (dünn besetzt) für Ringe bis L = 10 (bis rund 10^5 Zustände und mehr).

Dieselben Tick-Regeln wie `rsr_kette.uebergaenge` (dort in KERN.md beschrieben); die stationäre Verteilung löst `scipy.sparse.linalg.spsolve` (Zeile 0 der Gleichung
durch die Normierung ersetzt). Rückgabe: Durchsatz X (Räumungen je Tick), Entnahmen je Tick, Zahl der Zustände, größter Rest der Stationärgleichung.

Aufruf: <test-python> tools/rsr_kette_float.py L q r p0   (cpos = [2, 2 + L // 2], spos = [0], Zielanteile [p0, 1 − p0])."""

import pathlib
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import rsr_kette as K  # noqa: E402


def kette_scipy(L, cpos, spos, q, pc, anteile):
    zust, kanten, e_raum, e_take = K.uebergaenge(L, cpos, spos, q, float(pc), [float(a) for a in anteile], None)
    nz = len(zust)
    von = np.fromiter((k[0] for k in kanten), dtype=np.int64, count=len(kanten))
    nach = np.fromiter((k[1] for k in kanten), dtype=np.int64, count=len(kanten))
    p = np.fromiter((k[2] for k in kanten), dtype=np.float64, count=len(kanten))
    P = sp.csr_matrix((p, (von, nach)), shape=(nz, nz))                    # doppelte Einträge werden addiert
    if nz <= 30000:
        A = (P.T - sp.identity(nz, format="csr")).tolil()
        A[0, :] = np.ones(nz)
        b = np.zeros(nz)
        b[0] = 1.0
        pi = sla.spsolve(A.tocsc(), b)
    else:                                                                  # große Ketten: Potenzverfahren mit der trägen Kette (P + I) / 2, Abbruch bei Stillstand
        PT = P.T.tocsr()
        pi = np.full(nz, 1.0 / nz)
        er, alt_x = np.array(e_raum), -1.0
        for it in range(1, 400001):
            pi = 0.5 * (pi + PT @ pi)
            if it % 500 == 0:
                pi /= pi.sum()
                x = float(pi @ er)
                if abs(x - alt_x) < 1e-15 and float(np.abs(PT @ pi - pi).max()) < 1e-15:
                    break
                alt_x = x
        pi /= pi.sum()
    rest = float(np.abs(P.T @ pi - pi).max())
    return float(pi @ np.array(e_raum)), float(pi @ np.array(e_take)), nz, rest


if __name__ == "__main__":
    L, q, r, p0 = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    t = time.time()
    res = kette_scipy(L, [2, 2 + L // 2], [0], q, 1.0 / r, [p0, 1.0 - p0])
    print(res, "%.1f s" % (time.time() - t))
