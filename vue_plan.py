import pandas as pd
import streamlit as st
import db, rules, ui

df = db.load_projects()
alerts = rules.compute_alerts(df)
ui.header("Plan communal", "Programmes, secteurs et plan d'investissement annuel (PIA).")
tab_prog, tab_pia = st.tabs(["Programmes et secteurs", "PIA"])


def summary(col, label):
    if df.empty:
        return pd.DataFrame(columns=[label])
    g = df.groupby(df[col].fillna("Non renseigné"))
    out = pd.DataFrame({"Projets": g.size(), "En cours": g.apply(lambda x: int((x.status == "En cours").sum())),
                        "Réceptionnés": g.apply(lambda x: int((x.status == "Réceptionné").sum())),
                        "Avancement moyen": g.progress.mean().round().astype(int),
                        "En alerte": g.apply(lambda x: int(x.id.isin(alerts.project_id).sum()))})
    out.index.name = label
    return out.reset_index()


cfg = {"Avancement moyen": st.column_config.ProgressColumn("Avancement moyen", min_value=0, max_value=100, format="%d %%")}
with tab_prog:
    st.subheader("Programmes")
    st.caption("Programmes techniques sur 5 ans, et programme support (gouvernance locale).")
    st.dataframe(summary("programme", "Programme"), hide_index=True, width="stretch", column_config=cfg)
    st.subheader("Secteurs")
    st.caption("Grands domaines d'action de la mairie.")
    st.dataframe(summary("sector", "Secteur"), hide_index=True, width="stretch", column_config=cfg)
    st.subheader("Domaines d'action")
    st.caption("Détail de chaque secteur (par exemple : Eau, Éclairage public, Formation des femmes).")
    st.dataframe(summary("domain", "Domaine"), hide_index=True, width="stretch", column_config=cfg)
    with st.expander("Ajouter un programme ou un secteur"):
        a, b = st.columns(2)
        with a.form("add_prog", clear_on_submit=True):
            n = st.text_input("Nom du programme")
            sup = st.checkbox("Programme support")
            if st.form_submit_button("Ajouter le programme"):
                e = db.add_ref("programme", n, {"is_support": sup})
                st.error(e) if e else st.rerun()
        with b.form("add_sec", clear_on_submit=True):
            n = st.text_input("Nom du secteur ou du domaine")
            sec_t = db.load_ref("sector")
            parent = st.selectbox("Rattacher à un secteur (vide = nouveau secteur)", [0] + sec_t.id.tolist(),
                                  format_func=lambda i: "Nouveau secteur" if i == 0 else sec_t.set_index("id").name[i])
            if st.form_submit_button("Ajouter"):
                e = db.add_ref("domain", n, {"sector_id": int(parent)}) if parent else db.add_ref("sector", n)
                st.error(e) if e else st.rerun()

    with st.expander("Supprimer un programme ou un domaine inutilisé"):
        kind_lbl = st.radio("Que supprimer ?", ["Programme", "Domaine"], horizontal=True)
        kk = "programme" if kind_lbl == "Programme" else "domain"
        tbl = db.load_ref(kk)
        if tbl.empty:
            st.caption("Rien à supprimer.")
        else:
            rid = st.selectbox("Élément", tbl.id, format_func=lambda x: tbl.set_index("id").name[x], key="plan_del")
            if st.button("Supprimer", key="plan_del_btn"):
                e = db.delete_ref(kk, rid)
                st.error(e) if e else st.rerun()

with tab_pia:
    years = sorted(set(df.pia_year.dropna().astype(int)) | {db.today().year, db.today().year + 1})
    y = st.selectbox("Année du PIA", years, index=years.index(db.today().year))
    pia = df[df.pia_year == y].sort_values("pia_month")
    st.caption("Le PIA décide de ce qui s'exécute dans l'année, mois par mois, avec un porteur et une source de financement (étiquette).")
    if pia.empty:
        st.info("Aucun projet inscrit au PIA %d." % y)
    else:
        t = pia.assign(Mois=pia.pia_month.astype(int).map(lambda m: rules.MOIS[m - 1].capitalize()))[
            ["Mois", "title", "locality", "porteur", "funding_label", "status", "progress"]]
        t.columns = ["Mois", "Projet", "Localité", "Porteur", "Financement (étiquette)", "Statut", "Avancement"]
        st.dataframe(t, hide_index=True, width="stretch",
                     column_config={"Avancement": st.column_config.ProgressColumn("Avancement", min_value=0, max_value=100, format="%d %%")})
    with st.expander("Inscrire un projet au PIA"):
        cand = df[df.pia_year.isna() | (df.pia_year != y)]
        if cand.empty:
            st.caption("Tous les projets sont déjà inscrits.")
        else:
            with st.form("pia_add"):
                pid = st.selectbox("Projet", cand.id, format_func=lambda i: df.set_index("id").title[i])
                m = st.selectbox("Mois d'exécution", list(range(1, 13)), format_func=lambda m: rules.MOIS[m - 1].capitalize())
                por = st.text_input("Porteur", "Service technique")
                fl = st.text_input("Source de financement (étiquette)")
                if st.form_submit_button("Inscrire au PIA", type="primary"):
                    db.update_fields(pid, pia_year=int(y), pia_month=int(m), porteur=por, funding_label=fl)
                    st.rerun()
