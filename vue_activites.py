import pandas as pd
import plotly.express as px
import streamlit as st
import db, rules, ui

ui.header("Activités courantes", "État civil : totaux mensuels uniquement. Aucun nom, aucune donnée personnelle.")
a = db.load_activities()
years = sorted(set(a.year.unique().tolist()) | {db.today().year})
y = st.selectbox("Année", years, index=years.index(db.today().year))
d = a[a.year == y]

cols = st.columns(4)
for c, r in zip(cols, db.RUBRICS):
    with c:
        ui.kpi(r, int(d[d.rubric == r].value.sum()), "total %d" % y)

if d.empty:
    st.info("Aucun total saisi pour %d." % y)
else:
    d = d.assign(Mois=d.month.map(lambda m: rules.MOIS[m - 1].capitalize()))
    fig = px.line(d, x="Mois", y="value", color="rubric", markers=True,
                  category_orders={"Mois": [m.capitalize() for m in rules.MOIS]}, labels={"value": "Total du mois", "rubric": ""},
                  color_discrete_sequence=["#2F6B5A", "#C9A24A", "#3B7CA8", "#C8553D"])
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch")
    pv = d.pivot_table(index="Mois", columns="rubric", values="value", aggfunc="sum").reindex(
        [m.capitalize() for m in rules.MOIS]).dropna(how="all")
    st.dataframe(pv, width="stretch")

with st.expander("Saisir ou corriger un total mensuel"):
    with st.form("act_form"):
        c1, c2, c3 = st.columns(3)
        m = c1.selectbox("Mois", list(range(1, 13)), index=db.today().month - 1, format_func=lambda i: rules.MOIS[i - 1].capitalize())
        r = c2.selectbox("Rubrique", db.RUBRICS)
        v = c3.number_input("Total du mois", 0, 100000, 0)
        if st.form_submit_button("Enregistrer", type="primary"):
            db.save_activity(y, m, r, v)
            st.rerun()
