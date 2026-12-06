from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="BigData Commerce Analytics", layout="wide")

# Chargement des datasets Parquet pseudonymisés
DATA_DIR = Path(__file__).parent / "data" / "analytics"
df_cmd = pd.read_parquet(DATA_DIR / "commandes_pseudonymisees.parquet")
df_pay = pd.read_parquet(DATA_DIR / "paiements_pseudonymises.parquet")

df_pay["payment_date"] = pd.to_datetime(df_pay["payment_date"])
df_pay["mois"] = df_pay["payment_date"].dt.to_period("M").astype(str)
pay_paid = df_pay[df_pay["payment_status"] == "PAID"]

# Barre latérale de navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choisir une vue :",
    ["Vue d'ensemble & KPI", "Analyse des ventes & Clients", "Paiements & Données brutes"]
)

st.title("BigData Commerce Analytics — Tableau de bord")
st.caption("Données pseudonymisées (HMAC-SHA256) | Projet fil rouge B2 Sup de Vinci")

# --- VUE 1 : KPI & VUE D'ENSEMBLE ---
if page == "Vue d'ensemble & KPI":
    ca_commandes = df_cmd["discounted_line_total"].sum()
    ca_encaisse = pay_paid["amount"].sum()
    nb_paniers = df_pay["cart_id"].nunique()
    taux_acceptation = (len(pay_paid) / len(df_pay)) * 100

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("CA total des commandes", f"{ca_commandes:,.2f} €")
    col2.metric("Encaissements réels (PAID)", f"{ca_encaisse:,.2f} €")
    col3.metric("Paniers distincts", f"{nb_paniers}")
    col4.metric("Taux d'acceptation", f"{taux_acceptation:.1f} %")

    st.divider()
    fig_mois = px.line(
        pay_paid.groupby("mois", as_index=False)["amount"].sum(),
        x="mois", y="amount", markers=True,
        title="Évolution mensuelle des encaissements PAID (€)",
        labels={"mois": "Mois", "amount": "Montant encaissé (€)"}
    )
    st.plotly_chart(fig_mois, use_container_width=True)

# --- VUE 2 : CATÉGORIES & TOP 10 CLIENTS ---
elif page == "Analyse des ventes & Clients":
    col_g, col_d = st.columns(2)

    with col_g:
        ca_cat = (
            df_cmd.groupby("category", as_index=False)["discounted_line_total"]
            .sum()
            .sort_values("discounted_line_total", ascending=True)
        )
        fig_cat = px.bar(
            ca_cat, x="discounted_line_total", y="category", orientation="h",
            title="Chiffre d'affaires par catégorie (€)",
            labels={"discounted_line_total": "CA (€)", "category": "Catégorie"}
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with col_d:
        top10 = (
            pay_paid.groupby("user_id_pseudo", as_index=False)["amount"]
            .sum()
            .sort_values("amount", ascending=True)
            .tail(10)
        )
        fig_top = px.bar(
            top10, x="amount", y="user_id_pseudo", orientation="h",
            title="Top 10 clients pseudonymisés (PAID)",
            labels={"amount": "Total payé (€)", "user_id_pseudo": "Client (HMAC)"}
        )
        st.plotly_chart(fig_top, use_container_width=True)

# --- VUE 3 : STATUTS DE PAIEMENT & EXPLORATION ---
else:
    repartition = df_pay.groupby("payment_status", as_index=False).agg(
        Nombre=("payment_id", "count"),
        Montant_Total=("amount", "sum")
    )
    fig_pie = px.pie(
        repartition, names="payment_status", values="Nombre",
        title="Répartition des tentatives de paiement par statut"
    )
    st.plotly_chart(fig_pie, use_container_width=True)

    st.subheader("Exploration des paiements pseudonymisés")
    statut_filtre = st.multiselect(
        "Filtrer par statut :", df_pay["payment_status"].unique(),
        default=list(df_pay["payment_status"].unique())
    )
    st.dataframe(df_pay[df_pay["payment_status"].isin(statut_filtre)], use_container_width=True)