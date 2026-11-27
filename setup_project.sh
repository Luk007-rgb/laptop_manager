'' pour installer le projet type 
chmod +x setup_laptop_manager.sh
lancer ./setup_laptop_manager.sh''

#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="laptop_manager"
VENV_DIR="${PROJECT_DIR}/.venv"

mkdir -p "${PROJECT_DIR}/qrcodes"

python3 - <<'PYEOF'
from pathlib import Path

root = Path("laptop_manager")
root.mkdir(parents=True, exist_ok=True)
(root / "qrcodes").mkdir(exist_ok=True)

files = {
    ".env": """APP_NAME="Laptop Fleet Manager"
DB_PATH="parc_laptops.db"
QR_OUTPUT_DIR="qrcodes"
BASE_URL="http://localhost:8501"
""",
    ".gitignore": """# Environnement virtuel
.venv/
venv/
env/

# Fichiers Python compiles
__pycache__/
*.py[cod]
*$py.class

# Variables d'environnement et secrets
.env
.streamlit/secrets.toml

# Base de donnees et fichiers generes
*.db
*.sqlite3
qrcodes/

# Editeurs
.vscode/
*.sublime-project
*.sublime-workspace
""",
    "README.md": """# Laptop Fleet Manager

Application locale en Python permettant de gerer un parc d'ordinateurs portables, d'enregistrer leurs mouvements et de generer des QR Codes d'identification a scanner lors de la reception.

## Fonctionnalites
- Ajout et suivi des equipements (Marque, Modele, Numero de serie, Utilisateur, Statut).
- Generation automatique d'un QR Code unique par machine.
- Recherche rapide par scan (lecteur douchette USB ou saisie de l'ID).

## Installation

1. Creer et activer l'environnement virtuel :
   python3 -m venv .venv
   source .venv/bin/activate

2. Installer les dependances :
   pip install -r requirements.txt

3. Lancer l'application :
   streamlit run app.py
""",
    "requirements.txt": """streamlit
pandas
qrcode[pil]
python-dotenv
""",
    "database.py": """import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "parc_laptops.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(\"\"\"
            CREATE TABLE IF NOT EXISTS laptops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_tag TEXT UNIQUE NOT NULL,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                serial_number TEXT UNIQUE NOT NULL,
                assigned_to TEXT,
                status TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        \"\"\")


def add_laptop(asset_tag, brand, model, serial_number, assigned_to, status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            \"\"\"
            INSERT INTO laptops (asset_tag, brand, model, serial_number, assigned_to, status)
            VALUES (?, ?, ?, ?, ?, ?)
            \"\"\",
            (asset_tag, brand, model, serial_number, assigned_to, status),
        )


def get_all_laptops():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM laptops ORDER BY updated_at DESC"
        ).fetchall()


def get_laptop_by_tag(asset_tag):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM laptops WHERE asset_tag = ?", (asset_tag,)
        ).fetchone()


def update_laptop_status(asset_tag, new_status, assigned_to):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            \"\"\"
            UPDATE laptops
            SET status = ?, assigned_to = ?, updated_at = CURRENT_TIMESTAMP
            WHERE asset_tag = ?
            \"\"\",
            (new_status, assigned_to, asset_tag),
        )
""",
    "qr_utils.py": """import os
import qrcode
from dotenv import load_dotenv

load_dotenv()
QR_DIR = os.getenv("QR_OUTPUT_DIR", "qrcodes")


def generate_asset_qr(asset_tag: str) -> str:
    os.makedirs(QR_DIR, exist_ok=True)
    file_path = os.path.join(QR_DIR, f"{asset_tag}.png")

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(asset_tag)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(file_path)
    return file_path
""",
    "app.py": """import os
from dotenv import load_dotenv
import pandas as pd
import streamlit as st
from database import add_laptop, get_all_laptops, get_laptop_by_tag, init_db, update_laptop_status
from qr_utils import generate_asset_qr

load_dotenv()
init_db()

st.set_page_config(page_title=os.getenv("APP_NAME", "Laptop Fleet Manager"), layout="wide")
st.title(f"💻 {os.getenv('APP_NAME', 'Laptop Fleet Manager')}")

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
"""
}

for name, content in files.items():
    (root / name).write_text(content, encoding="utf-8")
PYEOF

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/pip" install --upgrade pip
"${VENV_DIR}/bin/pip" install -r "${PROJECT_DIR}/requirements.txt"

echo "Arborescence '${PROJECT_DIR}/' créée et dépendances installées dans '${VENV_DIR}'."
echo "Pour lancer l'application :"
echo "  cd ${PROJECT_DIR} && source .venv/bin/activate && streamlit run app.py"
