"""Protokollprüfer: prüft einen Lauf nur aus den Zeitstempeln je Paket (Eingabe, Entnahme, Verladung, Verpasser, Stelle), den Zählern am Laufende und den Eingaben
(Ankünfte, Zielrutschen, Räumzeitfolgen). Er benutzt weder den Simulator noch dessen Hilfsmodule. Jeder Fund nennt die Art der Prüfung, damit ein Test je Art
nachweist, dass die Prüfung eine passende Verfälschung findet (tests/test_pruefer.py).

Gilt für Läufe ohne vollen Start (die Vorlast-Pakete haben keine Zeitstempel). Modellannahmen, keine Branchendaten."""

from bisect import bisect_left, bisect_right

ARTEN = ("ZEIT", "BILANZ", "ORT", "TRAY", "BELEGUNG", "VERPASSER", "RAEUMZEIT", "STELLE", "REIHENFOLGE", "ARBEIT", "LITTLE")
UNENDLICH_ZEIT = 10 ** 12


def pruefe(E: dict, par: dict, res: dict, hoechstens: int = 8) -> list:
    """Gibt die Funde als Liste von (Art, Text) zurück; leer heißt: nichts gefunden."""
    L, C, k, g, q = par["L"], par["C"], par["k"], par["g"], par["q"]
    cpos, spos = par["cpos"], par["spos"]
    arr, pchute, svc = E["arr"], E["chute"], E["svc"]
    ind, disc, loaded, miss, stat = res["ind"], res["disc"], res["loaded"], res["miss"], res["stat"]
    Tend = res["t_ende"]
    N = len(ind)
    fund: list = []

    def melde(art, text):
        if len(fund) < hoechstens:
            fund.append((art, text))

    # 1 Reihenfolge der Zeitstempel und Bilanz (Pakete, die nach Laufende ankommen, gibt es nicht)
    n_arr = n_load = n_queue = n_ring = n_chute = 0
    for i in range(N):
        if arr[i] < Tend:
            n_arr += 1
            if ind[i] < 0:
                n_queue += 1
            elif disc[i] < 0:
                n_ring += 1
            elif loaded[i] < 0:
                n_chute += 1
            else:
                n_load += 1
        elif ind[i] >= 0 or disc[i] >= 0 or loaded[i] >= 0 or miss[i]:
            melde("ZEIT", "Paket %d vor seiner Ankunft bewegt" % i)
        if 0 <= ind[i] < arr[i]:
            melde("ZEIT", "Paket %d vor Ankunft eingegeben" % i)
        if disc[i] >= 0 and not disc[i] > ind[i] >= 0:
            melde("ZEIT", "Paket %d: Entnahme nicht nach Eingabe" % i)
        if loaded[i] >= 0 and not loaded[i] > disc[i] >= 0:
            melde("ZEIT", "Paket %d: Verladung nicht nach Entnahme" % i)
    if n_arr != n_load + n_queue + n_ring + n_chute:
        melde("BILANZ", "Bilanz der Pakete")
    if n_queue != res["queue"]:
        melde("BILANZ", "Schlange: Zeitstempel %d, Zähler %d" % (n_queue, res["queue"]))
    if n_ring != res["in_ring"]:
        melde("BILANZ", "Ring: Zeitstempel %d, Zähler %d" % (n_ring, res["in_ring"]))
    if n_chute != sum(res["n_rutsche"]):
        melde("BILANZ", "Rutschen: Zeitstempel %d, Zähler %d" % (n_chute, sum(res["n_rutsche"])))
    # 2 Ortsarithmetik der Runden: Entnahme = Eingabe + Abstand zur Rutsche + L · Verpasser
    for i in range(N):
        if ind[i] < 0:
            continue
        dist = (cpos[pchute[i]] - spos[stat[i]]) % L
        if dist == 0:
            melde("ORT", "Paket %d: Stelle und Rutsche am selben Ort" % i)
            continue
        if disc[i] >= 0:
            if disc[i] - ind[i] != dist + L * miss[i]:
                melde("ORT", "Paket %d: Entnahme nach %d Ticks, erwartet %d bei %d Verpassern" % (i, disc[i] - ind[i], dist + L * miss[i], miss[i]))
        else:
            erw = 0 if ind[i] + dist > Tend - 1 else (Tend - 1 - ind[i] - dist) // L + 1
            if miss[i] != erw:
                melde("ORT", "Paket %d im Ring: %d Verpasser, erwartet %d" % (i, miss[i], erw))
    # 3 Tray-Belegung ohne Überlappung
    tray: dict = {}
    for i in range(N):
        if ind[i] >= 0:
            tray.setdefault((spos[stat[i]] - ind[i]) % L, []).append((ind[i], disc[i] if disc[i] >= 0 else UNENDLICH_ZEIT, i))
    tray_start, tray_iv = {}, {}
    for j, lst in tray.items():
        lst.sort()
        for a, b in zip(lst, lst[1:]):
            if not b[0] > a[1]:
                melde("TRAY", "Tray %d doppelt belegt: Pakete %d und %d" % (j, a[2], b[2]))
        tray_iv[j] = lst
        tray_start[j] = [x[0] for x in lst]
    # 4 Rutschenbelegung, Räumzeit aus dem Strom, Verpasser nur bei voller Rutsche
    for c in range(C):
        pk = sorted((i for i in range(N) if disc[i] >= 0 and pchute[i] == c), key=lambda i: disc[i])
        dl = [disc[i] for i in pk]
        ll = sorted(loaded[i] for i in pk if loaded[i] >= 0)
        if len(set(dl)) != len(dl):
            melde("BELEGUNG", "Rutsche %d: zwei Entnahmen im selben Tick" % c)
        for idx, i in enumerate(pk):
            t = disc[i]
            vorher = bisect_left(dl, t) - bisect_right(ll, t)          # Entnahmen vor t minus Verladungen bis einschließlich t
            if not 0 <= vorher < q:
                melde("BELEGUNG", "Rutsche %d Tick %d: Belegung vor der Entnahme %d bei q = %d" % (c, t, vorher, q))
            start = t if idx == 0 else max(t, loaded[pk[idx - 1]] if loaded[pk[idx - 1]] >= 0 else UNENDLICH_ZEIT)
            if loaded[i] >= 0:
                if loaded[i] != start + svc[c][idx]:
                    melde("RAEUMZEIT", "Rutsche %d Paket %d: Räumzeit %d, Strom %d" % (c, i, loaded[i] - start, svc[c][idx]))
            elif start < UNENDLICH_ZEIT and start + svc[c][idx] < Tend:
                melde("RAEUMZEIT", "Rutsche %d Paket %d: müsste vor Laufende verladen sein" % (c, i))
        for i in range(N):
            if pchute[i] == c and ind[i] >= 0 and miss[i] > 0:
                dist = (cpos[c] - spos[stat[i]]) % L
                for jj in range(miss[i]):
                    t = ind[i] + dist + L * jj
                    vorher = bisect_left(dl, t) - bisect_right(ll, t)
                    if vorher != q:
                        melde("VERPASSER", "Verpasser Paket %d Tick %d bei Belegung %d (q = %d)" % (i, t, vorher, q))
    # 5 Stellen: Mindestabstand, FIFO-Reihenfolge der Eingaben
    ins = [i for i in range(N) if ind[i] >= 0]
    if ins != list(range(len(ins))):
        melde("REIHENFOLGE", "Eingaben nicht als Anfangsstück der Ankunftsfolge")
    for a, b in zip(ins, ins[1:]):
        if ind[b] < ind[a]:
            melde("REIHENFOLGE", "Eingabe nicht in Ankunftsfolge")
            break
    ind_s = [sorted(ind[i] for i in ins if stat[i] == s) for s in range(k)]
    for s in range(k):
        for a, b in zip(ind_s[s], ind_s[s][1:]):
            if b - a < g:
                melde("STELLE", "Stelle %d: Abstand %d < g" % (s, b - a))
    # 6 Arbeitsvollständigkeit: wo der Tray frei ist, der Abstand erfüllt und die Schlange nicht leer, wird eingegeben
    ind_alle = sorted(ind[i] for i in ins)
    arr_sorted = sorted(arr)
    last, zeiger = [-10 ** 9] * k, [0] * k
    for t in range(Tend):
        angekommen = bisect_right(arr_sorted, t)
        eingegeben = bisect_left(ind_alle, t)
        for s in range(k):
            if zeiger[s] < len(ind_s[s]) and ind_s[s][zeiger[s]] == t:
                last[s] = t
                zeiger[s] += 1
                eingegeben += 1
                continue
            if t - last[s] >= g and angekommen > eingegeben:
                j = (spos[s] - t) % L
                lst = tray_iv.get(j)
                frei = True
                if lst:
                    p = bisect_right(tray_start[j], t) - 1
                    if p >= 0 and lst[p][1] >= t:
                        frei = False
                if frei:
                    melde("ARBEIT", "Stelle %d Tick %d: Tray frei, Schlange nicht leer, trotzdem keine Eingabe" % (s, t))
                    break
        if len(fund) >= hoechstens:
            break
    # 7 Little-Identität in ganzen Zahlen (nur für Läufe, die leer enden): Summe der Verweildauern = Summe der Zahl im System je Tick
    if res.get("leer"):
        s = sum(loaded[i] - arr[i] for i in range(N))
        if s != res["summe_n"]:
            melde("LITTLE", "Summe der Verweildauern %d, Summe der Zahl im System %d" % (s, res["summe_n"]))
    return fund
