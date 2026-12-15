"""Connexion du maire : compte unique, mot de passe haché (bcrypt), aucun secret dans le code."""
import base64
import os
import time
import bcrypt
import streamlit as st
import db

MAX_ESSAIS = 5
BLOCAGE_S = 60

LOGIN_CSS = """<style>
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}
.stApp{background:#EFEBDD}
.block-container{max-width:440px;padding-top:3rem}
.lg-head{background:#1F4A3E;border-radius:18px 18px 0 0;padding:28px 24px 24px;text-align:center;margin-bottom:-1rem}
.lg-logo{background:#fff;border-radius:16px;display:inline-block;padding:8px 12px;margin-bottom:14px}
.lg-logo img{height:84px;display:block}
.lg-title{color:#fff;font-size:1.75rem;font-weight:700;line-height:1.2}
.lg-sub{color:#C5D8CD;font-size:.92rem;margin-top:6px;line-height:1.4}
[data-testid="stForm"]{background:#fff;border:1px solid #DDD8C8;border-top:none;border-radius:0 0 18px 18px;
  padding:22px 24px 24px;box-shadow:0 10px 28px rgba(31,74,62,.12)}
.lg-foot{text-align:center;color:#6B756F;font-size:.8rem;margin-top:18px}
</style>"""


def _logo():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "commune.png")
    try:
        with open(p, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return ""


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
    st.markdown(LOGIN_CSS + '<div class="lg-head"><div class="lg-logo"><img src="data:image/png;base64,%s"></div>'
                '<div class="lg-title">Phronesis Commune</div>'
                '<div class="lg-sub">Le poste de pilotage du maire<br>Mairie de Nkongsamba 1er</div></div>' % _logo(),
                unsafe_allow_html=True)
    wait = st.session_state.get("lock_until", 0) - time.time()
    with st.form("login"):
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
    st.markdown('<div class="lg-foot">Accès réservé au maire · Version de démonstration</div>', unsafe_allow_html=True)
    if str(db.secret("SHOW_LOGIN_HELP", "false")).lower() == "true":
        with st.expander("Aide à la connexion"):
            r = db.config_report()
            st.write("Mot de passe enregistré :", "oui, %d caractères" % r["hash_len"] if r["hash_present"] else "non")
            st.write("Base de données :", r["db_kind"] if r["db_ok"] else "adresse invalide : " + r["db_hint"])
    return False


def logout():
    db.log_event("Déconnexion")
    st.session_state.clear()
    st.rerun()
