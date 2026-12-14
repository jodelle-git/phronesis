"""Règles métier : indicateurs du tableau de bord et alertes (seuils à valider par WSA)."""
import pandas as pd
import db

SEUIL_ECHEANCE_JOURS = 30   # échéance proche
SEUIL_AVANCEMENT = 70       # avancement jugé insuffisant près de l'échéance
SEUIL_SANS_NOUVELLES = 45   # jours sans mise à jour pour un projet en cours

# type d'alerte -> (niveau, ordre)
NIVEAUX = {"Bloqué": ("Urgent", 0), "En retard": ("Urgent", 1), "Sans nouvelles": ("À suivre", 2),
           "À surveiller": ("À suivre", 3), "Indicateur non atteint": ("À noter", 4), "À démarrer": ("À noter", 5)}


def compute_alerts(df, today=None):
    today = pd.Timestamp(today or db.today())
    rows = []
    for r in df.itertuples():
        def add(kind, detail):
            rows.append({"project_id": r.id, "Projet": r.title, "Alerte": kind,
                         "Niveau": NIVEAUX[kind][0], "Détail": detail, "_o": NIVEAUX[kind][1]})
        dl = r.deadline if pd.notna(r.deadline) else None
        if r.status == "Suspendu":
            add("Bloqué", "Projet suspendu à %d %%." % r.progress)
        if r.status in ("En cours", "Programmé", "Priorisé") and dl is not None and dl < today:
            add("En retard", "Échéance dépassée de %d jours, avancement %d %%." % ((today - dl).days, r.progress))
        elif r.status == "En cours" and dl is not None and 0 <= (dl - today).days <= SEUIL_ECHEANCE_JOURS \
                and r.progress < SEUIL_AVANCEMENT:
            add("À surveiller", "Échéance dans %d jours, avancement %d %%." % ((dl - today).days, r.progress))
        if r.status == "En cours" and pd.notna(r.updated_at) and (today - r.updated_at).days > SEUIL_SANS_NOUVELLES:
            add("Sans nouvelles", "Pas de mise à jour depuis %d jours." % (today - r.updated_at).days)
        if r.status == "Réceptionné" and pd.notna(r.indicator_target) and pd.notna(r.indicator_value) \
                and r.indicator_value < r.indicator_target:
            add("Indicateur non atteint", "%s : %g atteint sur %g visé." % (r.indicator_name, r.indicator_value, r.indicator_target))
        if r.status == "Programmé" and pd.notna(r.pia_year) and pd.notna(r.pia_month):
            gap = (int(r.pia_year) - today.year) * 12 + int(r.pia_month) - today.month
            if 0 <= gap <= 1:
                add("À démarrer", "Prévu au PIA %s %d, pas encore démarré." % (MOIS[int(r.pia_month) - 1], int(r.pia_year)))
        elif r.status == "Programmé" and dl is not None and 0 <= (dl - today).days <= SEUIL_ECHEANCE_JOURS:
            add("À démarrer", "Échéance dans %d jours, pas encore démarré." % (dl - today).days)
    out = pd.DataFrame(rows, columns=["project_id", "Projet", "Alerte", "Niveau", "Détail", "_o"])
    return out.sort_values(["_o", "Projet"]).drop(columns="_o").reset_index(drop=True)


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def kpis(df):
    if df.empty:
        return {"total": 0, "en_cours": 0, "recep": 0, "avancement": 0, "programme": 0}
    return {"total": len(df), "en_cours": int((df.status == "En cours").sum()),
            "recep": int((df.status == "Réceptionné").sum()),
            "programme": int((df.status == "Programmé").sum()),
            "avancement": int(round(df.progress.mean()))}


def breakdown(df, dim):
    """Répartition des projets par secteur, programme, localité ou partenaire, par statut."""
    if dim == "partner":
        pp = db.load_project_partners()
        m = df[["id", "status"]].merge(pp, left_on="id", right_on="project_id", how="left")
        m["partner"] = m["partner"].fillna("Aucun partenaire")
        return m.groupby(["partner", "status"]).size().reset_index(name="n").rename(columns={"partner": "groupe"})
    g = df.assign(**{dim: df[dim].fillna("Toute la commune" if dim == "locality" else "Non renseigné")})
    return g.groupby([dim, "status"]).size().reset_index(name="n").rename(columns={dim: "groupe"})
