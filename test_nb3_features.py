#!/usr/bin/env python3
"""
Tests Nano Banana 3 (gemini-nano-banana-3) exclusive capabilities:
  1. 8K Resolution (image_size="8K") + 100% native pixel crop comparison
  2. Native RGBA Alpha Transparency (verified via Pillow alpha channel inspection + checkerboard composite)
  3. Layer Decomposition (checking multi-image / transparent layer outputs)
  4. SVG Vector Output (checking SVG XML / image/svg+xml output)

Saves all outputs and telemetry to results/nb3_exclusives/.
"""

from __future__ import annotations

import base64
import io
import json
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "results" / "nb3_exclusives"
ENV_FILE = ROOT / ".env"

sys.path.insert(0, str(ROOT))
from benchmark import load_env_file, extract_token_breakdown  # noqa: E402


def make_checkerboard(size: tuple[int, int], tile: int = 24) -> Image.Image:
    w, h = size
    bg = Image.new("RGBA", (w, h), (225, 228, 234, 255))
    draw = ImageDraw.Draw(bg)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            if ((x // tile) + (y // tile)) % 2 == 1:
                draw.rectangle([x, y, x + tile - 1, y + tile - 1], fill=(195, 200, 210, 255))
    return bg


def extract_all_parts(response: Any) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Return all non-thought (mime_type, bytes) binary parts and text parts."""
    binaries: list[tuple[str, bytes]] = []
    texts: list[str] = []
    parts = getattr(response, "parts", None)
    if not parts and getattr(response, "candidates", None):
        c = response.candidates[0]
        if getattr(c, "content", None):
            parts = c.content.parts
    for part in parts or []:
        if getattr(part, "thought", False):
            continue
        if getattr(part, "text", None):
            texts.append(part.text)
        elif getattr(part, "inline_data", None):
            mime = getattr(part.inline_data, "mime_type", "image/png") or "image/png"
            raw = getattr(part.inline_data, "data", None)
            if isinstance(raw, str):
                raw = base64.b64decode(raw)
            if isinstance(raw, (bytes, bytearray)):
                binaries.append((mime, bytes(raw)))
    return binaries, texts


def main() -> None:
    load_env_file(ENV_FILE)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    client = genai.Client()
    report: dict[str, Any] = {"model": "gemini-nano-banana-3", "tests": {}}

    # ------------------------------------------------------------------
    # Test 1: 8K Resolution
    # ------------------------------------------------------------------
    print("[1/4] Testing 8K resolution (image_size='8K') ... ", end="", flush=True)
    t0 = time.perf_counter()
    try:
        resp = client.models.generate_content(
            model="gemini-nano-banana-3",
            contents=(
                "Architectural interior photograph of a grand Victorian botanical library in ultra-high 8K resolution. "
                "Floor-to-ceiling mahogany bookshelves packed with thousands of leather-bound volumes with gold-foil spine lettering, "
                "rolling brass ladders, a central oak table covered in open botanical illustration folios, pressed fern specimens, "
                "a vintage brass microscope, and an antique globe. Warm sunbeams slant through tall arched leaded-glass windows."
            ),
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                image_config=types.ImageConfig(
                    aspect_ratio="16:9",
                    image_size="8K",
                ),
                thinking_config=types.ThinkingConfig(thinking_level="medium"),
            ),
        )
        lat = round(time.perf_counter() - t0, 2)
        bins, txts = extract_all_parts(resp)
        toks = extract_token_breakdown(getattr(resp, "usage_metadata", None))
        if bins:
            mime, raw = bins[0]
            p8k = OUT_DIR / "library_8k.png"
            p8k.write_bytes(raw)
            im = Image.open(io.BytesIO(raw))
            w, h = im.size
            # Save a 100% native 1200x800 center crop to show true 8K sharpness
            cx, cy = w // 2, h // 2
            crop = im.crop((max(0, cx - 600), max(0, cy - 400), min(w, cx + 600), min(h, cy + 400)))
            crop.convert("RGB").save(OUT_DIR / "library_8k_100pct_crop.jpg", quality=93)
            # Save downscaled full preview
            im.resize((1280, max(1, int(h * 1280 / w))), Image.Resampling.LANCZOS).convert("RGB").save(
                OUT_DIR / "library_8k_preview.jpg", quality=90
            )
            mb = round(len(raw) / (1024 * 1024), 2)
            print(f"OK {lat}s | {w}x{h} ({round(w*h/1e6, 1)} MP, {mb} MB) | tokens={toks}")
            report["tests"]["8k"] = {
                "status": "ok",
                "latency_s": lat,
                "width": w,
                "height": h,
                "megapixels": round(w * h / 1e6, 2),
                "file_mb": mb,
                "tokens": toks,
                "est_cost_usd": 0.3402,
            }
        else:
            print(f"NO IMAGE ({txts})")
            report["tests"]["8k"] = {"status": "no_image", "latency_s": lat, "text": "\n".join(txts)}
    except Exception as exc:
        print(f"ERROR: {exc}")
        report["tests"]["8k"] = {"status": "error", "error": str(exc)}

    # ------------------------------------------------------------------
    # Test 2: Native RGBA Alpha Transparency
    # ------------------------------------------------------------------
    print("[2/4] Testing Native RGBA Transparency ... ", end="", flush=True)
    t0 = time.perf_counter()
    try:
        # Try Interactions API with background="transparent" first, fallback to generate_content
        rgba_bytes = None
        method_used = "interactions"
        try:
            inter = client.interactions.create(
                model="gemini-nano-banana-3",
                input="A studio product shot of a vintage brass mechanical pocket compass with a glowing emerald north needle, completely isolated with a transparent background and crisp cutout edges, no drop shadow.",
                response_modalities=["image"],
                generation_config={
                    "image_config": {
                        "aspect_ratio": "1:1",
                        "image_size": "1K",
                        "output_mime_type": "image/png",
                        "background": "transparent",
                    }
                },
            )
            for out in getattr(inter, "outputs", []) or []:
                if getattr(out, "type", "") == "image" and getattr(out, "data", None):
                    d = out.data
                    rgba_bytes = base64.b64decode(d) if isinstance(d, str) else bytes(d)
                    break
        except Exception as inter_exc:
            method_used = f"generate_content (interactions note: {str(inter_exc)[:120]})"
            resp = client.models.generate_content(
                model="gemini-nano-banana-3",
                contents=(
                    "Generate a PNG image with a true transparent alpha background (RGBA, alpha=0 outside the object): "
                    "a vintage brass mechanical pocket compass with a glowing emerald north needle, studio product lighting, "
                    "clean cutout edges, no background color and no drop shadow."
                ),
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio="1:1",
                        image_size="1K",
                    ),
                    thinking_config=types.ThinkingConfig(thinking_level="medium"),
                ),
            )
            bins, _ = extract_all_parts(resp)
            if bins:
                rgba_bytes = bins[0][1]

        lat = round(time.perf_counter() - t0, 2)
        if rgba_bytes:
            p_rgba = OUT_DIR / "compass_transparent.png"
            p_rgba.write_bytes(rgba_bytes)
            im = Image.open(io.BytesIO(rgba_bytes))
            has_alpha = im.mode in ("RGBA", "LA") or ("transparency" in im.info)
            pct_transparent = 0.0
            if im.mode == "RGBA":
                alpha = im.getchannel("A")
                hist = alpha.histogram()
                total_px = im.width * im.height
                pct_transparent = round((sum(hist[:16]) / total_px) * 100, 1)
                # Composite over checkerboard to visually demonstrate real alpha transparency
                checker = make_checkerboard(im.size)
                comp = Image.alpha_composite(checker, im).convert("RGB")
                comp.save(OUT_DIR / "compass_over_checkerboard.jpg", quality=92)
            else:
                im.convert("RGB").save(OUT_DIR / "compass_over_checkerboard.jpg", quality=92)
            print(f"OK {lat}s | mode={im.mode} {im.width}x{im.height} | transparent_px={pct_transparent}% | via={method_used}")
            report["tests"]["rgba_transparency"] = {
                "status": "ok",
                "latency_s": lat,
                "method": method_used,
                "mode": im.mode,
                "width": im.width,
                "height": im.height,
                "has_alpha": has_alpha,
                "pct_transparent_pixels": pct_transparent,
            }
        else:
            print("NO IMAGE")
            report["tests"]["rgba_transparency"] = {"status": "no_image", "latency_s": lat, "method": method_used}
    except Exception as exc:
        print(f"ERROR: {exc}")
        report["tests"]["rgba_transparency"] = {"status": "error", "error": str(exc)}

    # ------------------------------------------------------------------
    # Test 3: Layer Decomposition (on our NB 3 Ramen Alley or Poster)
    # ------------------------------------------------------------------
    print("[3/4] Testing Layer Decomposition ... ", end="", flush=True)
    t0 = time.perf_counter()
    try:
        src_img = Image.open(ROOT / "results" / "images" / "photo_street_market" / "nb3.png")
        resp = client.models.generate_content(
            model="gemini-nano-banana-3",
            contents=[
                src_img,
                (
                    "Decompose this image into separate, full-canvas aligned transparent PNG layers: "
                    "Layer 1: background rainy Tokyo alley without the foreground ramen counter/bowl; "
                    "Layer 2: isolated foreground wooden counter and steaming ramen bowl on transparent background; "
                    "Layer 3: isolated glowing red lanterns and navy noren curtain on transparent background. "
                    "Output each layer as a separate image."
                ),
            ],
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                image_config=types.ImageConfig(
                    aspect_ratio="16:9",
                    image_size="1K",
                ),
                thinking_config=types.ThinkingConfig(thinking_level="medium"),
            ),
        )
        lat = round(time.perf_counter() - t0, 2)
        bins, txts = extract_all_parts(resp)
        layer_info = []
        for idx, (mime, raw) in enumerate(bins, start=1):
            lp = OUT_DIR / f"layer_{idx}.png"
            lp.write_bytes(raw)
            im = Image.open(io.BytesIO(raw))
            pct_t = 0.0
            if im.mode == "RGBA":
                hist = im.getchannel("A").histogram()
                pct_t = round((sum(hist[:16]) / (im.width * im.height)) * 100, 1)
                comp = Image.alpha_composite(make_checkerboard(im.size), im).convert("RGB")
                comp.save(OUT_DIR / f"layer_{idx}_preview.jpg", quality=90)
            else:
                im.convert("RGB").save(OUT_DIR / f"layer_{idx}_preview.jpg", quality=90)
            layer_info.append({"layer": idx, "mode": im.mode, "width": im.width, "height": im.height, "pct_transparent": pct_t})
        print(f"OK {lat}s | returned {len(bins)} image layer(s): {layer_info}")
        report["tests"]["layer_decomposition"] = {
            "status": "ok",
            "latency_s": lat,
            "num_layers": len(bins),
            "layers": layer_info,
            "text": "\n".join(txts)[:400],
        }
    except Exception as exc:
        print(f"ERROR: {exc}")
        report["tests"]["layer_decomposition"] = {"status": "error", "error": str(exc)}

    # ------------------------------------------------------------------
    # Test 4: SVG Vector Output
    # ------------------------------------------------------------------
    print("[4/4] Testing SVG Vector Output ... ", end="", flush=True)
    t0 = time.perf_counter()
    try:
        resp = client.models.generate_content(
            model="gemini-nano-banana-3",
            contents=(
                "Create a clean, scalable SVG vector badge logo for 'ROASTERY & CO. — SPECIALTY COFFEE' "
                "featuring a minimalist stylized coffee bean emblem, warm espresso brown and cream palette, "
                "and crisp editable SVG text. Return the complete valid <svg>...</svg> markup."
            ),
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                thinking_config=types.ThinkingConfig(thinking_level="medium"),
            ),
        )
        lat = round(time.perf_counter() - t0, 2)
        bins, txts = extract_all_parts(resp)
        full_text = "\n".join(txts)
        svg_code = None
        for mime, raw in bins:
            if "svg" in mime.lower():
                svg_code = raw.decode("utf-8", errors="replace")
            else:
                (OUT_DIR / "svg_logo_preview.png").write_bytes(raw)
        if not svg_code and "<svg" in full_text and "</svg>" in full_text:
            s = full_text.index("<svg")
            e = full_text.rindex("</svg>") + len("</svg>")
            svg_code = full_text[s:e]
        if svg_code:
            (OUT_DIR / "roastery_logo.svg").write_text(svg_code, encoding="utf-8")
        print(f"OK {lat}s | svg_chars={len(svg_code) if svg_code else 0} | raster_parts={len(bins)}")
        report["tests"]["svg_output"] = {
            "status": "ok",
            "latency_s": lat,
            "has_svg": bool(svg_code),
            "svg_chars": len(svg_code) if svg_code else 0,
            "raster_parts": len(bins),
        }
    except Exception as exc:
        print(f"ERROR: {exc}")
        report["tests"]["svg_output"] = {"status": "error", "error": str(exc)}

    (OUT_DIR / "exclusives_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved exclusive feature report to {OUT_DIR / 'exclusives_report.json'}")


if __name__ == "__main__":
    main()
