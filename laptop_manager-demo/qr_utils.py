import os
from urllib.parse import urlencode
import qrcode
from dotenv import load_dotenv

load_dotenv()

QR_DIR = os.getenv("QR_OUTPUT_DIR", "qrcodes")
DEFAULT_APP_URL = "https://laptopmanager-sopassetts.streamlit.app"


def get_app_base_url() -> str:
    url = os.getenv("APP_BASE_URL", DEFAULT_APP_URL).strip()
    return url.rstrip("/")


def build_asset_url(asset_tag: str, action: str | None = None, receipt: str | None = None) -> str:
    params = {"asset": asset_tag}
    if action:
        params["action"] = action
    if receipt:
        params["receipt"] = receipt
    return f"{get_app_base_url()}/?{urlencode(params)}"


def generate_asset_qr(asset_tag: str, action: str | None = None) -> str:
    os.makedirs(QR_DIR, exist_ok=True)
    file_path = os.path.join(QR_DIR, f"{asset_tag}.png")

    payload = build_asset_url(asset_tag, action=action)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(file_path)
    return file_path
