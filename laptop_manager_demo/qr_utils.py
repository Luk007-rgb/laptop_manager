import os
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
