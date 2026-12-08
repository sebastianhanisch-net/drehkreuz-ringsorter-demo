"""Vorgänger: Ring ohne Rutschenbegrenzung (q = unendlich). Eigene Umsetzung ohne den Ring-Zeitschritt des Simulators:
Tray-Freigabezeit je Tray statt Ringliste, Räumung je Rutsche durch Lindley-Rekursion. Gleiche Eingaben (Ankünfte,
Rutschen, Räumzeitfolgen). Ergebnis: Zeitpunkt der Verladung je Paket."""


def v0_lauf(E, par):
    L, k, g = par["L"], par["k"], par["g"]
    cpos, spos = par["cpos"], par["spos"]
    arr, pchute, svc = E["arr"], E["chute"], E["svc"]
    N = len(arr)
    frei_bis = [-1] * L          # Tray j ist belegt bis einschließlich diesem Tick
    letzte = [-10 ** 9] * k
    disc = [0] * N
    p = 0
    t = 0
    while p < N:
        if arr[p] > t:
            t = arr[p]
        for s in range(k):
            if p >= N or arr[p] > t:
                break
            if t - letzte[s] >= g:
                j = (spos[s] - t) % L
                if frei_bis[j] < t:
                    c = pchute[p]
                    d = (cpos[c] - spos[s]) % L
                    disc[p] = t + d
                    frei_bis[j] = t + d
                    letzte[s] = t
                    p += 1
        t += 1
    loaded = [0] * N
    je_rutsche = {}
    for i in range(N):
        je_rutsche.setdefault(pchute[i], []).append(i)
    for c, lst in je_rutsche.items():
        lst.sort(key=lambda i: disc[i])
        frei = 0
        for n, i in enumerate(lst):
            start = disc[i] if disc[i] > frei else frei
            frei = start + svc[c][n]
            loaded[i] = frei
    return loaded
