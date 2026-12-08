#!/usr/bin/env python3
"""
Launch-day helper for Nano Banana 3 (Slot #6).

1. Check if Nano Banana 3 is live on your Gemini API key:
     .venv/bin/python run_nb3.py --check

2. Activate Nano Banana 3 and run ONLY Slot #6 across all 11 prompts
   (reusing all 54 cached results from Models #1-#5 at $0.00):
     .venv/bin/python run_nb3.py --model-id <exact-model-id> --release-date 2026-12-08

Optional launch-day overrides:
   --no-thinking-level            Disable thinking_config if NB 3 doesn't accept thinking_level
   --supported-sizes 1K 2K 4K     Override supported resolution tiers
   --price-image-output 30.0      Override $/1M image output tokens
   --price-input 1.50             Override $/1M input tokens
   --price-text-output 3.00       Override $/1M text/thinking output tokens
   --slides-dir <dir>             Also export web-sized 1280px carousel slides
   --dry-run                      Preview NB 3 run without mutating prompts.json or calling API
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageOps
from google import genai

ROOT = Path(__file__).resolve().parent
PROMPTS_FILE = ROOT / "prompts.json"
DEFAULT_ENV = ROOT / ".env"

sys.path.insert(0, str(ROOT))
from benchmark import load_env_file  # noqa: E402


def ensure_api_key(env_file: Path | None) -> Path | None:
    """Use shell GEMINI_API_KEY/GOOGLE_API_KEY if already set, else load --env-file."""
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return None
    if env_file and env_file.expanduser().exists():
        load_env_file(env_file)
        return env_file.expanduser()
    print(
        "Error: Set GEMINI_API_KEY (or GOOGLE_API_KEY) in your environment or pass --env-file.",
        file=sys.stderr,
    )
    sys.exit(1)


def list_live_image_models(env_file: Path | None) -> list[tuple[str, str]]:
    ensure_api_key(env_file)
    client = genai.Client()
    found: list[tuple[str, str]] = []
    for m in client.models.list():
        name = getattr(m, "name", "")
        if any(k in name.lower() for k in ("image", "banana", "imagen")):
            short = name.removeprefix("models/")
            found.append((short, getattr(m, "display_name", "") or ""))
    return found


def rebuild_all_strips(res_dir: Path, slides_dir: Path | None = None) -> None:
    """Rebuild per-model 4-turn strips (aspect-preserving), all 6-model prompt strips, and optional slides."""
    data = json.loads((res_dir / "results.json").read_text(encoding="utf-8"))
    runs = {(r["prompt_id"], r["model_key"]): r for r in data["runs"]}
    models = data["models"]
    strips_dir = res_dir / "strips"
    strips_dir.mkdir(exist_ok=True)

    # 1. Per-model 4-turn progression strip for Nano Banana 3 (aspect-preserving pad)
    turns = [
        ("char_turn1_base", "Turn 1: Conservatory"),
        ("char_turn2_edit", "Turn 2: Snowy Trail"),
        ("char_turn3_edit", "Turn 3: Campfire + Beanie"),
        ("char_turn4_edit", "Turn 4: Starry Wide Shot"),
    ]
    nb3 = next((m for m in models if m["key"] == "nb3"), None)
    if nb3 and not nb3.get("placeholder"):
        missing = [pid for pid, _ in turns if runs.get((pid, "nb3"), {}).get("status") != "ok"]
        if missing:
            print(
                f"Warning: Skipping maya_4turn__nb3.jpg because turn(s) did not succeed: {', '.join(missing)}",
                file=sys.stderr,
            )
        else:
            imgs, labels = [], []
            for pid, title in turns:
                r = runs[(pid, "nb3")]
                im = Image.open(res_dir / r["image_rel_path"]).convert("RGB")
                im = ImageOps.pad(im, (420, 560), color=(18, 20, 26), centering=(0.5, 0.5))
                imgs.append(im)
                labels.append(f"{title} ({r['latency_s']:.1f}s)")
            pad, header_h, title_h = 14, 30, 38
            canvas = Image.new("RGB", (4 * 420 + 5 * pad, title_h + header_h + 560 + pad * 2), (18, 20, 26))
            draw = ImageDraw.Draw(canvas)
            draw.text((pad, 12), f"{nb3['name']} ({nb3['model_id']}) - 4-Turn Chained Edit Progression", fill=(147, 197, 253))
            for i, (im, lbl) in enumerate(zip(imgs, labels)):
                x = pad + i * (420 + pad)
                draw.text((x + 4, title_h + 6), lbl, fill=(235, 240, 250))
                canvas.paste(im, (x, title_h + header_h + pad // 2))
            out = strips_dir / "maya_4turn__nb3.jpg"
            canvas.save(out, quality=92)
            print(f"Built 4-turn strip:  {out}")
            if slides_dir:
                slides_dir.mkdir(parents=True, exist_ok=True)
                canvas.save(slides_dir / "maya_4turn__nb3.jpg", quality=92)

    # 2. Rebuild all per-prompt multi-model strips (active models only)
    active_models = [m for m in models if not m.get("placeholder")]
    for p in data["prompts"]:
        imgs, labels = [], []
        for m in active_models:
            r = runs.get((p["id"], m["key"]))
            if r and r["status"] == "ok" and r.get("image_rel_path"):
                im = Image.open(res_dir / r["image_rel_path"]).convert("RGB")
                w, h = im.size
                im = im.resize((440, max(1, int(h * 440 / w))), Image.Resampling.LANCZOS)
                imgs.append(im)
                labels.append(f"{m['name']} ({r['latency_s']:.1f}s, {r['width']}x{r['height']})")
            else:
                imgs.append(Image.new("RGB", (440, 290), (30, 33, 40)))
                labels.append(f"{m['name']} ({(r or {}).get('status', 'N/A').upper()})")
        max_h = max(im.height for im in imgs)
        pad, header_h = 12, 34
        canvas = Image.new("RGB", (len(imgs) * 440 + (len(imgs) + 1) * pad, max_h + header_h + pad * 2), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        for i, (im, lbl) in enumerate(zip(imgs, labels)):
            x = pad + i * (440 + pad)
            draw.text((x + 6, 10), lbl, fill=(235, 240, 250))
            canvas.paste(im, (x, header_h + pad))
        canvas.save(strips_dir / f"{p['id']}_strip.jpg", quality=90)

    # 3. Export web-sized 1280px individual slides for nb3 if --slides-dir was given
    if slides_dir:
        slides_dir.mkdir(parents=True, exist_ok=True)
        for r in data["runs"]:
            if r["model_key"] == "nb3" and r["status"] == "ok" and r.get("image_rel_path"):
                im = Image.open(res_dir / r["image_rel_path"]).convert("RGB")
                w, h = im.size
                if w > 1280:
                    im = im.resize((1280, max(1, int(h * 1280 / w))), Image.Resampling.LANCZOS)
                im.save(slides_dir / f"{r['prompt_id']}__nb3.jpg", quality=90)
        print(f"Exported NB 3 slides: {slides_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check for and benchmark Nano Banana 3 (Slot #6).")
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV)
    parser.add_argument("--check", action="store_true", help="List live Gemini image models and highlight any new ones.")
    parser.add_argument("--model-id", type=str, default=None, help="Exact Gemini API model ID for Nano Banana 3.")
    parser.add_argument("--fallback-model-id", type=str, default=None)
    parser.add_argument("--name", type=str, default="Nano Banana 3", help="Display name for Slot #6.")
    parser.add_argument("--release-date", type=str, default=date.today().isoformat(), help="Release date (YYYY-MM-DD).")
    parser.add_argument("--thinking-level", choices=["minimal", "medium", "high"], default="medium")
    parser.add_argument("--no-thinking-level", action="store_true", help="Do not pass thinking_config for NB 3.")
    parser.add_argument("--supported-sizes", nargs="+", default=None, help="Override supported sizes, e.g. 1K 2K 4K.")
    parser.add_argument("--max-refs", type=int, default=None)
    parser.add_argument("--price-input", type=float, default=None)
    parser.add_argument("--price-text-output", type=float, default=None)
    parser.add_argument("--price-image-output", type=float, default=None)
    parser.add_argument("--slides-dir", type=Path, default=None, help="Optional directory to also export 1280px NB 3 slides.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    original_prompts_text = PROMPTS_FILE.read_text(encoding="utf-8")
    spec: dict[str, Any] = json.loads(original_prompts_text)

    known_ids: set[str] = set()
    for m in spec["models"]:
        if not m.get("placeholder"):
            known_ids.add(m["model_id"])
            if m.get("fallback_model_id"):
                known_ids.add(m["fallback_model_id"])

    if args.check:
        live = list_live_image_models(args.env_file)
        print("Live Gemini image models on your API key:\n")
        new_ones = []
        for mid, display in live:
            tag = " [NEW!]" if mid not in known_ids else ""
            if tag:
                new_ones.append(mid)
            print(f"  - {mid:36s} | {display}{tag}")
        if new_ones:
            print(f"\nReady to run! Example:\n  {sys.executable} {Path(__file__).name} --model-id {new_ones[0]}")
        else:
            print("\nNo new image models detected yet beyond the 5 already benchmarked.")
        return

    if not args.model_id:
        print("Pass --check to discover live models, or --model-id <id> to run Nano Banana 3.", file=sys.stderr)
        sys.exit(1)

    updated = False
    for m in spec["models"]:
        if m["key"] == "nb3":
            m["name"] = args.name
            m["model_id"] = args.model_id
            m["fallback_model_id"] = args.fallback_model_id
            m["release_date"] = args.release_date
            m["status"] = "Active (Newest)"
            m["placeholder"] = False
            if args.no_thinking_level:
                m["supports_thinking_level"] = False
            if args.supported_sizes:
                m["supported_sizes"] = args.supported_sizes
            if args.max_refs is not None:
                m["max_refs"] = args.max_refs
            if args.price_input is not None:
                m["pricing"]["input_per_1m"] = args.price_input
            if args.price_text_output is not None:
                m["pricing"]["text_output_per_1m"] = args.price_text_output
            if args.price_image_output is not None:
                m["pricing"]["image_output_per_1m"] = args.price_image_output
            updated = True
        elif m["key"] == "nb2_1":
            m["status"] = "Active"

    if not updated:
        print("Error: nb3 slot not found in prompts.json.", file=sys.stderr)
        sys.exit(1)

    used_env = None if args.dry_run else ensure_api_key(args.env_file)

    PROMPTS_FILE.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    try:
        cmd = [
            sys.executable,
            "-u",
            str(ROOT / "benchmark.py"),
            "--models",
            "nb3",
            "--thinking-level",
            args.thinking_level,
            "--skip-existing",
        ]
        if used_env:
            cmd.extend(["--env-file", str(used_env)])
        if args.dry_run:
            cmd.append("--dry-run")
        subprocess.run(cmd, check=True)
        if args.dry_run:
            # Restore prompts.json untouched on dry-run
            PROMPTS_FILE.write_text(original_prompts_text, encoding="utf-8")
            return
        rebuild_all_strips(ROOT / "results", slides_dir=args.slides_dir)
    except Exception:
        # Roll back prompts.json if benchmark fails so Slot #6 stays clean
        PROMPTS_FILE.write_text(original_prompts_text, encoding="utf-8")
        print("Restored prompts.json after failure.", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
