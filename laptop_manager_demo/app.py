import os
from dotenv import load_dotenv
import pandas as pd
import streamlit as st
from database import add_laptop, get_all_laptops, get_laptop_by_tag, init_db, update_laptop_status
from qr_utils import generate_asset_qr

load_dotenv()
init_db()

st.set_page_config(
    page_title=os.getenv("APP_NAME", "Assets Management par LCH"),
    layout="wide",
)
st.title(f"💻 {os.getenv('APP_NAME', 'Assets Management par LCH')}")

tab_scan, tab_add, tab_list = st.tabs(
    ["🔍 Scanner / Réceptionner", "➕ Ajouter un Laptop", "📋 Inventaire complet"]
)

with tab_scan:
    st.subheader("Réception ou mise à jour par scan")
    st.caption(
        "Placez le curseur dans le champ ci-dessous et scannez le QR Code avec votre lecteur."
    )

    scanned_tag = st.text_input(
        "Code Asset (ex: LAP-001)", key="scan_input"
    ).strip()

    if scanned_tag:
        laptop = get_laptop_by_tag(scanned_tag)
        if laptop:
            st.success(
                f"Machine trouvée : **{laptop['brand']} {laptop['model']}** (S/N: {laptop['serial_number']})"
            )
            statuses = ["En stock", "Attribué", "En réparation", "Réceptionné"]
            default_idx = statuses.index(laptop["status"]) if laptop["status"] in statuses else 0
            with st.form("update_form"):
                new_status = st.selectbox("Nouveau statut", statuses, index=default_idx)
                new_user = st.text_input("Attribué à", value=laptop["assigned_to"] or "")
                if st.form_submit_button("Mettre à jour la fiche"):
                    update_laptop_status(scanned_tag, new_status, new_user)
                    st.toast("Statut mis à jour !")
                    st.rerun()
        else:
            st.error(f"Aucun équipement trouvé pour le code : {scanned_tag}")

with tab_add:
    st.subheader("Enregistrer un nouvel équipement")
    with st.form("add_laptop_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            asset_tag = st.text_input(
                "Identifiant unique (Asset Tag)*", placeholder="LAP-2026-001"
            ).strip()
            brand = st.text_input("Marque*", placeholder="Lenovo, Dell, Apple...")
            model = st.text_input("Modèle*", placeholder="ThinkPad T14")
        with col2:
            serial_number = st.text_input("Numéro de série*").strip()
            assigned_to = st.text_input("Utilisateur attribué (optionnel)")
            status = st.selectbox(
                "Statut initial", ["En stock", "Attribué", "En commande"]
            )

        submitted = st.form_submit_button("Enregistrer et générer le QR Code")
        if submitted:
            if asset_tag and brand and model and serial_number:
                try:
                    add_laptop(
                        asset_tag,
                        brand,
                        model,
                        serial_number,
                        assigned_to,
                        status,
                    )
                    qr_path = generate_asset_qr(asset_tag)
                    st.success(f"Laptop {asset_tag} enregistré avec succès !")
                    st.image(
                        qr_path, caption=f"QR Code : {asset_tag}", width=200
                    )
                except Exception as e:
                    st.error(
                        f"Erreur (doublon probable d'Asset Tag ou N° de série) : {e}"
                    )
            else:
                st.warning("Veuillez remplir tous les champs obligatoires (*).")

with tab_list:
    st.subheader("État du parc")
    rows = get_all_laptops()
    if rows:
        df = pd.DataFrame([dict(r) for r in rows])
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Aucun laptop enregistré pour le moment.")import os
from dotenv import load_dotenv
import pandas as pd
import streamlit as st
from database import add_laptop, get_all_laptops, get_laptop_by_tag, init_db, update_laptop_status
from qr_utils import generate_asset_qr

load_dotenv()
init_db()

st.set_page_config(
    page_title=os.getenv("APP_NAME", "Assets Management par LCH"),
    layout="wide",
)
st.title(f"💻 {os.getenv('APP_NAME', 'Assets Management par LCH For assets recovering method / Frederic and Philippe')}")

tab_scan, tab_add, tab_list = st.tabs(
    ["🔍 Scanner / Réceptionner", "➕ Ajouter un Laptop", "📋 Inventaire complet"]
)

with tab_scan:
    st.subheader("Réception ou mise à jour par scan")
    st.caption(
        "Placez le curseur dans le champ ci-dessous et scannez le QR Code avec votre lecteur."
    )

    scanned_tag = st.text_input(
        "Code Asset (ex: LAP-001)", key="scan_input"
    ).strip()

    if scanned_tag:
        laptop = get_laptop_by_tag(scanned_tag)
        if laptop:
            st.success(
                f"Machine trouvée : **{laptop['brand']} {laptop['model']}** (S/N: {laptop['serial_number']})"
            )
            statuses = ["En stock", "Attribué", "En réparation", "Réceptionné"]
            default_idx = statuses.index(laptop["status"]) if laptop["status"] in statuses else 0
            with st.form("update_form"):
                new_status = st.selectbox("Nouveau statut", statuses, index=default_idx)
                new_user = st.text_input("Attribué à", value=laptop["assigned_to"] or "")
                if st.form_submit_button("Mettre à jour la fiche"):
                    update_laptop_status(scanned_tag, new_status, new_user)
                    st.toast("Statut mis à jour !")
                    st.rerun()
        else:
            st.error(f"Aucun équipement trouvé pour le code : {scanned_tag}")

with tab_add:
    st.subheader("Enregistrer un nouvel équipement")
    with st.form("add_laptop_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            asset_tag = st.text_input(
                "Identifiant unique (Asset Tag)*", placeholder="LAP-2026-001"
            ).strip()
            brand = st.text_input("Marque*", placeholder="Lenovo, Dell, Apple...")
            model = st.text_input("Modèle*", placeholder="ThinkPad T14")
        with col2:
            serial_number = st.text_input("Numéro de série*").strip()
            assigned_to = st.text_input("Utilisateur attribué (optionnel)")
            status = st.selectbox(
                "Statut initial", ["En stock", "Attribué", "En commande"]
            )

        submitted = st.form_submit_button("Enregistrer et générer le QR Code")
        if submitted:
            if asset_tag and brand and model and serial_number:
                try:
                    add_laptop(
                        asset_tag,
                        brand,
                        model,
                        serial_number,
                        assigned_to,
                        status,
                    )
                    qr_path = generate_asset_qr(asset_tag)
                    st.success(f"Laptop {asset_tag} enregistré avec succès !")
                    st.image(
                        qr_path, caption=f"QR Code : {asset_tag}", width=200
                    )
                except Exception as e:
                    st.error(
                        f"Erreur (doublon probable d'Asset Tag ou N° de série) : {e}"
                    )
            else:
                st.warning("Veuillez remplir tous les champs obligatoires (*).")

with tab_list:
    st.subheader("État du parc")
    rows = get_all_laptops()
    if rows:
        df = pd.DataFrame([dict(r) for r in rows])
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Aucun laptop enregistré pour le moment.")
