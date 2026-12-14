"""Connexion du maire : compte unique, mot de passe haché (bcrypt), aucun secret dans le code."""
import time
import bcrypt
import streamlit as st
import db

MAX_ESSAIS = 5
BLOCAGE_S = 60


def _check(username, password):
    user = db.secret("MAYOR_USERNAME", "maire")
    h = db.secret("MAYOR_PASSWORD_HASH")
    if not h:
        return None
    ok_user = (username or "").strip().lower() == str(user).lower()
    try:
        ok_pw = bcrypt.checkpw((password or "").encode(), str(h).encode())
    except ValueError:
        return None
    return ok_user and ok_pw


def require_login():
    if st.session_state.get("auth"):
        return True
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.image("commune.png", width=90)
        st.markdown("### Phronesis Commune")
        st.caption("Le poste de pilotage du maire · Mairie de Nkongsamba 1er")
        wait = st.session_state.get("lock_until", 0) - time.time()
        with st.form("login"):
            u = st.text_input("Nom d'utilisateur")
            p = st.text_input("Mot de passe", type="password")
            go = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if go:
            if wait > 0:
                st.error("Trop de tentatives. Réessayez dans %d secondes." % wait)
                return False
            res = _check(u, p)
            if res is None:
                st.error("Le compte n'est pas encore configuré. Ajoutez MAYOR_PASSWORD_HASH dans les secrets de l'hébergement.")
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
                st.error("Identifiants incorrects.")
    return False


def logout():
    db.log_event("Déconnexion")
    st.session_state.clear()
    st.rerun()
