import streamlit as st

st.set_page_config(page_title="Phronesis Commune", page_icon=":material/account_balance:", layout="wide")

import auth, db, seed, ui

ui.setup()
if not auth.require_login():
    st.stop()
try:
    seed.ensure_seed()
except Exception as e:
    r = db.config_report()
    st.error("La base de données n'est pas joignable.")
    st.markdown("- Adresse de la base (secret DATABASE_URL) : **%s**" % ("adresse invalide : " + r["db_hint"] if not r["db_ok"] else "format correct, vérifier l'identifiant et le mot de passe dans l'adresse"))
    st.caption("Type d'erreur : %s. Corrigez le secret DATABASE_URL dans les paramètres de l'hébergement." % type(e).__name__)
    st.stop()

st.logo("commune.png", size="large")
with st.sidebar:
    st.markdown("**Phronesis Commune**")
    st.caption("Mairie de Nkongsamba 1er")
    if st.button("Se déconnecter", width="stretch"):
        auth.logout()

pages = [
    st.Page("vue_dashboard.py", title="Tableau de bord", icon=":material/dashboard:", default=True),
    st.Page("vue_plan.py", title="Plan communal", icon=":material/account_tree:"),
    st.Page("vue_projects.py", title="Projets", icon=":material/construction:"),
    st.Page("vue_activites.py", title="Activités courantes", icon=":material/fact_check:"),
    st.Page("vue_repertoire.py", title="Répertoire", icon=":material/groups:"),
    st.Page("vue_reports.py", title="Rapports", icon=":material/picture_as_pdf:"),
]
st.navigation(pages).run()
