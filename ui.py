"""Éléments d'interface partagés : styles, cartes de chiffres, pastilles de statut."""
import streamlit as st

STATUS_COLORS = {"Identifié": "#9AA5A0", "Priorisé": "#8E92C4", "Programmé": "#D9A93E",
                 "En cours": "#3B7CA8", "Réceptionné": "#4E9A6B", "Suspendu": "#C8553D"}
LEVEL_COLORS = {"Urgent": "#C8553D", "À suivre": "#D98A2B", "À noter": "#A8893A"}

CSS = """
<style>
[data-testid="stSidebar"] {background:#1F4A3E;}
[data-testid="stSidebar"] * {color:#EEF3EF;}
[data-testid="stSidebar"] .stButton button {background:transparent;border:1px solid #6C9A8B;color:#EEF3EF;}
.block-container {padding-top:1.6rem; max-width:1250px;}
[data-testid="stToolbar"],[data-testid="stDecoration"] {display:none !important;}
.kpi {min-height:128px;}
.kpi {background:#fff;border:1px solid #DDD8C8;border-radius:12px;padding:14px 16px;}
.kpi .l {font-size:.82rem;color:#6B756F;margin-bottom:2px;}
.kpi .v {font-size:2rem;font-weight:700;color:#1F4A3E;line-height:1.1;}
.kpi .s {font-size:.78rem;color:#6B756F;}
.kpi.warn {border-left:5px solid #C8553D;} .kpi.ok {border-left:5px solid #4E9A6B;} .kpi.pur {border-left:5px solid #2F6B5A;}
.badge {display:inline-block;padding:2px 10px;border-radius:999px;color:#fff;font-size:.8rem;font-weight:600;}
.note {background:#F3EBD3;border-left:5px solid #C9A24A;border-radius:8px;padding:10px 14px;color:#23302B;}
h2, h3 {color:#1F4A3E;}
</style>
"""


def setup():
    st.markdown(CSS, unsafe_allow_html=True)


def kpi(label, value, sub="", tone="pur"):
    st.markdown('<div class="kpi %s"><div class="l">%s</div><div class="v">%s</div><div class="s">%s</div></div>'
                % (tone, label, value, sub), unsafe_allow_html=True)


def badge(text, color=None):
    c = color or STATUS_COLORS.get(text, "#2F6B5A")
    return '<span class="badge" style="background:%s">%s</span>' % (c, text)


def header(title, subtitle=""):
    st.title(title)
    if subtitle:
        st.caption(subtitle)
