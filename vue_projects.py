import pandas as pd
import streamlit as st
from datetime import timedelta
import db, rules, ui, pdf

df = db.load_projects()
alerts = rules.compute_alerts(df)
sectors, progs, locs = db.load_ref("sector"), db.load_ref("programme"), db.load_ref("locality")
doms = db.load_domains()
partners, providers = db.load_ref("partner"), db.load_ref("provider")
SHOW_COST = str(db.secret("SHOW_COST", "true")).lower() != "false"
ui.header("Projets", "Chaque élément appartient à un domaine d'action et à un programme. La localité est facultative.")


def idx(table, value):
    ids = table.id.tolist()
    return ids.index(int(value)) if pd.notna(value) and int(value) in ids else 0


def project_form(key, p=None):
    """Formulaire complet. p = ligne existante ou None."""
    g = (lambda f, d=None: (getattr(p, f) if p is not None and pd.notna(getattr(p, f)) else d))
    with st.form(key):
        title = st.text_input("Intitulé du projet", g("title", ""))
        desc = st.text_area("Description", g("description", ""), height=70)
        a, b = st.columns([3, 1])
        dom = a.selectbox("Domaine d'action", doms.id, index=idx(doms, g("domain_id")), format_func=lambda i: doms.set_index("id").label[i])
        kind = b.selectbox("Type", ["Réalisation", "Action"], index=1 if g("kind", "Réalisation") == "Action" else 0,
                           help="Réalisation : travaux ou équipement. Action : démarche, formation, accord, candidature.")
        a, b = st.columns(2)
        prg = a.selectbox("Programme", progs.id, index=idx(progs, g("programme_id")), format_func=lambda i: progs.set_index("id").name[i])
        loc_opts = [0] + locs.id.tolist()
        loc = b.selectbox("Localité", loc_opts, index=loc_opts.index(int(g("locality_id", 0))) if int(g("locality_id", 0)) in loc_opts else 0,
                          format_func=lambda i: "Toute la commune (ou hors commune)" if i == 0 else locs.set_index("id").name[i])
        a, b, c = st.columns(3)
        status = a.selectbox("Statut", db.STATUSES, index=db.STATUSES.index(g("status", "Identifié")))
        prog = b.slider("Avancement (%)", 0, 100, int(g("progress", 0)), step=5)
        has_dl = c.checkbox("Échéance définie", value=p is None or pd.notna(g("deadline")))
        dl = c.date_input("Échéance", g("deadline", db.today() + timedelta(days=90)))
        a, b, c = st.columns(3)
        py = a.number_input("Année du PIA (0 = non inscrit)", 0, 2100, int(g("pia_year", 0)))
        pm = b.selectbox("Mois du PIA", [0] + list(range(1, 13)), index=int(g("pia_month", 0)),
                         format_func=lambda m: "—" if m == 0 else rules.MOIS[m - 1].capitalize())
        porteur = c.text_input("Porteur", g("porteur", ""))
        a, b = st.columns(2)
        fund = a.text_input("Source de financement (simple étiquette)", g("funding_label", ""))
        cost = None
        if SHOW_COST:
            cost = b.number_input("Coût estimatif indicatif, FCFA (0 = non renseigné)", 0, 10**13, int(g("est_cost", 0)), step=100000,
                                  help="Indicatif et en lecture seule. Jamais additionné, jamais utilisé dans le tableau de bord.")
        a, b, c, d = st.columns([3, 1, 1, 1])
        iname = a.text_input("Indicateur de résultat", g("indicator_name", ""))
        iunit = b.text_input("Unité", g("indicator_unit", ""))
        itar = c.number_input("Cible", 0.0, 1e9, float(g("indicator_target", 0.0)))
        ival = d.number_input("Atteint", 0.0, 1e9, float(g("indicator_value", 0.0)))
        cur = [] if p is None else db.load_project_partners().query("project_id == @p.id").partner_id.tolist()
        pids = st.multiselect("Partenaires", partners.id, default=cur, format_func=lambda i: partners.set_index("id").name[i])
        a, b, c, d = st.columns(4)
        prov_opts = [0] + providers.id.tolist()
        pv = a.selectbox("Prestataire", prov_opts, index=prov_opts.index(int(g("provider_id", 0))) if int(g("provider_id", 0)) in prov_opts else 0,
                         format_func=lambda i: "—" if i == 0 else providers.set_index("id").name[i])
        states = ["", "Non démarré", "En cours", "Terminé", "Interrompu"]
        pst = b.selectbox("État d'exécution", states, index=states.index(g("provider_state", "")) if g("provider_state", "") in states else 0)
        ps = c.date_input("Début des travaux", g("provider_start", db.today()))
        pe = d.date_input("Fin prévue", g("provider_end", db.today() + timedelta(days=90)))
        has_pd = st.checkbox("Renseigner les dates du prestataire", value=p is not None and pd.notna(g("provider_start")))
        note = st.text_input("Note pour l'historique (facultatif)")
        ok = st.form_submit_button("Enregistrer le projet", type="primary")
    if not ok:
        return None
    if not title.strip():
        st.error("L'intitulé est obligatoire.")
        return None
    data = dict(title=title.strip(), description=desc, sector_id=int(doms.set_index("id").sector_id[dom]), domain_id=int(dom), kind=kind,
                programme_id=int(prg), locality_id=int(loc) if loc else None,
                status=status, progress=prog, deadline=dl if has_dl else None,
                pia_year=int(py) if py and pm else None, pia_month=int(pm) if py and pm else None,
                porteur=porteur, funding_label=fund, est_cost=int(cost) if cost else None,
                indicator_name=iname, indicator_unit=iunit, indicator_target=itar if iname else None,
                indicator_value=ival if iname else None, provider_id=int(pv) if pv else None,
                provider_start=ps if has_pd and pv else None, provider_end=pe if has_pd and pv else None, provider_state=pst)
    return data, pids, note


tab_list, tab_new = st.tabs(["Liste et mise à jour", "Nouveau projet"])

with tab_new:
    res = project_form("new_project")
    if res:
        data, pids, note = res
        new_id = db.save_project(data, pids, None, note)
        st.session_state["flash"] = "Projet créé."
        st.rerun()

with tab_list:
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))
    a, b, c, d = st.columns([2, 1.3, 1.3, 1.4])
    q = a.text_input("Rechercher", placeholder="Intitulé, localité…")
    fs = b.multiselect("Secteur", sorted(df.sector.dropna().unique()), placeholder="Tous")
    ft = c.multiselect("Statut", db.STATUSES, placeholder="Tous")
    only_alert = d.toggle("Alertes seules")
    f = df.copy()
    if q: f = f[f.title.str.contains(q, case=False, na=False) | f.locality.str.contains(q, case=False, na=False)]
    if fs: f = f[f.sector.isin(fs)]
    if ft: f = f[f.status.isin(ft)]
    if only_alert: f = f[f.id.isin(alerts.project_id)]
    f = f.assign(statut=[db.status_label(s_, k_) for s_, k_ in zip(f.status, f.kind)], locality=f.locality.fillna("Toute la commune"))
    view = f[["title", "sector", "domain", "locality", "kind", "statut", "progress", "deadline"]].rename(columns={
        "title": "Projet", "sector": "Secteur", "domain": "Domaine", "locality": "Localité", "kind": "Type", "statut": "Statut",
        "progress": "Avancement", "deadline": "Échéance"})
    view["Échéance"] = view["Échéance"].dt.strftime("%d/%m/%Y").fillna("—")
    sel = st.dataframe(view, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", height=300,
                       column_config={"Avancement": st.column_config.ProgressColumn("Avancement", min_value=0, max_value=100, format="%d %%")})
    st.caption("%d projet(s). Cliquez sur une ligne pour ouvrir la fiche." % len(f))
    rows = sel.selection.rows
    if rows:
        p = f.iloc[rows[0]]
        pid = int(p.id)
        row = next(df[df.id == pid].itertuples())
        st.divider()
        st.markdown("### %s" % p.title)
        st.markdown(ui.badge(db.status_label(p.status, p.kind), ui.STATUS_COLORS[p.status]) + "  " + ui.badge(p.kind, "#6B756F"), unsafe_allow_html=True)
        st.caption("%s · %s" % (p.sector, p.domain))
        st.progress(int(p.progress) / 100, text="Avancement : %d %%" % p.progress)
        mine = alerts[alerts.project_id == pid]
        for r in mine.itertuples():
            st.markdown('<div class="note"><b>%s.</b> %s</div>' % (r.Alerte, r._5), unsafe_allow_html=True)
        st.markdown("**Mise à jour rapide**")
        cols = st.columns(5)
        for i, v in enumerate([0, 25, 50, 75, 100]):
            if cols[i].button("%d %%" % v, key="q%d_%d" % (pid, v), width="stretch"):
                db.quick_update(pid, v, p.status)
                st.rerun()
        with st.form("quick_%d" % pid):
            a, b = st.columns(2)
            np_ = a.slider("Avancement précis (%)", 0, 100, int(p.progress))
            ns = b.selectbox("Statut", db.STATUSES, index=db.STATUSES.index(p.status), format_func=lambda s_: db.status_label(s_, p.kind))
            nn = st.text_input("Note (facultatif)", placeholder="Ex. : réunion de chantier du jour")
            if st.form_submit_button("Enregistrer l'avancement", type="primary"):
                db.quick_update(pid, np_, ns, nn)
                st.rerun()
        d1, d2 = st.columns(2)
        d1.download_button("Fiche projet (PDF)", pdf.project_pdf(row, db.load_logs(pid), list(zip(mine.Alerte, mine["Détail"]))),
                           file_name="fiche_projet_%d.pdf" % pid, mime="application/pdf", width="stretch")
        with st.expander("Historique d'avancement"):
            logs = db.load_logs(pid)
            if logs.empty:
                st.caption("Aucune mise à jour.")
            else:
                st.dataframe(logs.rename(columns={"logged_at": "Date", "progress": "Avancement", "status": "Statut", "note": "Note"}),
                             hide_index=True, width="stretch")
        with st.expander("Modifier la fiche complète"):
            res = project_form("edit_%d" % pid, row)
            if res:
                data, pids, note = res
                db.save_project(data, pids, pid, note)
                st.session_state["flash"] = "Fiche enregistrée."
                st.rerun()
        with st.expander("Supprimer ce projet"):
            if st.checkbox("Je confirme la suppression définitive", key="del_ok_%d" % pid):
                if st.button("Supprimer", key="del_%d" % pid, type="primary"):
                    db.delete_project(pid)
                    st.session_state["flash"] = "Projet supprimé."
                    st.rerun()
