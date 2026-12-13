import streamlit as st

st.set_page_config(page_title="Phronesis Commune", page_icon=":material/account_balance:", layout="wide")

from core import auth, db, seed, ui

ui.setup()
if not auth.require_login():
    st.stop()
seed.ensure_seed()

st.logo("assets/commune.png")
with st.sidebar:
    st.markdown("**Phronesis Commune**")
    st.caption("Mairie de Nkongsamba 1er")
    if st.button("Se déconnecter", width="stretch"):
        auth.logout()

pages = [
    st.Page("views/dashboard.py", title="Tableau de bord", icon=":material/dashboard:", default=True),
    st.Page("views/plan.py", title="Plan communal", icon=":material/account_tree:"),
    st.Page("views/projects.py", title="Projets", icon=":material/construction:"),
    st.Page("views/activites.py", title="Activités courantes", icon=":material/fact_check:"),
    st.Page("views/repertoire.py", title="Répertoire", icon=":material/groups:"),
    st.Page("views/reports.py", title="Rapports", icon=":material/picture_as_pdf:"),
]
st.navigation(pages).run()
