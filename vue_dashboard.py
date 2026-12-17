import pandas as pd
import plotly.express as px
import streamlit as st
import db, rules, ui, pdf

df = db.load_projects()
alerts = rules.compute_alerts(df)
ui.header("Tableau de bord", "Situation de la commune au %s" % db.today().strftime("%d/%m/%Y"))
if df.empty:
    st.info("Aucun projet pour le moment. Ouvrez la page Projets pour créer le premier.")
    st.stop()

# 1. Où en est ma commune ?
st.subheader("Où en est ma commune ?")
k = rules.kpis(df)
c = st.columns(5)
with c[0]: ui.kpi("Projets", k["total"], "au total")
with c[1]: ui.kpi("En cours", k["en_cours"], "travaux et actions")
with c[2]: ui.kpi("Terminés", k["recep"], "achevés", "ok")
with c[3]: ui.kpi("Avancement global", "%d %%" % k["avancement"], "moyenne")
with c[4]: ui.kpi("Alertes", len(alerts), "%d urgente(s)" % int((alerts.Niveau == "Urgent").sum()) if len(alerts) else "rien à signaler", "warn" if len(alerts) else "ok")

DIMS = {"Secteur": "sector", "Domaine": "domain", "Programme": "programme", "Localité": "locality", "Partenaire": "partner"}
choice = st.radio("Répartition des projets par", list(DIMS), horizontal=True)
bd = rules.breakdown(df, DIMS[choice])
fig = px.bar(bd, y="groupe", x="n", color="status", orientation="h", color_discrete_map=ui.STATUS_COLORS,
             category_orders={"status": db.STATUSES}, labels={"groupe": "", "n": "Nombre de projets", "status": "Statut"})
fig.update_layout(height=max(280, 46 * bd.groupe.nunique() + 90), margin=dict(l=0, r=0, t=10, b=0),
                  legend=dict(orientation="h", y=-0.2), yaxis=dict(autorange="reversed"), plot_bgcolor="rgba(0,0,0,0)")
st.plotly_chart(fig, width="stretch")

# 2. Qu'est-ce qui demande mon attention ?
st.subheader("Qu'est-ce qui demande mon attention ?")
if alerts.empty:
    st.success("Aucune alerte : tous les projets sont dans les temps.")
else:
    counts = alerts.Alerte.value_counts()
    st.markdown(" ".join(ui.badge("%s · %d" % (a, n), ui.LEVEL_COLORS[rules.NIVEAUX[a][0]]) for a, n in counts.items()), unsafe_allow_html=True)
    st.dataframe(alerts[["Niveau", "Alerte", "Projet", "Détail"]], hide_index=True, width="stretch")
    st.caption("Seuils : échéance proche = %d jours, avancement insuffisant = moins de %d %%, sans nouvelles = %d jours."
               % (rules.SEUIL_ECHEANCE_JOURS, rules.SEUIL_AVANCEMENT, rules.SEUIL_SANS_NOUVELLES))

# 3. Que puis-je montrer ?
st.subheader("Que puis-je montrer ?")
years = sorted(df.pia_year.dropna().astype(int).unique().tolist())
if years:
    y = st.selectbox("Calendrier du PIA, année", years, index=len(years) - 1 if db.today().year not in years else years.index(db.today().year))
    cal = df[df.pia_year == y].copy()
    cal["Mois"] = cal.pia_month.astype(int)
    g = cal.groupby(["Mois", "status"]).size().reset_index(name="n")
    g["Mois"] = g.Mois.map(lambda m: rules.MOIS[m - 1].capitalize())
    f2 = px.bar(g, x="Mois", y="n", color="status", color_discrete_map=ui.STATUS_COLORS,
                category_orders={"Mois": [m.capitalize() for m in rules.MOIS], "status": db.STATUSES},
                labels={"n": "Projets", "status": "Statut"})
    f2.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.3), plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(f2, width="stretch")

    st.markdown("#### Exécution du PIA %d" % y)
    inpia = df[(df.pia_year == y) | ((df.status == "Réceptionné") & (df.deadline.dt.year == y))]
    if inpia.empty:
        st.caption("Aucun projet au PIA %d." % y)
    else:
        n = len(inpia)
        done = int((inpia.status == "Réceptionné").sum())
        rate = int(round(100 * done / n))
        avg = int(round(inpia.progress.mean()))
        troubled = int(inpia.id.isin(alerts[alerts.Alerte.isin(["En retard", "Bloqué"])].project_id).sum())
        c = st.columns(4)
        with c[0]: ui.kpi("Projets au PIA", n, "prévus ou achevés en %d" % y)
        with c[1]: ui.kpi("Achevés", done, "réceptionnés ou réalisés", "ok")
        with c[2]: ui.kpi("Taux de réalisation", "%d %%" % rate, "achevés sur prévus")
        with c[3]: ui.kpi("En retard ou bloqués", troubled, "à traiter en priorité" if troubled else "rien à signaler", "warn" if troubled else "ok")
        st.progress(rate / 100, text="Taux de réalisation du PIA %d : %d %%. Avancement moyen des projets : %d %%." % (y, rate, avg))
        g = inpia.assign(sector=inpia.sector.fillna("Non renseigné")).groupby("sector").agg(
            Prévus=("id", "size"), Achevés=("status", lambda x: int((x == "Réceptionné").sum()))).reset_index()
        g["Taux"] = (100 * g["Achevés"] / g["Prévus"]).round().astype(int)
        f3 = px.bar(g, y="sector", x="Taux", orientation="h", text="Taux", range_x=[0, 100],
                    labels={"sector": "", "Taux": "Taux de réalisation (%)"}, color_discrete_sequence=["#2F6B5A"])
        f3.update_traces(texttemplate="%{text} %", textposition="outside")
        f3.update_layout(height=max(220, 40 * len(g) + 80), margin=dict(l=0, r=20, t=10, b=0), plot_bgcolor="rgba(0,0,0,0)",
                         yaxis=dict(autorange="reversed"))
        st.plotly_chart(f3, width="stretch")
c1, c2 = st.columns(2)
with c1:
    st.download_button("Télécharger le rapport du tableau de bord (PDF)", pdf.dashboard_pdf(df, alerts),
                       file_name="rapport_tableau_de_bord.pdf", mime="application/pdf", type="primary", width="stretch")
with c2:
    st.caption("La fiche PDF d'un projet se télécharge depuis la page Projets.")
