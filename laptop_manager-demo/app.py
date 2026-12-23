from datetime import datetime, timezone
import hashlib
import io
import os
import secrets
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
import pandas as pd
import qrcode
from sqlalchemy import text
import streamlit as st

from database import (
    add_laptop,
    get_all_laptops,
    get_laptop_by_tag,
    init_db,
    update_laptop_status,
)
from qr_utils import build_asset_url, generate_asset_qr

load_dotenv()
init_db()

SECRET_SALT = os.getenv("PROOF_SECRET_SALT", "LCH-ASSETS-2026-SALT")
STATUS_OPTIONS = ["En stock", "Attribué", "En commande", "Restitué"]


def _get_conn():
    return st.connection("postgresql", type="sql")


def _get_secret_or_env(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def init_proof_table():
    conn = _get_conn()
    with conn.engine.begin() as s:
        s.execute(
            text("""
                CREATE TABLE IF NOT EXISTS asset_proof_logs (
                    id SERIAL PRIMARY KEY,
                    receipt_code TEXT UNIQUE NOT NULL,
                    asset_tag TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    condition_check TEXT NOT NULL,
                    accessories_ok TEXT NOT NULL,
                    actor_name TEXT NOT NULL,
                    timestamp_paris TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    proof_hash TEXT NOT NULL
                )
            """)
        )


def get_all_proofs():
    conn = _get_conn()
    df = conn.query(
        "SELECT * FROM asset_proof_logs ORDER BY id DESC",
        ttl=0,
    )
    return df.to_dict(orient="records")


def compute_proof(asset_tag: str, action_type: str, condition_check: str, actor_name: str):
    now_utc = datetime.now(timezone.utc)
    now_paris = now_utc.astimezone(ZoneInfo("Europe/Paris"))

    ts_utc = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_paris = now_paris.strftime("%d/%m/%Y %H:%M:%S %Z")

    raw_payload = f"{SECRET_SALT}|{asset_tag}|{action_type}|{condition_check}|{actor_name}|{ts_utc}"
    full_hash = hashlib.sha256(raw_payload.encode("utf-8")).hexdigest()
    receipt_code = f"LCH-{now_paris.strftime('%Y%m%d-%H%M%S')}-{full_hash[:6].upper()}"

    return receipt_code, ts_paris, ts_utc, full_hash


def build_proof_qr_bytes(receipt_code: str, asset_tag: str, action_type: str) -> bytes:
    action_slug = "restituer" if action_type == "Restitué" else "garder"
    base_url = _get_secret_or_env("APP_BASE_URL", "https://laptopmanager-sopassetts.streamlit.app").rstrip("/")
    from urllib.parse import urlencode

    qr_url = f"{base_url}/?{urlencode({'asset': asset_tag, 'action': action_slug, 'receipt': receipt_code})}"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def save_proof_log(
    receipt_code: str,
    asset_tag: str,
    action_type: str,
    condition_check: str,
    accessories_ok: str,
    actor_name: str,
    ts_paris: str,
    ts_utc: str,
    proof_hash: str,
):
    conn = _get_conn()
    with conn.engine.begin() as s:
        s.execute(
            text("""
                INSERT INTO asset_proof_logs (
                    receipt_code, asset_tag, action_type, condition_check,
                    accessories_ok, actor_name, timestamp_paris, timestamp_utc, proof_hash
                ) VALUES (
                    :receipt_code, :asset_tag, :action_type, :condition_check,
                    :accessories_ok, :actor_name, :timestamp_paris, :timestamp_utc, :proof_hash
                )
            """),
            {
                "receipt_code": receipt_code,
                "asset_tag": asset_tag,
                "action_type": action_type,
                "condition_check": condition_check,
                "accessories_ok": accessories_ok,
                "actor_name": actor_name,
                "timestamp_paris": ts_paris,
                "timestamp_utc": ts_utc,
                "proof_hash": proof_hash,
            },
        )


@st.dialog("🔄 Restitution d'équipement")
def open_restitution_popup(laptop: dict):
    asset_tag = laptop["asset_tag"]
    current_assignee = laptop.get("assigned_to") or ""

    st.write(
        f"**Équipement :** `{asset_tag}` — {laptop['brand']} {laptop['model']} "
        f"(Statut actuel : **{laptop['status']}**)"
    )

    actor_name = st.text_input(
        "Collaborateur qui restitue*",
        value=current_assignee,
        placeholder="Prénom Nom",
    ).strip()
    condition_check = st.selectbox(
        "État du matériel*",
        ["Conforme / Bon état", "Usure normale", "Endommagé / À vérifier"],
    )
    accessories_ok = st.selectbox(
        "Accessoires*",
        ["Chargeur rendu / présent", "Chargeur manquant", "Non applicable"],
    )

    col_confirm, col_cancel = st.columns(2)
    with col_confirm:
        confirmed = st.button(
            "Confirmer la restitution", type="primary", use_container_width=True
        )
    with col_cancel:
        if st.button("Annuler", use_container_width=True):
            st.rerun()

    if confirmed:
        if not actor_name:
            st.warning("Veuillez saisir le nom du collaborateur.")
            return

        receipt_code, ts_paris, ts_utc, full_hash = compute_proof(
            asset_tag, "Restitué", condition_check, actor_name
        )
        save_proof_log(
            receipt_code,
            asset_tag,
            "Restitué",
            condition_check,
            accessories_ok,
            actor_name,
            ts_paris,
            ts_utc,
            full_hash,
        )
        update_laptop_status(asset_tag, "Restitué", "")
        st.session_state["restitution_toast"] = (
            f"{asset_tag} marqué comme **Restitué** (Réf: {receipt_code})."
        )
        st.rerun()


init_proof_table()

st.set_page_config(
    page_title=os.getenv("APP_NAME", "Assets Management par LCH"),
    layout="wide",
)
st.title(f"💻 {os.getenv('APP_NAME', 'Assets Management Demo site')}")

# Lecture des paramètres passés par le scan QR (ex: ?asset=S119&action=restituer)
qp_asset = st.query_params.get("asset", "").strip()
qp_action = st.query_params.get("action", "").strip().lower()
qp_receipt = st.query_params.get("receipt", "").strip()

if qp_asset and st.session_state.get("last_qp_asset") != qp_asset:
    st.session_state["scan_input"] = qp_asset
    st.session_state["last_qp_asset"] = qp_asset

if "restitution_toast" in st.session_state:
    st.success(st.session_state.pop("restitution_toast"))

if qp_receipt:
    st.caption(f"Référence de preuve détectée via QR : `{qp_receipt}`")

tab_scan, tab_add, tab_list = st.tabs(
    ["🔍 Scanner / Réceptionner", "➕ Ajouter un Laptop", "📋 Inventaire & Preuves"]
)

with tab_scan:
    st.subheader("Réception ou validation horodatée par scan")
    st.caption(
        "Placez le curseur dans le champ ci-dessous ou ouvrez directement le lien issu du QR Code."
    )

    scanned_tag = st.text_input(
        "Code Asset (ex: LAP-001)", key="scan_input"
    ).strip()

    if scanned_tag:
        laptop = get_laptop_by_tag(scanned_tag)
        if laptop:
            st.success(
                f"Machine trouvée : **{laptop['brand']} {laptop['model']}** "
                f"(S/N : `{laptop['serial_number']}` — Statut actuel : **{laptop['status']}**)"
            )

            captcha_key = f"captcha_code_{scanned_tag}"
            if captcha_key not in st.session_state:
                st.session_state[captcha_key] = secrets.token_hex(2).upper()

            expected_code = st.session_state[captcha_key]
            default_action_idx = 0 if qp_action == "restituer" else 1 if qp_action == "garder" else 0

            with st.form(f"proof_form_{scanned_tag}"):
                st.markdown("### 🛡️ Questionnaire de preuve horodatée (Restitué / Gardé)")

                col1, col2 = st.columns(2)
                with col1:
                    action_type = st.radio(
                        "Mouvement constaté*",
                        ["Restitué", "Gardé"],
                        index=default_action_idx,
                        horizontal=True,
                    )
                    condition_check = st.selectbox(
                        "État du matériel*",
                        ["Conforme / Bon état", "Usure normale", "Endommagé / À vérifier"],
                    )
                with col2:
                    accessories_ok = st.selectbox(
                        "Accessoires*",
                        ["Chargeur rendu / présent", "Chargeur manquant", "Non applicable"],
                    )
                    actor_name = st.text_input(
                        "Nom du collaborateur / déclarant*",
                        value=laptop["assigned_to"] or "",
                    ).strip()

                st.info(f"Captcha de validation humaine : **`{expected_code}`**")
                user_code = st.text_input(
                    "Recopiez le code ci-dessus pour générer le QR Code de preuve*"
                ).strip().upper()

                submitted = st.form_submit_button("Valider et générer la preuve QR")

                if submitted:
                    if not actor_name:
                        st.warning("Veuillez renseigner le nom du collaborateur / déclarant.")
                    elif user_code != expected_code:
                        st.error("Code captcha incorrect. Un nouveau code a été généré.")
                        st.session_state[captcha_key] = secrets.token_hex(2).upper()
                        st.rerun()
                    else:
                        receipt_code, ts_paris, ts_utc, full_hash = compute_proof(
                            scanned_tag, action_type, condition_check, actor_name
                        )
                        save_proof_log(
                            receipt_code,
                            scanned_tag,
                            action_type,
                            condition_check,
                            accessories_ok,
                            actor_name,
                            ts_paris,
                            ts_utc,
                            full_hash,
                        )

                        new_status = "Restitué" if action_type == "Restitué" else "Attribué"
                        new_assignee = "" if action_type == "Restitué" else actor_name
                        update_laptop_status(scanned_tag, new_status, new_assignee)

                        qr_bytes = build_proof_qr_bytes(receipt_code, scanned_tag, action_type)
                        st.session_state[f"last_proof_{scanned_tag}"] = {
                            "receipt_code": receipt_code,
                            "asset_tag": scanned_tag,
                            "action_type": action_type,
                            "condition_check": condition_check,
                            "accessories_ok": accessories_ok,
                            "actor_name": actor_name,
                            "ts_paris": ts_paris,
                            "ts_utc": ts_utc,
                            "full_hash": full_hash,
                            "qr_bytes": qr_bytes,
                            "qr_url": build_asset_url(
                                scanned_tag,
                                action="restituer" if action_type == "Restitué" else "garder",
                                receipt=receipt_code,
                            ),
                        }
                        st.session_state[captcha_key] = secrets.token_hex(2).upper()
                        st.rerun()

            last_proof = st.session_state.get(f"last_proof_{scanned_tag}")
            if last_proof:
                st.success(f"Preuve horodatée enregistrée : **{last_proof['receipt_code']}**")
                st.caption(f"Lien encodé dans le QR : `{last_proof['qr_url']}`")
                c_qr, c_txt = st.columns([1, 2])
                with c_qr:
                    st.image(
                        last_proof["qr_bytes"],
                        caption=f"Récépissé {last_proof['receipt_code']}",
                        width=210,
                    )
                    st.download_button(
                        label="⬇️ Télécharger le QR de preuve (PNG)",
                        data=last_proof["qr_bytes"],
                        file_name=f"{last_proof['receipt_code']}.png",
                        mime="image/png",
                    )
                with c_txt:
                    st.code(
                        f"CERTIFICAT D'HORODATAGE — ASSETS MANAGEMENT PAR LCH\n"
                        f"Software CHATENET'Software International\n"
                        f"Référence   : {last_proof['receipt_code']}\n"
                        f"Asset Tag   : {last_proof['asset_tag']}\n"
                        f"Action      : {last_proof['action_type']} ({last_proof['condition_check']} | {last_proof['accessories_ok']})\n"
                        f"Déclarant   : {last_proof['actor_name']}\n"
                        f"Horodatage  : {last_proof['ts_paris']} (UTC: {last_proof['ts_utc']})\n"
                        f"Empreinte   : {last_proof['full_hash']}",
                        language="text",
                    )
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
            status = st.selectbox("Statut initial", STATUS_OPTIONS)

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
                    st.caption(f"URL encodée : `{build_asset_url(asset_tag)}`")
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

        st.markdown("#### Restitution rapide par pop-up")
        tags = [r["asset_tag"] for r in rows]
        selected_tag = st.selectbox(
            "Choisir un équipement", tags, key="popup_restitution_tag"
        )
        selected_laptop = next(
            (r for r in rows if r["asset_tag"] == selected_tag), None
        )
        if selected_laptop and st.button("🔄 Ouvrir la pop-up de restitution"):
            open_restitution_popup(selected_laptop)
    else:
        st.info("Aucun laptop enregistré pour le moment.")

    st.divider()
    st.subheader("Journal des preuves horodatées (Restitué / Gardé)")
    proofs = get_all_proofs()
    if proofs:
        df_proofs = pd.DataFrame([dict(p) for p in proofs])
        st.dataframe(df_proofs, use_container_width=True)
    else:
        st.info("Aucune preuve horodatée enregistrée pour le moment.")

st.divider()
st.markdown(
    "<div style='text-align: center; color: #888888; font-size: 0.85rem;'>"
    "Software CHATENET'Software International"
    "</div>",
    unsafe_allow_html=True,
)
