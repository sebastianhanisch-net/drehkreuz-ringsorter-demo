"""Plotly-Abbildungen der App. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben; Prozentwerte stehen immer als
„Prozent der Nennkapazität 12/r“, Wartemessungen als Anteile der Rutschen-Ticks."""

import plotly.graph_objects as go

import rsr_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_kurve(lasten, x_pct, plateau, schranke=None, live=None, ytitel="Durchsatz (% der Nennkapazität 12/r)"):
    """Durchsatz über die Last: vorgerechnete Kurve (Linie), Plateau (waagerecht, gestrichelt), Schranke „Ring voll“ (grau, nur geometrisch) und optional die Live-Punkte {Last: (Mittel, SE)}."""
    fig = go.Figure()
    if x_pct:
        fig.add_trace(go.Scatter(x=list(lasten), y=list(x_pct), mode="lines+markers", name="vorgerechnet", line=dict(color=C.COLOR_GEO, width=3),
                                 hovertemplate="Last %{x:.2f}: %{y:.1f} %<extra>vorgerechnet</extra>"))
    if plateau is not None:
        fig.add_hline(y=plateau, line_dash="dash", line_color=C.COLOR_Q[4], annotation_text="Plateau %s %%" % ("%.1f" % plateau).replace(".", ","), annotation_position="bottom right")
    if schranke is not None:
        fig.add_hline(y=schranke, line_dash="dot", line_color=C.COLOR_SCHRANKE, annotation_text="Schranke „Ring voll“ %s %%" % ("%.1f" % schranke).replace(".", ","), annotation_position="top left")
    if live:
        ks = sorted(live)
        fig.add_trace(go.Scatter(x=ks, y=[live[k][0] for k in ks], mode="markers", name="live", marker=dict(color=C.COLOR_DET, size=10, symbol="diamond"),
                                 error_y=dict(type="data", array=[live[k][1] for k in ks], visible=True),
                                 hovertemplate="Last %{x:.2f}: %{y:.1f} %<extra>live</extra>"))
    fig.update_xaxes(title_text="Last ρ (Zufluss in Nennkapazität der heißesten Rutsche)")
    fig.update_yaxes(title_text=ytitel, rangemode="tozero")
    return _base(fig)


def build_f(lasten, f):
    """Rezirkulationsanteil f (Anteil der Pakete mit mindestens einem Verpasser) über die Last."""
    fig = go.Figure(go.Scatter(x=list(lasten), y=list(f), mode="lines+markers", line=dict(color=C.COLOR_DET, width=3), hovertemplate="Last %{x:.2f}: f = %{y:.2f}<extra></extra>"))
    fig.update_xaxes(title_text="Last ρ")
    fig.update_yaxes(title_text="Rezirkulationsanteil f", rangemode="tozero")
    return _base(fig, 260)


def build_plateau_l(daten, schranken=None):
    """Plateau über L für mehrere q: daten = {q: {L: (Mittel, SE)}} (Prozent der Nennkapazität)."""
    fig = go.Figure()
    for q, je_l in daten.items():
        ls = sorted(je_l)
        fig.add_trace(go.Scatter(x=ls, y=[je_l[L][0] for L in ls], mode="lines+markers", name="q = %s" % q, line=dict(color=C.COLOR_Q.get(q), width=3),
                                 error_y=dict(type="data", array=[je_l[L][1] for L in ls], visible=True), hovertemplate="L = %{x}: %{y:.1f} %<extra>q = " + str(q) + "</extra>"))
        if schranken and q in schranken:
            fig.add_hline(y=schranken[q], line_dash="dot", line_color=C.COLOR_Q.get(q), opacity=0.5)
    fig.update_xaxes(title_text="Ringplätze L", type="log", tickvals=sorted({L for je_l in daten.values() for L in je_l}))
    fig.update_yaxes(title_text="Plateau (% der Nennkapazität 12/r)")
    return _base(fig)


def build_plateau_r(geo, konstant, absolut=False):
    """Plateau über die mittlere Räumzeit r bei einem q: geo, konstant = {r: (Plateau, SE, absolut)}; absolut=True zeigt Räumungen je Tick statt Prozent."""
    fig = go.Figure()
    for name, d, farbe in (("geometrisch", geo, C.COLOR_GEO), ("konstant", konstant, C.COLOR_DET)):
        rs = sorted(d)
        idx = 2 if absolut else 0
        fig.add_trace(go.Scatter(x=rs, y=[d[r][idx] for r in rs], mode="lines+markers", name=name, line=dict(color=farbe, width=3), hovertemplate="r = %{x}: %{y:.3g}<extra>" + name + "</extra>"))
    fig.update_xaxes(title_text="Mittlere Räumzeit r (Ticks)")
    fig.update_yaxes(title_text="Durchsatz (Räumungen je Tick)" if absolut else "Plateau (% der Nennkapazität 12/r)", rangemode="tozero")
    return _base(fig, 300)


def build_warten(einstellungen):
    """Gestapelte Anteile der Rutschen-Ticks je (L, q): belegt, frei mit Paket im Ring, frei ohne Paket im Ring. einstellungen = Liste von Einträgen aus warten.json."""
    namen = ["L = %d, q = %d" % (e["L"], e["q"]) for e in einstellungen]
    fig = go.Figure()
    for schluessel, name, farbe in (("belegt", "belegt", C.COLOR_BELEGT), ("frei_mit", "frei, Paket im Ring", C.COLOR_MIT), ("frei_ohne", "frei, kein Paket im Ring", C.COLOR_OHNE)):
        fig.add_trace(go.Bar(x=namen, y=[e[schluessel] for e in einstellungen], name=name, marker_color=farbe, hovertemplate="%{x}: %{y:.3f}<extra>" + name + "</extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="Anteil der Rutschen-Ticks", range=[0, 1])
    return _base(fig)


def build_z(eigene, gemeinsam):
    """z-Werte der 13 Fälle: eigene Zufalls-Seeds je Fall gegen gemeinsame Zufalls-Seeds (Simulation gegen exakte Kette)."""
    fig = go.Figure()
    for name, faelle, farbe in (("eigene Zufalls-Seeds je Fall", eigene, C.COLOR_GEO), ("gemeinsame Zufalls-Seeds", gemeinsam, C.COLOR_DET)):
        fig.add_trace(go.Scatter(x=["L=%d q=%d p0=%s r=%s" % (f["L"], f["q"], ("%.1f" % f["p0"]).replace(".", ","), f["r"]) for f in faelle], y=[f["z"] for f in faelle], mode="markers", name=name,
                                 marker=dict(color=farbe, size=10), hovertemplate="%{x}: z = %{y:.2f}<extra>" + name + "</extra>"))
    fig.add_hline(y=0, line_color="rgba(120,120,120,0.6)")
    fig.update_xaxes(title_text="Fall", showticklabels=False)
    fig.update_yaxes(title_text="z = (Simulation − exakt) / SE")
    return _base(fig, 300)
