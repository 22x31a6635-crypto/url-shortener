"""QR code generation."""
import io
import re

import qrcode
from qrcode.constants import ERROR_CORRECT_M

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def make_qr_png(url: str, color: str = "#000000") -> bytes:
    fill = color if HEX_RE.match(color or "") else "#000000"
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=10, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=fill, back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
