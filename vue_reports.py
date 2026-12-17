import streamlit as st
import db, rules, ui, pdf

df = db.load_projects()
alerts = rules.compute_alerts(df)
ui.header("Rapports", "Documents PDF à présenter au conseil et aux partenaires.")
t1, t2 = st.tabs(["Rapports PDF", "Journal des modifications"])
with t1:
    st.markdown("**Rapport du tableau de bord**")
    st.caption("Chiffres clés, répartition par secteur, alertes et calendrier du PIA.")
    st.download_button("Télécharger le rapport (PDF)", pdf.dashboard_pdf(df, alerts), file_name="rapport_tableau_de_bord.pdf",
                       mime="application/pdf", type="primary")
    st.divider()
    st.markdown("**Fiche projet**")
    if df.empty:
        st.info("Aucun projet.")
    else:
        pid = st.selectbox("Projet", df.id, format_func=lambda i: df.set_index("id").title[i])
        row = next(df[df.id == pid].itertuples())
        mine = alerts[alerts.project_id == pid]
        st.download_button("Télécharger la fiche (PDF)", pdf.project_pdf(row, db.load_logs(pid), list(zip(mine.Alerte, mine["Détail"]))),
                           file_name="fiche_projet_%d.pdf" % pid, mime="application/pdf")
with t2:
    st.caption("Qui a changé quoi, et quand (200 dernières lignes).")
    a = db.load_audit()
    st.dataframe(a.rename(columns={"ts": "Date et heure", "action": "Action", "detail": "Détail"}), hide_index=True, width="stretch")
    if not db.is_real():
        with st.expander("Administration de la démonstration"):
            st.warning("Cette action efface toutes les données et recharge le jeu de démonstration fictif.")
            if st.checkbox("Je confirme la réinitialisation"):
                if st.button("Réinitialiser la démonstration"):
                    db.reset_demo()
                    st.rerun()
