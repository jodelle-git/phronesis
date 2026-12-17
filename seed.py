"""Jeu de démonstration : projets FICTIFS rangés dans les domaines d'action de la mairie. Aucune donnée personnelle."""
from datetime import timedelta
import streamlit as st
import db

# secteur -> domaines (d'après la liste fournie par la mairie)
DOMAINS = {
    "Infrastructures": ["Eau", "Aménagement des écoles", "Aménagement des marchés et espaces publics", "Construction des routes", "Construction des ponts"],
    "Urbanisme": ["Éclairage public", "Propreté", "Espaces verts", "Assainissement et drainage", "Politique de l'habitat"],
    "Santé": ["Réhabilitation des centres de santé", "Aménagement des centres de santé", "Équipement des centres de santé"],
    "Formation et inclusion": ["Formation des jeunes", "Formation des femmes"],
    "Tourisme et culture": ["Aménagement touristique", "Exploitation touristique", "Valorisation de la culture et de l'histoire",
                            "Bibliothèques municipales", "Centres culturels et numériques"],
    "Développement économique et sports": ["Stades", "Aires de jeux", "Espaces de loisirs", "Activités agricoles et pastorales", "Activités artisanales"],
    "Coopération internationale": ["Jumelage et accords de coopération", "Partenariats public-privé", "Conventions avec les ONG",
                                   "Salons, foires et prix", "Appels à projets et à subvention", "Recherche de financements"],
    "Gouvernance locale": ["Formation de l'équipe communale", "Réseaux de développement communautaire"],
}
PROGRAMMES = [("Accès aux services de base", False), ("Cadre de vie et urbanisme", False),
              ("Développement économique, culture et sports", False), ("Coopération et partenariats", False),
              ("Gouvernance locale (programme support)", True)]
LOCALITIES = [("Quartier Centre", "Quartier"), ("Quartier Nord", "Quartier"), ("Quartier Sud", "Quartier"),
              ("Bloc 3", "Bloc"), ("Bloc 7", "Bloc"), ("Village Est", "Village"),
              ("Village Ouest", "Village"), ("Village Colline", "Village")]
PARTNERS = [("PNDP", "Programme national"), ("FEICOM", "Fonds spécial"), ("Commune de Nkongsamba 1er", "Commune"),
            ("Partenaire local (fictif)", "Association"), ("Ville jumelée (fictive)", "Coopération décentralisée"),
            ("ONG Exemple", "ONG")]
PROVIDERS = [("Entreprise Forage Exemple", "Forage et hydraulique"), ("BTP Exemple SARL", "Bâtiment et travaux publics"),
             ("Électro Exemple", "Électricité"), ("Menuiserie Exemple", "Mobilier"),
             ("Cabinet Formation Exemple", "Formation"), ("Paysage Exemple", "Espaces verts et propreté")]

PR_BASE, PR_CADRE, PR_ECO, PR_COOP, PR_GOUV = [p[0] for p in PROGRAMMES]
# titre, domaine, programme, localité (None = toute la commune), type, statut, avancement %, échéance (jours / aujourd'hui),
# partenaires, prestataire, (indicateur, unité, cible, atteint), jours depuis dernière mise à jour
R, A = "Réalisation", "Action"
P = [
    ("Forage et point d'eau", "Eau", PR_BASE, "Village Est", R, "En cours", 60, 25, ["PNDP"], "Entreprise Forage Exemple", ("Personnes ayant accès à l'eau", "pers.", 400, 0), 6),
    ("Adduction d'eau", "Eau", PR_BASE, "Quartier Nord", R, "En cours", 35, -20, ["FEICOM"], "Entreprise Forage Exemple", ("Ménages raccordés", "ménages", 120, 0), 12),
    ("Réhabilitation de puits", "Eau", PR_BASE, "Bloc 3", R, "Réceptionné", 100, -40, ["Commune de Nkongsamba 1er"], "Entreprise Forage Exemple", ("Personnes desservies", "pers.", 600, 540), 40),
    ("Construction de deux salles de classe", "Aménagement des écoles", PR_BASE, "Village Colline", R, "En cours", 45, 70, ["PNDP"], "BTP Exemple SARL", ("Élèves accueillis", "élèves", 100, 0), 9),
    ("Réhabilitation d'école", "Aménagement des écoles", PR_BASE, "Quartier Sud", R, "Réceptionné", 100, -15, ["Commune de Nkongsamba 1er"], "BTP Exemple SARL", ("Élèves accueillis", "élèves", 320, 320), 15),
    ("Clôture d'école", "Aménagement des écoles", PR_BASE, "Quartier Nord", R, "En cours", 20, -10, ["Commune de Nkongsamba 1er"], "BTP Exemple SARL", None, 60),
    ("Réfection du marché", "Aménagement des marchés et espaces publics", PR_BASE, "Quartier Centre", R, "Programmé", 0, 40, ["FEICOM"], None, ("Étals remis en état", "étals", 80, 0), 20),
    ("Réhabilitation de piste rurale", "Construction des routes", PR_BASE, "Village Est", R, "En cours", 50, 40, ["FEICOM"], "BTP Exemple SARL", ("Kilomètres remis en état", "km", 8, 0), 8),
    ("Bitumage de rue", "Construction des routes", PR_BASE, "Quartier Centre", R, "Priorisé", 0, None, ["FEICOM"], None, None, 40),
    ("Pont piéton", "Construction des ponts", PR_BASE, "Bloc 7", R, "Suspendu", 40, 120, ["PNDP"], "BTP Exemple SARL", None, 50),
    ("Éclairage public", "Éclairage public", PR_CADRE, "Quartier Centre", R, "En cours", 80, 45, ["Commune de Nkongsamba 1er"], "Électro Exemple", ("Points lumineux installés", "unités", 40, 32), 4),
    ("Lampadaires solaires", "Éclairage public", PR_CADRE, "Bloc 7", R, "Programmé", 0, 75, ["PNDP"], None, ("Lampadaires posés", "unités", 25, 0), 20),
    ("Campagne de propreté", "Propreté", PR_CADRE, "Quartier Sud", A, "En cours", 70, 20, ["Commune de Nkongsamba 1er"], "Paysage Exemple", ("Opérations de ramassage", "opérations", 12, 8), 5),
    ("Rénovation du jardin public", "Espaces verts", PR_CADRE, "Quartier Centre", R, "Programmé", 0, 28, ["Commune de Nkongsamba 1er"], "Paysage Exemple", None, 18),
    ("Curage des caniveaux", "Assainissement et drainage", PR_CADRE, "Quartier Sud", R, "En cours", 90, 10, ["Commune de Nkongsamba 1er"], "BTP Exemple SARL", ("Longueur curée", "m", 1500, 0), 3),
    ("Lutte contre les inondations", "Assainissement et drainage", PR_CADRE, "Bloc 3", R, "Identifié", 0, None, [], None, None, 45),
    ("Recensement de l'habitat insalubre", "Politique de l'habitat", PR_CADRE, None, A, "Identifié", 0, None, [], None, None, 50),
    ("Réhabilitation de centre de santé", "Réhabilitation des centres de santé", PR_BASE, "Village Colline", R, "En cours", 55, 80, ["PNDP"], "BTP Exemple SARL", ("Consultations par mois", "cons.", 300, 0), 10),
    ("Équipement de poste de santé", "Équipement des centres de santé", PR_BASE, "Bloc 3", R, "Réceptionné", 100, -25, ["Partenaire local (fictif)"], None, ("Lits installés", "lits", 10, 10), 25),
    ("Aménagement d'une salle d'attente", "Aménagement des centres de santé", PR_BASE, "Village Est", R, "Priorisé", 0, None, [], None, None, 30),
    ("Session de formation des jeunes", "Formation des jeunes", PR_ECO, None, A, "En cours", 40, 30, ["ONG Exemple"], "Cabinet Formation Exemple", ("Jeunes formés", "jeunes", 60, 24), 7),
    ("Formation des femmes entrepreneures", "Formation des femmes", PR_ECO, None, A, "En cours", 30, 50, ["ONG Exemple"], "Cabinet Formation Exemple", ("Femmes formées", "femmes", 50, 15), 9),
    ("Aménagement d'un site touristique", "Aménagement touristique", PR_ECO, "Village Colline", R, "Programmé", 0, 90, ["FEICOM"], None, None, 25),
    ("Fête de valorisation du patrimoine", "Valorisation de la culture et de l'histoire", PR_ECO, "Quartier Centre", A, "Réceptionné", 100, -30, ["Commune de Nkongsamba 1er"], None, ("Participants", "pers.", 500, 620), 30),
    ("Création d'une bibliothèque municipale", "Bibliothèques municipales", PR_ECO, "Quartier Centre", R, "Identifié", 0, None, [], None, None, 50),
    ("Aménagement du stade communal", "Stades", PR_ECO, "Quartier Nord", R, "En cours", 25, 100, ["FEICOM"], "BTP Exemple SARL", None, 11),
    ("Aire de jeux pour enfants", "Aires de jeux", PR_ECO, "Quartier Sud", R, "Programmé", 0, 35, ["Commune de Nkongsamba 1er"], None, ("Aires aménagées", "unités", 1, 0), 15),
    ("Promotion de l'artisanat local", "Activités artisanales", PR_ECO, None, A, "En cours", 50, 60, ["Partenaire local (fictif)"], None, ("Artisans accompagnés", "artisans", 30, 14), 12),
    ("Accord de jumelage", "Jumelage et accords de coopération", PR_COOP, None, A, "En cours", 40, 65, ["Ville jumelée (fictive)"], None, ("Accords signés", "accords", 1, 0), 14),
    ("Convention avec une ONG", "Conventions avec les ONG", PR_COOP, None, A, "Réceptionné", 100, -20, ["ONG Exemple"], None, ("Conventions signées", "conv.", 1, 1), 20),
    ("Participation à une foire", "Salons, foires et prix", PR_COOP, None, A, "Programmé", 0, 45, [], None, None, 16),
    ("Candidature à un appel à subvention", "Appels à projets et à subvention", PR_COOP, None, A, "En cours", 60, -5, ["FEICOM"], None, ("Dossiers déposés", "dossiers", 1, 0), 52),
    ("Recherche de financements pour l'adduction d'eau", "Recherche de financements", PR_COOP, None, A, "En cours", 30, 55, [], None, None, 8),
    ("Formation de l'équipe communale", "Formation de l'équipe communale", PR_GOUV, None, A, "En cours", 30, 35, ["PNDP"], "Cabinet Formation Exemple", ("Agents formés", "agents", 25, 0), 7),
    ("Adhésion à un réseau communal", "Réseaux de développement communautaire", PR_GOUV, None, A, "Programmé", 0, 30, [], None, None, 18),
]


def run_structure():
    """Espace réel : seulement la structure de la mairie (secteurs, domaines, programmes). Aucun projet."""
    with db.session() as s:
        sec = {n: db.Sector(name=n) for n in DOMAINS}
        s.add_all(sec.values())
        s.add_all([db.Programme(name=n, is_support=sp) for n, sp in PROGRAMMES])
        s.flush()
        for sc, names in DOMAINS.items():
            for n in names:
                s.add(db.Domain(name=n, sector_id=sec[sc].id))
        s.add(db.AuditLog(ts=db.now(), action="Espace initialisé", detail="Structure de la mairie, sans projet"))


def run():
    t = db.today()
    with db.session() as s:
        sec = {n: db.Sector(name=n) for n in DOMAINS}
        s.add_all(sec.values())
        prg = {n: db.Programme(name=n, is_support=sp) for n, sp in PROGRAMMES}
        loc = {n: db.Locality(name=n, kind=k) for n, k in LOCALITIES}
        par = {n: db.Partner(name=n, kind=k) for n, k in PARTNERS}
        prv = {n: db.Provider(name=n, activity=a) for n, a in PROVIDERS}
        for grp in (prg, loc, par, prv):
            s.add_all(grp.values())
        s.flush()
        dom = {}
        for sc, names in DOMAINS.items():
            for n in names:
                dom[n] = db.Domain(name=n, sector_id=sec[sc].id)
                s.add(dom[n])
        s.flush()
        dom_sector = {n: sc for sc, names in DOMAINS.items() for n in names}
        for (title, dn, pg, lc, kind, status, prog, off, partners, provider, ind, stale) in P:
            dl = t + timedelta(days=off) if off is not None else None
            in_pia = dl is not None and status in ("Programmé", "En cours", "Suspendu")
            p = db.Project(
                title="%s, %s" % (title, lc) if lc else title, description="Élément fictif de démonstration.",
                sector_id=sec[dom_sector[dn]].id, domain_id=dom[dn].id, kind=kind, programme_id=prg[pg].id,
                locality_id=loc[lc].id if lc else None, status=status, progress=prog, deadline=dl,
                pia_year=dl.year if in_pia else None, pia_month=dl.month if in_pia else None,
                porteur="Secrétariat général" if dom_sector[dn] in ("Gouvernance locale", "Coopération internationale") else "Service technique",
                funding_label=(partners[0] if partners else "À définir"), est_cost=None,
                indicator_name=ind[0] if ind else "", indicator_unit=ind[1] if ind else "",
                indicator_target=ind[2] if ind else None, indicator_value=ind[3] if ind else None,
                provider_id=prv[provider].id if provider else None,
                provider_start=(t - timedelta(days=90)) if provider and prog > 0 else None,
                provider_end=dl if provider else None,
                provider_state=("Terminé" if status == "Réceptionné" else "Interrompu" if status == "Suspendu"
                                else "En cours" if provider and prog > 0 else "Non démarré" if provider else ""),
                created_at=db.now() - timedelta(days=120), updated_at=db.now() - timedelta(days=stale))
            s.add(p)
            s.flush()
            for n in partners:
                s.add(db.ProjectPartner(project_id=p.id, partner_id=par[n].id))
            if prog > 0:
                steps = sorted({max(5, int(prog * 0.4)), max(10, int(prog * 0.7)), prog})
                for i, v in enumerate(steps):
                    d = db.now() - timedelta(days=stale + (len(steps) - 1 - i) * 20)
                    s.add(db.ProgressLog(project_id=p.id, logged_at=d, progress=v, status="Réceptionné" if v >= 100 else "En cours", note=""))
        # compteurs d'activité courante (état civil), totaux fictifs
        base = {"Actes de naissance": 95, "Mariages célébrés": 14, "Locations de salles": 9, "Décès constatés": 21}
        for m in range(1, t.month + 1):
            for i, (r, b) in enumerate(base.items()):
                s.add(db.ActivityCount(year=t.year, month=m, rubric=r, value=max(1, b + ((m * (i + 3) * 7) % 13) - 6)))
        s.add(db.AuditLog(ts=db.now(), action="Démonstration chargée", detail="%d éléments fictifs" % len(P)))


@st.cache_resource(show_spinner="Préparation des données de démonstration…")
def ensure_seed():
    with db.session() as s:
        n = s.query(db.Project).count()
        n_sec = s.query(db.Sector).count()
    if db.is_real():
        if n_sec == 0:
            run_structure()
            db.clear()
    elif n == 0:
        run()
        db.clear()
    return True
