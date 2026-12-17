"""Page d'accueil et connexion du maire : compte unique, mot de passe haché (bcrypt), aucun secret dans le code."""
import base64
import math
import os
import time
import bcrypt
import streamlit as st
import db

MAX_ESSAIS = 5
BLOCAGE_S = 60


def _contours():
    """Courbes de niveau décoratives (relief), encodées pour un fond CSS."""
    paths = []
    cx, cy = 1000, 130
    for k in range(1, 17):
        pts = []
        for i in range(121):
            t = i / 120 * 2 * math.pi
            r = k * 42 * (1 + 0.10 * math.sin(3 * t + k * 0.35) + 0.06 * math.sin(5 * t + k * 0.8))
            pts.append("%.1f,%.1f" % (cx + r * 1.4 * math.cos(t), cy + r * math.sin(t)))
        paths.append('<polygon points="%s" fill="none" stroke="#fff" stroke-opacity="%.2f" stroke-width="1.2"/>'
                     % (" ".join(pts), 0.13 if k % 4 == 0 else 0.07))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="760" viewBox="0 0 1400 760" '
           'preserveAspectRatio="xMidYMid slice">%s</svg>' % "".join(paths))
    return base64.b64encode(svg.encode()).decode()


CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}
header[data-testid="stHeader"]{background:transparent}
.stApp{background:#F4F1E8}
.block-container{max-width:1320px;padding:1.2rem 2rem 2rem}
.st-key-hero{background:linear-gradient(135deg,#0F2E25 0%,#1F4A3E 55%,#2F6B5A 100%);border-radius:28px;padding:46px 50px;position:relative;overflow:hidden}
.st-key-hero::before{content:"";position:absolute;inset:0;background:url(data:image/svg+xml;base64,CONTOURS) center/cover no-repeat;pointer-events:none}
.st-key-hero::after{content:"";position:absolute;right:-140px;top:-140px;width:460px;height:460px;border-radius:50%;background:radial-gradient(circle,rgba(230,195,106,.38),rgba(230,195,106,0) 65%);pointer-events:none}
.st-key-hero [data-testid="stHorizontalBlock"]{position:relative;z-index:1}
.hero-top{display:flex;align-items:center;gap:14px}
.hero-logo{background:#fff;border-radius:14px;padding:6px 8px;display:flex}
.hero-logo img{height:58px}
.hero-org{color:#E6C36A;font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;font-weight:700;line-height:1.5}
.hero-org span{color:#CFE0D6;letter-spacing:.04em;text-transform:none;font-weight:500;font-size:.86rem}
.hero-h{font-family:'Fraunces',Georgia,serif;font-size:clamp(2.1rem,4.2vw,3.5rem);line-height:1.08;color:#FBF6E9;font-weight:700;margin:26px 0 16px}
.hero-h em{color:#E6C36A;font-style:normal}
.hero-p{color:#CFE0D6;font-size:1.08rem;line-height:1.6;max-width:34rem}
.chips{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}
.chip{background:rgba(255,255,255,.07);border:1px solid rgba(230,195,106,.45);border-radius:16px;padding:12px 18px;min-width:128px}
.chip b{display:block;font-family:'Fraunces',Georgia,serif;font-size:1.9rem;color:#E6C36A;line-height:1.1}
.chip span{color:#CFE0D6;font-size:.84rem}
.st-key-logincard{background:#fff;border-radius:22px;padding:30px 30px 24px;box-shadow:0 22px 60px rgba(0,0,0,.32)}
.lc-t{font-family:'Fraunces',Georgia,serif;font-size:1.55rem;color:#1F4A3E;font-weight:700}
.lc-s{color:#6B756F;font-size:.92rem;margin:2px 0 14px}
.sec-t{font-family:'Fraunces',Georgia,serif;font-size:2rem;color:#1F4A3E;font-weight:700;margin:42px 0 4px}
.sec-s{color:#6B756F;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:18px}
.mod{background:#fff;border:1px solid #DDD8C8;border-radius:18px;padding:22px 22px 20px;transition:transform .15s,box-shadow .15s}
.mod:hover{transform:translateY(-3px);box-shadow:0 12px 28px rgba(31,74,62,.13)}
.ico{width:50px;height:50px;border-radius:14px;background:linear-gradient(135deg,#1F4A3E,#2F6B5A);display:flex;align-items:center;justify-content:center;margin-bottom:14px;box-shadow:0 6px 14px rgba(31,74,62,.25)}
.ico svg{width:26px;height:26px;stroke:#E6C36A;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.mod h4{margin:0 0 6px;color:#23302B;font-size:1.12rem}
.mod p{margin:0;color:#6B756F;font-size:.93rem;line-height:1.5}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:18px;margin-top:6px}
.step{background:#EAE5D3;border-radius:18px;padding:20px 20px 18px}
.step i{display:inline-flex;width:34px;height:34px;border-radius:50%;background:#C9A24A;color:#1F4A3E;font-style:normal;font-weight:800;align-items:center;justify-content:center;margin-bottom:10px}
.step h4{margin:0 0 4px;color:#1F4A3E}
.step p{margin:0;color:#4C5A53;font-size:.92rem;line-height:1.45}
.foot{text-align:center;color:#6B756F;font-size:.82rem;margin:40px 0 6px}
@media (max-width:700px){.st-key-hero{padding:26px 20px}.hero-logo img{height:46px}.st-key-logincard{padding:22px 18px}}
</style>""".replace("CONTOURS", _contours())


def _ico(body):
    return '<div class="ico"><svg viewBox="0 0 24 24">%s</svg></div>' % body


ICONS = {
    "grid": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
    "cal": '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "act": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
}
MODULES = [("grid", "Tableau de bord", "Les chiffres clés, les alertes et le calendrier de la commune en un coup d'œil."),
           ("cal", "Plan communal", "Programmes, secteurs et plan d'investissement annuel, mois par mois."),
           ("target", "Projets", "Avancement mis à jour en deux clics, historique et fiche PDF pour chaque projet."),
           ("act", "Activités courantes", "État civil : totaux mensuels et courbes, sans aucune donnée personnelle."),
           ("users", "Répertoire", "Qui appuie, qui réalise et où : partenaires, prestataires et localités."),
           ("file", "Rapports PDF", "Un rapport prêt pour le conseil municipal et une fiche par projet.")]
STEPS = [("1", "Saisir", "Le maire met à jour un projet en quelques clics, même en déplacement."),
         ("2", "Voir", "Le tableau de bord rassemble tout : projets, avancement, répartition."),
         ("3", "Agir", "Les alertes signalent ce qui est en retard, bloqué ou proche de l'échéance."),
         ("4", "Montrer", "Des rapports PDF clairs pour le conseil et les partenaires.")]


def _logo():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "commune.png")
    try:
        with open(p, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return ""


def _hero_html():
    return ('<div class="hero-top"><div class="hero-logo"><img src="data:image/png;base64,' + _logo() + '"></div>'
            '<div class="hero-org">Mairie de Nkongsamba 1er<br><span>Programme Women Shine for Africa</span></div></div>'
            '<div class="hero-h">Gardez le <em>cap</em> sur votre plan de développement.</div>'
            '<div class="hero-p">Suivez chaque projet, repérez les retards avant qu\'ils ne s\'installent et présentez des rapports clairs au conseil municipal, depuis un seul outil.</div>'
            '<div class="chips"><div class="chip"><b>8</b><span>secteurs d\'action</span></div>'
            '<div class="chip"><b>6</b><span>types d\'alertes</span></div>'
            '<div class="chip"><b>PDF</b><span>rapports et fiches</span></div></div>')


def _sections_html():
    mods = "".join('<div class="mod">%s<h4>%s</h4><p>%s</p></div>' % (_ico(ICONS[i]), t, d) for i, t, d in MODULES)
    steps = "".join('<div class="step"><i>%s</i><h4>%s</h4><p>%s</p></div>' % s for s in STEPS)
    return ('<div class="sec-t">Tout ce dont la mairie a besoin</div>'
            '<div class="sec-s">Six espaces reliés aux mêmes données : une information saisie une fois apparaît partout où elle est utile.</div>'
            '<div class="grid">' + mods + '</div>'
            '<div class="sec-t">Comment ça marche</div><div class="sec-s">Quatre gestes simples, pensés pour un maire occupé.</div>'
            '<div class="steps">' + steps + '</div>'
            '<div class="foot">' + ("Phronesis Commune · Mairie de Nkongsamba 1er" if db.is_real() else "Phronesis Commune · Version de démonstration · Les projets affichés sont fictifs") + '</div>')


def _check(username, password):
    user = db.secret("MAYOR_USERNAME", "maire")
    h = str(db.secret("MAYOR_PASSWORD_HASH") or "").strip()
    if not h:
        return None
    ok_user = (username or "").strip().lower() == str(user).lower()
    try:
        ok_pw = bcrypt.checkpw((password or "").encode(), h.encode())
    except ValueError:
        return None
    return ok_user and ok_pw


def require_login():
    if st.session_state.get("auth"):
        return True
    st.markdown(CSS, unsafe_allow_html=True)
    wait = st.session_state.get("lock_until", 0) - time.time()
    with st.container(key="hero"):
        left, right = st.columns([1.3, 1], gap="large", vertical_alignment="center")
        with left:
            st.markdown(_hero_html(), unsafe_allow_html=True)
        with right:
            with st.container(key="logincard"):
                st.markdown('<div class="lc-t">Accès du maire</div><div class="lc-s">Connectez-vous pour ouvrir votre tableau de bord.</div>',
                            unsafe_allow_html=True)
                with st.form("login", border=False):
                    u = st.text_input("Nom d'utilisateur", placeholder="maire")
                    p = st.text_input("Mot de passe", type="password", placeholder="Votre mot de passe")
                    go = st.form_submit_button("Se connecter", type="primary", width="stretch")
                if go:
                    if wait > 0:
                        st.error("Trop de tentatives. Réessayez dans %d secondes." % wait)
                    else:
                        res = _check(u, p)
                        if res is None:
                            st.error("Le compte n'est pas encore configuré. Contactez l'administrateur.")
                        elif res:
                            st.session_state["auth"] = True
                            st.session_state["fails"] = 0
                            db.log_event("Connexion", "Connexion réussie")
                            st.rerun()
                        else:
                            n = st.session_state.get("fails", 0) + 1
                            st.session_state["fails"] = n
                            db.log_event("Connexion refusée", "Tentative %d" % n)
                            if n >= MAX_ESSAIS:
                                st.session_state["lock_until"] = time.time() + BLOCAGE_S
                                st.session_state["fails"] = 0
                            st.error("Nom d'utilisateur ou mot de passe incorrect.")
                if str(db.secret("SHOW_LOGIN_HELP", "false")).lower() == "true":
                    r = db.config_report()
                    st.caption("Aide : mot de passe %s (%d car.), base %s" % ("présent" if r["hash_present"] else "absent", r["hash_len"],
                                                                         r["db_kind"] if r["db_ok"] else "invalide : " + r["db_hint"]))
    st.markdown(_sections_html(), unsafe_allow_html=True)
    return False


def logout():
    db.log_event("Déconnexion")
    st.session_state.clear()
    st.rerun()
