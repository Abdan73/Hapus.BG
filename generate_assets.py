#!/usr/bin/env python3
"""
HapusBG GitHub Assets & Edge Color Detector
- Menghasilkan ikon PWA PNG (192, 512, maskable, apple-touch-icon, favicon.ico)
- Menghasilkan manifest.json dan sw.js statis untuk GitHub Pages
- Mendeteksi warna latar belakang dari tepi/sudut gambar & membersihkan halo/serabut
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Iterable, Tuple

from PIL import Image, ImageDraw, ImageFilter

RGB = Tuple[int, int, int]


def draw_eraser_icon(size: int, maskable: bool = False) -> Image.Image:
    """Menggambar ikon penghapus pensil (hapus.bg) tajam ke kanvas RGBA."""
    scale_factor = 4
    hi = size * scale_factor
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bg_color = (37, 99, 235, 255)  # #2563eb
    if maskable:
        draw.rectangle([0, 0, hi, hi], fill=bg_color)
    else:
        radius = int(hi * 0.22)
        draw.rounded_rectangle([0, 0, hi, hi], radius=radius, fill=bg_color)

    # Highlight halus di atas
    overlay = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    o_draw = ImageDraw.Draw(overlay)
    for y in range(hi // 2):
        alpha = int(38 * (1 - (y / (hi / 2))))
        o_draw.line([(0, y), (hi, y)], fill=(255, 255, 255, alpha))
    img = Image.alpha_composite(img, overlay)

    # Gambar ikon penghapus miring (safe-zone maskable lebih kecil)
    pad = hi * (0.24 if maskable else 0.19)
    box_w = hi - 2 * pad
    stroke = max(4, int(hi * (0.055 if maskable else 0.065)))

    icon_layer = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    i_draw = ImageDraw.Draw(icon_layer)

    # Badan penghapus (poligon miring)
    cx, cy = hi * 0.52, hi * 0.50
    body_w = box_w * 0.72
    body_h = box_w * 0.34
    angle = math.radians(-42)

    def rot(px: float, py: float) -> Tuple[float, float]:
        rx = px * math.cos(angle) - py * math.sin(angle) + cx
        ry = px * math.sin(angle) + py * math.cos(angle) + cy
        return (rx, ry)

    pts = [
        rot(-body_w / 2, -body_h / 2),
        rot(body_w / 2, -body_h / 2),
        rot(body_w / 2, body_h / 2),
        rot(-body_w / 2, body_h / 2),
    ]
    i_draw.polygon(pts, fill=(255, 255, 255, 255))

    # Garis pemisah ujung penghapus
    seam_start = rot(body_w * 0.16, -body_h / 2)
    seam_end = rot(body_w * 0.16, body_h / 2)
    i_draw.line([seam_start, seam_end], fill=(37, 99, 235, 255), width=max(3, stroke // 2))

    # Garis alas horizontal di bawah
    base_y = hi * (0.76 if maskable else 0.79)
    i_draw.rounded_rectangle(
        [pad * 0.95, base_y, hi - pad * 0.95, base_y + stroke * 0.9],
        radius=stroke // 2,
        fill=(255, 255, 255, 255),
    )

    img = Image.alpha_composite(img, icon_layer)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def write_pwa_assets(out_dir: Path) -> None:
    """Membuat ikon PNG, favicon.ico, manifest.json, dan sw.js di folder output."""
    out_dir.mkdir(parents=True, exist_ok=True)

    icon_192 = draw_eraser_icon(192, maskable=False)
    icon_192_mask = draw_eraser_icon(192, maskable=True)
    icon_512 = draw_eraser_icon(512, maskable=False)
    icon_512_mask = draw_eraser_icon(512, maskable=True)
    apple_180 = draw_eraser_icon(180, maskable=False)

    icon_192.save(out_dir / "icon-192.png", optimize=True)
    icon_192_mask.save(out_dir / "icon-192-maskable.png", optimize=True)
    icon_512.save(out_dir / "icon-512.png", optimize=True)
    icon_512_mask.save(out_dir / "icon-512-maskable.png", optimize=True)
    apple_180.save(out_dir / "apple-touch-icon.png", optimize=True)

    icon_192.resize((64, 64), Image.Resampling.LANCZOS).save(
        out_dir / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64)],
    )

    manifest = {
        "name": "HapusBG Gratis — Hapus Background Foto",
        "short_name": "HapusBG",
        "description": "Hapus background foto otomatis gratis, privat, dan cepat langsung di browser.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "portrait-primary",
        "background_color": "#0f172a",
        "theme_color": "#2563eb",
        "icons": [
            {"src": "./icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "./icon-192-maskable.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
            {"src": "./icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "./icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    sw_js = """const CACHE_NAME = 'hapusbg-ghpages-v1';
const ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './favicon.ico',
  './apple-touch-icon.png',
  './icon-192.png',
  './icon-192-maskable.png',
  './icon-512.png',
  './icon-512-maskable.png'
];

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS).catch(() => {}))
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
"""
    (out_dir / "sw.js").write_text(sw_js, encoding="utf-8")


def detect_background_colors(img: Image.Image, top_n: int = 3, bucket: int = 16) -> list[str]:
    """Membaca piksel pinggiran/sudut gambar untuk mendeteksi warna background dominan."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    samples: list[RGB] = []

    border = max(2, min(w, h) // 40)
    for x in range(0, w, max(1, w // 120)):
        for offset in range(border):
            samples.append(px[x, offset])
            samples.append(px[x, h - 1 - offset])
    for y in range(0, h, max(1, h // 120)):
        for offset in range(border):
            samples.append(px[offset, y])
            samples.append(px[w - 1 - offset, y])

    buckets = Counter(
        (
            min(255, (r // bucket) * bucket + bucket // 2),
            min(255, (g // bucket) * bucket + bucket // 2),
            min(255, (b // bucket) * bucket + bucket // 2),
        )
        for r, g, b in samples
    )
    return [
        f"#{r:02x}{g:02x}{b:02x}"
        for (r, g, b), _ in buckets.most_common(top_n)
    ]


def hex_to_rgb(hex_color: str) -> RGB:
    c = hex_color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def remove_color_and_clean_edges(
    img: Image.Image,
    target_hex: str,
    tolerance: float = 38.0,
    trim_alpha: int = 35,
    feather_px: float = 1.0,
) -> Image.Image:
    """Menghapus warna target + defringe halo tepi agar tidak berserabut."""
    rgba = img.convert("RGBA")
    tr, tg, tb = hex_to_rgb(target_hex)
    soft_edge = max(12.0, tolerance * 0.45)

    pixels = list(rgba.getdata())
    out_pixels = []
    for r, g, b, a in pixels:
        dist = math.sqrt((r - tr) ** 2 + (g - tg) ** 2 + (b - tb) ** 2)
        if dist <= tolerance:
            out_pixels.append((r, g, b, 0))
        elif dist <= tolerance + soft_edge:
            factor = (dist - tolerance) / soft_edge
            new_a = int(round(a * factor))
            # Defringe ringan pada tepi semi-transparan
            nr = max(0, min(255, int(round(r + (r - tr) * 0.35))))
            ng = max(0, min(255, int(round(g + (g - tg) * 0.35))))
            nb = max(0, min(255, int(round(b + (b - tb) * 0.35))))
            out_pixels.append((nr, ng, nb, new_a))
        else:
            out_pixels.append((r, g, b, a))

    rgba.putdata(out_pixels)

    if feather_px > 0:
        alpha = rgba.split()[3].filter(ImageFilter.GaussianBlur(radius=feather_px))
        rgba.putalpha(alpha)

    # Trim serabut low-alpha
    pixels2 = list(rgba.getdata())
    trimmed = []
    for r, g, b, a in pixels2:
        if a <= trim_alpha:
            trimmed.append((r, g, b, 0))
        else:
            trimmed.append((r, g, b, a))
    rgba.putdata(trimmed)
    return rgba


def main() -> None:
    parser = argparse.ArgumentParser(description="HapusBG PWA asset builder & edge color remover")
    parser.add_argument("--out-dir", type=Path, default=Path("."), help="Folder output aset PWA")
    parser.add_argument("--detect-image", type=Path, help="Gambar untuk deteksi warna latar otomatis")
    parser.add_argument("--remove-bg", type=Path, help="Gambar input untuk dihapus background warnanya")
    parser.add_argument("--output", type=Path, help="File output PNG hasil hapus background")
    parser.add_argument("--tolerance", type=float, default=38.0, help="Toleransi warna (5-120)")
    parser.add_argument("--trim", type=int, default=35, help="Ambang pangkas serabut alpha (0-140)")
    parser.add_argument("--feather", type=float, default=1.0, help="Radius feather tepi (px)")
    args = parser.parse_args()

    write_pwa_assets(args.out_dir)
    print(f"[OK] Aset PWA & manifest.json/sw.js dibuat di: {args.out_dir.resolve()}")

    if args.detect_image:
        with Image.open(args.detect_image) as im:
            colors = detect_background_colors(im)
            print("Warna background terdeteksi:", json.dumps({"colors": colors}))

    if args.remove_bg:
        with Image.open(args.remove_bg) as im:
            colors = detect_background_colors(im, top_n=1)
            target = colors[0] if colors else "#ffffff"
            cleaned = remove_color_and_clean_edges(
                im,
                target_hex=target,
                tolerance=args.tolerance,
                trim_alpha=args.trim,
                feather_px=args.feather,
            )
            out_path = args.output or args.remove_bg.with_name(f"{args.remove_bg.stem}-nobg.png")
            cleaned.save(out_path, "PNG", optimize=True)
            print(f"[OK] Tersimpan: {out_path} (target warna: {target})")


if __name__ == "__main__":
    main()
