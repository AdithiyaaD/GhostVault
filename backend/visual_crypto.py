import numpy as np
from PIL import Image, ImageDraw, ImageFont
import io
import os
from typing import Tuple

SECRET_W = 320
SECRET_H = 70

def _text_to_binary_bitmap(text: str) -> np.ndarray:
    img = Image.new("L", (SECRET_W, SECRET_H), 255)
    draw = ImageDraw.Draw(img)

    font = None
    font_paths = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/cour.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, 30)   
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    draw.text((8, 18), text, fill=0, font=font)   
    arr = np.array(img)
    return (arr < 128).astype(np.uint8)   

def generate_shares(password: str, cover_photo_bytes: bytes = None) -> Tuple[bytes, bytes]:
    secret_bitmap = _text_to_binary_bitmap(password)
    H, W = secret_bitmap.shape   

    share_a_bits = np.random.randint(0, 2, size=(H, W), dtype=np.uint8)
    share_b_bits = (share_a_bits ^ secret_bitmap).astype(np.uint8)

    if cover_photo_bytes:
        share_a_png = _embed_bits_in_photo(cover_photo_bytes, share_a_bits)
        share_b_png = _embed_bits_in_photo(cover_photo_bytes, share_b_bits)  
    else:
        share_a_png = _bits_to_noise_png(share_a_bits)
        share_b_png = _bits_to_noise_png(share_b_bits)

    return share_a_png, share_b_png

_EMBED_OFFSET_X = 10   
_EMBED_OFFSET_Y = 10


def _embed_bits_in_photo(photo_bytes: bytes, bits: np.ndarray) -> bytes:
    img = Image.open(io.BytesIO(photo_bytes)).convert("RGB")
    arr = np.array(img, dtype=np.uint8)

    H, W = bits.shape
    ox, oy = _EMBED_OFFSET_X, _EMBED_OFFSET_Y

    ph, pw = arr.shape[:2]
    if ph < oy + H or pw < ox + W:
        new_w = max(pw, ox + W + 10)
        new_h = max(ph, oy + H + 10)
        img = img.resize((new_w, new_h), Image.LANCZOS)
        arr = np.array(img, dtype=np.uint8)

    arr[oy:oy+H, ox:ox+W, 0] = (arr[oy:oy+H, ox:ox+W, 0] & 0xFE) | bits

    result_img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    result_img.save(buf, format="PNG")
    return buf.getvalue()


def extract_bits_from_photo(photo_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(photo_bytes)).convert("RGB")
    arr = np.array(img, dtype=np.uint8)
    ox, oy = _EMBED_OFFSET_X, _EMBED_OFFSET_Y
    H, W = SECRET_H, SECRET_W
    bits = arr[oy:oy+H, ox:ox+W, 0] & 0x01
    return bits.astype(np.uint8)


def reveal_secret_from_photo(share_a_bytes: bytes, share_b_bytes: bytes) -> bytes:
    share_a_bits = extract_bits_from_photo(share_a_bytes)
    share_b_bits = extract_bits_from_photo(share_b_bytes)   

    revealed = (share_a_bits ^ share_b_bits).astype(np.uint8)
    pixel_arr = ((1 - revealed) * 255).astype(np.uint8)
    result = Image.fromarray(pixel_arr, mode="L").resize(
        (SECRET_W * 4, SECRET_H * 4), Image.NEAREST
    )
    buf = io.BytesIO()
    result.save(buf, format="PNG")
    return buf.getvalue()


def reveal_secret(share_a_bytes: bytes, share_b_bytes: bytes) -> np.ndarray:
    def png_to_bitmap(data: bytes) -> np.ndarray:
        img = Image.open(io.BytesIO(data)).convert("L")
        arr = np.array(img)
        return (arr < 128).astype(np.uint8)

    a = png_to_bitmap(share_a_bytes)
    b = png_to_bitmap(share_b_bytes)
    if a.shape != b.shape:
        img_b = Image.fromarray(((1 - b) * 255).astype(np.uint8))
        img_b = img_b.resize((a.shape[1], a.shape[0]), Image.NEAREST)
        b = (np.array(img_b) < 128).astype(np.uint8)
    return a ^ b


def _bits_to_noise_png(bits: np.ndarray) -> bytes:
    pixel_arr = ((1 - bits) * 255).astype(np.uint8)
    img = Image.fromarray(pixel_arr, mode="L")
    img = img.resize((SECRET_W * 3, SECRET_H * 3), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()