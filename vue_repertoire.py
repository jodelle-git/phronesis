import streamlit as st
import db, ui

df = db.load_projects()
ui.header("Répertoire", "Qui appuie, qui réalise, et où. Jamais combien.")
t1, t2, t3 = st.tabs(["Partenaires", "Prestataires", "Localités"])


def delete_box(kind, table):
    if table.empty:
        return
    with st.expander("Supprimer un élément"):
        i = st.selectbox("Élément", table.id, format_func=lambda x: table.set_index("id").name[x], key="del_" + kind)
        if st.button("Supprimer", key="delbtn_" + kind):
            e = db.delete_ref(kind, i)
            st.error(e) if e else st.rerun()


with t1:
    pp = db.load_project_partners()
    tb = db.load_ref("partner")
    n = pp.groupby("partner_id").size()
    tb["Projets appuyés"] = tb.id.map(n).fillna(0).astype(int)
    st.dataframe(tb.rename(columns={"name": "Partenaire", "kind": "Type"})[["Partenaire", "Type", "Projets appuyés"]], hide_index=True, width="stretch")
    sel = st.selectbox("Voir les projets appuyés par", tb.id, format_func=lambda x: tb.set_index("id").name[x])
    ids = pp[pp.partner_id == sel].project_id
    st.dataframe(df[df.id.isin(ids)][["title", "locality", "status", "progress"]].rename(
        columns={"title": "Projet", "locality": "Localité", "status": "Statut", "progress": "Avancement"}), hide_index=True, width="stretch")
    with st.expander("Ajouter un partenaire"):
        with st.form("add_partner", clear_on_submit=True):
            n_ = st.text_input("Nom")
            k_ = st.text_input("Type (programme national, commune, association…)")
            if st.form_submit_button("Ajouter", type="primary"):
                e = db.add_ref("partner", n_, {"kind": k_})
                st.error(e) if e else st.rerun()
    delete_box("partner", tb)

with t2:
    tb = db.load_ref("provider")
    c = df.groupby("provider_id").size()
    tb["Projets"] = tb.id.map(c).fillna(0).astype(int)
    st.dataframe(tb.rename(columns={"name": "Prestataire", "activity": "Activité"})[["Prestataire", "Activité", "Projets"]], hide_index=True, width="stretch")
    st.markdown("**Qui réalise quoi**")
    w = df.dropna(subset=["provider_id"])[["provider", "title", "provider_start", "provider_end", "provider_state"]]
    st.dataframe(w.rename(columns={"provider": "Prestataire", "title": "Projet", "provider_start": "Début", "provider_end": "Fin prévue", "provider_state": "État d'exécution"}),
                 hide_index=True, width="stretch",
                 column_config={"Début": st.column_config.DateColumn(format="DD/MM/YYYY"), "Fin prévue": st.column_config.DateColumn(format="DD/MM/YYYY")})
    with st.expander("Ajouter un prestataire"):
        with st.form("add_provider", clear_on_submit=True):
            n_ = st.text_input("Nom")
            a_ = st.text_input("Activité")
            if st.form_submit_button("Ajouter", type="primary"):
                e = db.add_ref("provider", n_, {"activity": a_})
                st.error(e) if e else st.rerun()
    delete_box("provider", tb)

with t3:
    tb = db.load_ref("locality")
    c = df.groupby("locality_id").size()
    tb["Projets"] = tb.id.map(c).fillna(0).astype(int)
    tb["Avancement moyen"] = tb.id.map(df.groupby("locality_id").progress.mean().round()).fillna(0).astype(int)
    st.dataframe(tb.rename(columns={"name": "Localité", "kind": "Type"})[["Localité", "Type", "Projets", "Avancement moyen"]], hide_index=True, width="stretch",
                 column_config={"Avancement moyen": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d %%")})
    with st.expander("Ajouter une localité"):
        with st.form("add_loc", clear_on_submit=True):
            n_ = st.text_input("Nom")
            k_ = st.selectbox("Type", ["Quartier", "Bloc", "Village"])
            if st.form_submit_button("Ajouter", type="primary"):
                e = db.add_ref("locality", n_, {"kind": k_})
                st.error(e) if e else st.rerun()
    delete_box("locality", tb)
