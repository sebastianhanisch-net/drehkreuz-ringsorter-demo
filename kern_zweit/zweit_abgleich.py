import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import zweit_kern as zk  # noqa: E402

PFAD = os.path.join(os.path.dirname(HIER), "kern_abgleich_konfigs.json")


def main():
    with open(PFAD, encoding="utf-8") as f:
        konfigs = json.load(f)["konfigurationen"]
    aus = []
    for cfg in konfigs:
        E = zk.eingaben(cfg)
        R = zk.lauf(cfg, E)
        T, warm, r = cfg["T"], cfg["warm"], cfg["r"]
        X = R["fenster"] / (T - warm)
        # Rezirkulationsanteil: Tail ist in KERN.md nicht festgelegt -> hier Tail = 0 (Fenster [warm, T))
        auf = [i for i in range(E["N"]) if warm <= R["ind"][i] < T]
        f_rez = (sum(1 for i in auf if R["miss"][i] >= 1) / len(auf)) if auf else None
        eintrag = {
            "id": cfg["id"],
            "cpos": E["cpos"],
            "spos": E["spos"],
            "zuordnung": E["zuo"],
            "X": X,
            "pct_nenn": 100.0 * X / (12 / r),
            "f_rezirkulation_tail0": f_rez,
            "fenster": R["fenster"],
            "summe_n": R["summe_n"],
            "t_ende": R["t_ende"],
            "in_ring": R["in_ring"],
            "queue": R["queue"],
            "n_rutsche": R["n_rutsche"],
            "insys": R["insys"],
            "leer": R["leer"],
            "N": E["N"],
            "hash_eingaben": zk.sha(zk.hash_ein(E)),
            "hash_ergebnis": zk.sha(zk.text_erg(R)),
        }
        if cfg.get("kurz"):
            eintrag.update({"arr": E["arr"], "ziel": E["ziel"], "ind": R["ind"], "disc": R["disc"],
                            "loaded": R["loaded"], "miss": R["miss"], "stat": R["stat"]})
        aus.append(eintrag)
    with open(os.path.join(HIER, "zweit_ergebnis.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"beschreibung": "Zweitumsetzung aus KERN.md, blind", "konfigurationen": aus}, f, indent=1)
    print(len(aus), "Konfigurationen")
    print(sum(e["leer"] for e in aus), "leer; bis_leer nicht leer:",
          [c["id"] for c, e in zip(konfigs, aus) if c["modus"] == "bis_leer" and not e["leer"]])


main()
