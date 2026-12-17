"""Rapports PDF générés côté serveur : rapport du tableau de bord et fiche projet."""
import io
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
import db, rules

PUR = colors.HexColor("#2F6B5A"); PURD = colors.HexColor("#1F4A3E"); LAV = colors.HexColor("#F3F1E8")
BORDER = colors.HexColor("#DDD8C8"); MUTED = colors.HexColor("#6B756F")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, textColor=PURD, spaceAfter=4, leading=22)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, textColor=PUR, spaceBefore=12, spaceAfter=5)
B = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.HexColor("#23302B"))
S = ParagraphStyle("s", fontName="Helvetica", fontSize=8, leading=10, textColor=MUTED)
C = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=10.5)
CB = ParagraphStyle("cb", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, textColor=colors.white)


def _esc(x):
    return str(x if x is not None and not (isinstance(x, float) and pd.isna(x)) else "").replace("&", "&amp;").replace("<", "&lt;")


def _v(x, d="—"):
    return d if (x is None or (isinstance(x, float) and pd.isna(x)) or x == "") else x


def _date(x):
    return x.strftime("%d/%m/%Y") if pd.notna(x) else "—"


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5); canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "Phronesis Commune · Mairie de Nkongsamba 1er · Document généré le %s%s" % (db.today().strftime("%d/%m/%Y"), "" if db.is_real() else " · Données de démonstration"))
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, "Page %d" % doc.page)
    canvas.restoreState()


def _head(story, title, sub):
    try:
        logo = Image("commune.png", width=14 * mm, height=17.5 * mm)
        t = Table([[logo, [Paragraph(title, H1), Paragraph(sub, S)]]], colWidths=[20 * mm, 150 * mm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(t)
    except Exception:
        story.append(Paragraph(title, H1)); story.append(Paragraph(sub, S))
    story.append(Spacer(1, 6))


def _table(rows, widths, header=True):
    data = []
    for i, r in enumerate(rows):
        data.append([Paragraph(_esc(c), CB if (header and i == 0) else C) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, BORDER), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), PUR))
    for i in range(1, len(rows)):
        if i % 2 == 0:
            st.append(("BACKGROUND", (0, i), (-1, i), LAV))
    t.setStyle(TableStyle(st))
    return t


def dashboard_pdf(df, alerts):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=18 * mm,
                            title="Rapport du tableau de bord", author="Phronesis Commune")
    k = rules.kpis(df)
    s = []
    _head(s, "Rapport du tableau de bord", "Commune de Nkongsamba 1er · situation au %s" % db.today().strftime("%d/%m/%Y"))
    s.append(Paragraph("1. Où en est la commune ?", H2))
    s.append(_table([["Projets", "En cours", "Terminés", "Programmés", "Avancement global"],
                     [k["total"], k["en_cours"], k["recep"], k["programme"], "%d %%" % k["avancement"]]], [34 * mm] * 5))
    s.append(Spacer(1, 6))
    rows = [["Secteur", "Projets", "En cours", "Terminés", "Avancement moyen"]]
    for sec, g in df.groupby(df.sector.fillna("Non renseigné")):
        rows.append([sec, len(g), int((g.status == "En cours").sum()), int((g.status == "Réceptionné").sum()), "%d %%" % round(g.progress.mean())])
    s.append(_table(rows, [64 * mm, 24 * mm, 26 * mm, 30 * mm, 26 * mm]))
    s.append(Paragraph("2. Ce qui demande l'attention du maire", H2))
    if alerts.empty:
        s.append(Paragraph("Aucune alerte.", B))
    else:
        s.append(_table([["Projet", "Alerte", "Détail"]] + alerts[["Projet", "Alerte", "Détail"]].values.tolist(),
                        [62 * mm, 32 * mm, 76 * mm]))
    s.append(Paragraph("3. Calendrier du PIA", H2))
    pia = df.dropna(subset=["pia_year", "pia_month"]).sort_values(["pia_year", "pia_month"])
    if pia.empty:
        s.append(Paragraph("Aucun projet inscrit au PIA.", B))
    else:
        rows = [["Mois", "Projet", "Localité", "Statut", "Avancement"]]
        for r in pia.itertuples():
            rows.append(["%s %d" % (rules.MOIS[int(r.pia_month) - 1], int(r.pia_year)), r.title, _v(r.locality, "Toute la commune"), db.status_label(r.status, r.kind), "%d %%" % r.progress])
        s.append(_table(rows, [27 * mm, 60 * mm, 30 * mm, 24 * mm, 29 * mm]))
    doc.build(s, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


def project_pdf(row, logs, alerts_for):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=18 * mm,
                            title="Fiche projet", author="Phronesis Commune")
    s = []
    _head(s, "Fiche projet", "Commune de Nkongsamba 1er · édition du %s" % db.today().strftime("%d/%m/%Y"))
    s.append(Paragraph(_esc(row.title), ParagraphStyle("t", parent=H1, fontSize=15)))
    s.append(Paragraph("Statut : <b>%s</b> · Avancement : <b>%d %%</b>" % (_esc(db.status_label(row.status, row.kind)), row.progress), B))
    s.append(Paragraph("Identification", H2))
    info = [["Secteur et domaine", "%s · %s" % (row.sector, row.domain)], ["Type", row.kind], ["Programme", row.programme],
            ["Localité", "%s (%s)" % (row.locality, row.locality_kind) if pd.notna(row.locality) else "Toute la commune"],
            ["Année et mois du PIA", ("%s %d" % (rules.MOIS[int(row.pia_month) - 1], int(row.pia_year))) if pd.notna(row.pia_year) and pd.notna(row.pia_month) else "Non inscrit"],
            ["Échéance", _date(row.deadline)], ["Porteur", row.porteur], ["Source de financement (étiquette)", row.funding_label],
            ["Partenaires", row.partners or "—"], ["Prestataire", _v(row.provider)],
            ["Période du prestataire", "%s au %s (%s)" % (_date(row.provider_start), _date(row.provider_end), row.provider_state or "—")]]
    if pd.notna(row.est_cost):
        info.append(["Coût estimatif indicatif", "{:,.0f} FCFA (indicatif)".format(row.est_cost).replace(",", " ")])
    s.append(_table(info, [60 * mm, 110 * mm], header=False))
    s.append(Paragraph("Indicateur de résultat", H2))
    if row.indicator_name:
        s.append(_table([["Indicateur", "Unité", "Cible", "Atteint"],
                         [row.indicator_name, row.indicator_unit, "%g" % row.indicator_target if pd.notna(row.indicator_target) else "—",
                          "%g" % row.indicator_value if (pd.notna(row.indicator_value) and (row.indicator_value > 0 or row.status == "Réceptionné")) else "non mesuré"]], [80 * mm, 25 * mm, 30 * mm, 35 * mm]))
    else:
        s.append(Paragraph("Aucun indicateur renseigné.", B))
    s.append(Paragraph("Alertes", H2))
    s.append(Paragraph("<br/>".join("<b>%s</b> : %s" % (_esc(a), _esc(d)) for a, d in alerts_for) or "Aucune alerte.", B))
    s.append(Paragraph("Historique d'avancement", H2))
    if logs.empty:
        s.append(Paragraph("Aucune mise à jour enregistrée.", B))
    else:
        rows = [["Date", "Avancement", "Statut", "Note"]]
        for r in logs.itertuples():
            rows.append([r.logged_at.strftime("%d/%m/%Y"), "%d %%" % r.progress, r.status, r.note or ""])
        s.append(_table(rows, [28 * mm, 26 * mm, 30 * mm, 86 * mm]))
    doc.build(s, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
