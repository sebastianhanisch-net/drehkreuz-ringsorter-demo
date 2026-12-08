"""Kern: Ring-Simulator des Paket-Hubs auf `Takt` und `Plaetze` (kopiert aus dem Kern des Containerterminals, Prüfsummentest in tests/test_kern_kopie.py).

Ein Ring mit L Plätzen dreht je Tick um einen Platz; Eingabestellen geben Pakete aus einer gemeinsamen FIFO-Schlange auf freie Plätze, Rutschen (Kapazität q,
ein Räumer, Räumzeit aus einer Folge) nehmen Pakete ihres Ziels, solange sie nicht voll sind; ein Paket, das eine volle Rutsche passiert, fährt eine Runde weiter
(Verpasser). Ablauf je Tick: Ring dreht (Uhr), fällige Räumungen enden, Ankünfte stellen sich an, Rutschen c = 0 … C−1 (Entnahme oder Verpasser), Stellen in
Indexreihenfolge; danach beginnen Räumungen. Beschreibung ohne Code: KERN.md. Modellannahmen, keine Branchendaten.

Der Platz eines Pakets wird nicht verschoben: Tray j steht im Tick t am Ort (j + t) mod L, also steht am Ort p im Tick t der Tray (p − t) mod L."""

from collections import deque

from rsr_takt import Plaetze, Takt

KL_RING, KL_RAEUMER, KL_ANKUNFT = 0, 1, 2     # Geräteklassen in der Reihenfolge des Takts: Ring vor Räumern vor Ankünften


class _Lauf:
    def __init__(self, E, par, Tend, warm, bis_leer, kappe, saturiert, start_voll, zaehle):
        self.L, self.C, self.k, self.g, self.q = par["L"], par["C"], par["k"], par["g"], par["q"]
        self.cpos, self.spos = par["cpos"], par["spos"]
        self.arr, pchute, self.svc = E["arr"], E["chute"], E["svc"]
        self.Tend, self.warm = Tend, warm
        self.grenze = (Tend if kappe is None else kappe) if bis_leer else Tend
        self.bis_leer, self.saturiert, self.zaehle = bis_leer, saturiert, zaehle
        if start_voll and self.q >= 10 ** 6:
            raise ValueError("Start mit vollem Ring braucht eine endliche Rutschenkapazität")
        if zaehle and start_voll:
            raise ValueError("Zählung nicht mit vollem Start")
        self.Nn = len(pchute) if saturiert else len(self.arr)
        Nn, C, L, q = self.Nn, self.C, self.L, self.q
        extra = (L + C * q) if start_voll else 0
        self.chute_of = list(pchute[:Nn]) + [0] * extra
        total = Nn + extra
        self.ind, self.disc, self.loaded, self.miss, self.stat = [-1] * total, [-1] * total, [-1] * total, [0] * total, [-1] * total
        self.takt = Takt()
        self.plaetze = [Plaetze(self.takt, q) for _ in range(C)]
        self.ring = [-1] * L
        self.n = [0] * C                       # Belegung je Rutsche (einschließlich des Pakets in Bedienung)
        self.si = [0] * C                      # Zahl der gezogenen Räumzeiten je Rutsche
        self.cq = [deque() for _ in range(C)]
        self.busy = [False] * C
        self.queue = deque()
        self.last = [-10 ** 9] * self.k
        self.nxt = 0                           # nächstes Paket im gesättigten Lauf
        self.ai = 0                            # verarbeitete Ankünfte
        self.insys = self.summe_n = self.in_ring = self.fenster = 0
        self.stopp = False
        self.t_ende = 0
        self.snap = None
        self.erledigt = False
        # Zähler für die Wartemessung (nur mit zaehle): Rutschen-Ticks belegt / frei mit Paket im Ring / frei ohne Paket
        self.cnt = [0] * C
        self.idle_seit = [0] * C
        self.z_bel = self.z_mit = self.z_ohne = self.ring_summe = self.queue_summe = self.wait_summe = self.wait_n = 0
        if start_voll:
            idx = Nn
            for c in range(C):
                for _ in range(q):
                    self.chute_of[idx] = c
                    self.cq[c].append(idx)
                    self.plaetze[c].belegen()
                    idx += 1
                self.n[c] = q
            for j in range(L):
                self.chute_of[idx] = j % C
                self.ring[j] = idx
                idx += 1
                self.in_ring += 1

    # ---------------------------------------------------------------- Prozesse
    def _ring(self):
        """Die Uhr des Rings: ein Gerät mit Dauer 1; nach einer Leerung (`stopp`) endet der Prozess beim nächsten Wecken."""
        t = 0
        while t < self.grenze - 1:
            yield self.takt.nach(1, KL_RING, 0)
            t += 1
            if self.stopp:
                return

    def _ankuenfte(self):
        vorher = 0
        for i, a in enumerate(self.arr):
            if a >= self.grenze:
                return
            yield self.takt.nach(a - vorher, KL_ANKUNFT, 0)
            vorher = a
            self.queue.append(i)
            self.insys += 1
            self.ai += 1

    def _raeumer(self, c, ereignis):
        yield ereignis
        x = self.cq[c].popleft()
        t = self.takt.jetzt
        self.plaetze[c].raeumen()
        self.busy[c] = False
        self.n[c] -= 1
        if t < self.grenze:
            self.loaded[x] = t
            if x < self.Nn:
                self.insys -= 1
            if self.warm <= t < self.Tend:
                self.fenster += 1
            if self.n[c] == 0:
                self.idle_seit[c] = t

    # ---------------------------------------------------------------- Modellschnittstelle des Takts
    def sofortige_uebergaenge(self):
        if self.erledigt:
            return False
        self.erledigt = True
        t = self.takt.jetzt
        if t >= self.grenze or self.stopp:
            return False
        L, chute_of, ring, window = self.L, self.chute_of, self.ring, self.warm <= t < self.Tend
        for c in range(self.C):                                        # 4 Rutschen
            j = (self.cpos[c] - t) % L
            x = ring[j]
            if x >= 0 and chute_of[x] == c:
                if self.plaetze[c].frei > 0:
                    ring[j] = -1
                    self.in_ring -= 1
                    self.disc[x] = t
                    self.plaetze[c].belegen()
                    self.cq[c].append(x)
                    if self.zaehle:
                        self.cnt[c] -= 1
                        if self.n[c] == 0 and window:
                            self.wait_summe += t - self.idle_seit[c]
                            self.wait_n += 1
                    self.n[c] += 1
                else:
                    self.miss[x] += 1
        for s in range(self.k):                                        # 5 Stellen
            if t - self.last[s] >= self.g:
                j = (self.spos[s] - t) % L
                if ring[j] < 0:
                    if self.saturiert:
                        if self.nxt >= self.Nn:
                            continue
                        x = self.nxt
                        self.nxt += 1
                        self.insys += 1
                    elif self.queue:
                        x = self.queue.popleft()
                    else:
                        continue
                    ring[j] = x
                    self.in_ring += 1
                    self.ind[x] = t
                    self.stat[x] = s
                    self.last[s] = t
                    if self.zaehle:
                        self.cnt[chute_of[x]] += 1
        if self.zaehle and window:
            for c in range(self.C):
                if self.n[c] > 0:
                    self.z_bel += 1
                elif self.cnt[c] > 0:
                    self.z_mit += 1
                else:
                    self.z_ohne += 1
            self.ring_summe += self.in_ring
            self.queue_summe += len(self.queue)
        return True

    def _leer(self):
        return self.in_ring == 0 and not self.queue and not any(self.busy) and self.ai >= self.Nn and not self.saturiert

    def beginne(self):
        t = self.takt.jetzt
        if t >= self.grenze or self.stopp:
            return False
        getan = False
        for c in range(self.C):
            if self.cq[c] and not self.busy[c]:
                d = self.svc[c][self.si[c]]
                self.si[c] += 1
                self.busy[c] = True
                self.takt.starte(self._raeumer(c, self.takt.nach(d, KL_RAEUMER, c)))
                getan = True
        if self.bis_leer and self._leer():
            self.stopp = True
            return getan
        return getan

    def zeitpunkt_erledigt(self):
        self.erledigt = False
        t = self.takt.jetzt
        if t >= self.grenze or self.snap is not None:
            return
        self.summe_n += self.insys
        if self.stopp or t == self.grenze - 1:
            self.t_ende = t + 1
            self.snap = {"in_ring": self.in_ring, "queue": len(self.queue), "n_rutsche": list(self.n), "insys": self.insys,
                         "leer": (not self.saturiert) and self.in_ring == 0 and not self.queue and not any(self.busy) and self.ai >= self.Nn}


def lauf(E: dict, par: dict, Tend: int, warm: int = 0, bis_leer: bool = False, kappe=None, saturiert: bool = False, start_voll: bool = False, zaehle: bool = False) -> dict:
    """Ein Lauf über die Ticks 0 … Tend−1 (bei `bis_leer` bis zur Leerung, höchstens bis `kappe`).

    E: {"arr": Ankunftstick je Paket (aufsteigend), "chute": Zielrutsche je Paket, "svc": Räumzeitfolgen je Rutsche (svc[c][n] ≥ 1, ganze Zahl)}.
    par: {"L", "C", "k", "g", "q", "cpos", "spos"}. Gesättigt: keine Ankunftszeiten, die Stellen nehmen die Pakete der Reihe nach, sobald ein Platz frei ist.
    Start voll: alle Plätze des Rings und alle Plätze der Rutschen belegt (Vorlast-Pakete mit Nummern ab N, nicht in den Listen je Paket).
    Rückgabe: Zeitstempel je Paket (ind Eingabe, disc Entnahme, loaded Verladung, miss Verpasser, stat Stelle; −1 = nie), Zähler und, mit `zaehle`, `z`."""
    m = _Lauf(E, par, Tend, warm, bis_leer, kappe, saturiert, start_voll, zaehle)
    if Tend <= 0:
        raise ValueError("Tend muss positiv sein")
    m.takt.starte(m._ring())
    m.takt.starte(m._ankuenfte())
    m.takt.laufe(m)
    nreal = m.Nn
    s = m.snap
    return {"ind": m.ind[:nreal], "disc": m.disc[:nreal], "loaded": m.loaded[:nreal], "miss": m.miss[:nreal], "stat": m.stat[:nreal],
            "arr": None if saturiert else list(m.arr[:nreal]), "fenster": m.fenster, "summe_n": m.summe_n, "t_ende": m.t_ende, "leer": s["leer"],
            "in_ring": s["in_ring"], "queue": s["queue"], "n_rutsche": s["n_rutsche"], "insys": s["insys"], "loaded_dummy": m.loaded[nreal:],
            "chute_of": m.chute_of[:nreal],
            "z": (m.z_bel, m.z_mit, m.z_ohne, m.ring_summe, m.queue_summe, m.wait_summe, m.wait_n) if zaehle else None}
