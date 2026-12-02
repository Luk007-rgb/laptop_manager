import io
import os
from pathlib import Path
from urllib.parse import quote

import qrcode

DEFAULT_APP_BASE_URL = "https://laptopmanager--yougetassets.streamlit.app/"
DEFAULT_QR_DIR = Path(os.getenv("QR_OUTPUT_DIR", "qr_codes"))


def build_asset_url(
    asset_tag: str,
    base_url: str = DEFAULT_APP_BASE_URL,
) -> str:
    clean_base = (base_url or DEFAULT_APP_BASE_URL).strip().rstrip("/")
    clean_tag = asset_tag.strip()
    return f"{clean_base}/?asset={quote(clean_tag)}"


def build_asset_qr_bytes(
    asset_tag: str,
    base_url: str = DEFAULT_APP_BASE_URL,
    box_size: int = 8,
    border: int = 2,
) -> bytes:
    target_url = build_asset_url(asset_tag, base_url=base_url)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_asset_qr(
    asset_tag: str,
    base_url: str = DEFAULT_APP_BASE_URL,
    output_dir: str | Path = DEFAULT_QR_DIR,
) -> str:
    clean_tag = asset_tag.strip()
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    qr_bytes = build_asset_qr_bytes(clean_tag, base_url=base_url)
    file_path = target_dir / f"QR_{clean_tag}.png"
    file_path.write_bytes(qr_bytes)
    return str(file_path)


def regenerate_all_asset_qrs(
    asset_tags: list[str] | tuple[str, ...],
    base_url: str = DEFAULT_APP_BASE_URL,
    output_dir: str | Path = DEFAULT_QR_DIR,
) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    seen: set[str] = set()

    for raw_tag in asset_tags:
        tag = (raw_tag or "").strip()
        if not tag or tag in seen:
            continue
        seen.add(tag)

        url = build_asset_url(tag, base_url=base_url)
        file_path = generate_asset_qr(tag, base_url=base_url, output_dir=output_dir)
        results.append(
            {
                "asset_tag": tag,
                "url": url,
                "file_path": file_path,
            }
        )

    return results
