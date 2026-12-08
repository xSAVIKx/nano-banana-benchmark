#!/usr/bin/env python3
"""
Nano Banana Image Generation Benchmark Suite
Compares all currently available Nano Banana models chronologically (oldest -> newest):
  1. gemini-2.5-flash-image        (Nano Banana Original)
  2. gemini-3-pro-image            (Nano Banana Pro)
  3. gemini-3.1-flash-image        (Nano Banana 2)
  4. gemini-3.1-flash-lite-image   (Nano Banana 2 Lite)
  5. gemini-nano-banana-2.1        (Nano Banana 2.1)
  6. nb3                           (Nano Banana 3 — Reserved Slot #6)

Usage:
  export GEMINI_API_KEY="your-key"
  python benchmark.py
  python benchmark.py --models nb3 --skip-existing   # safely merges into results.json
  python benchmark.py --thinking-level high --output-dir results/thinking_high
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

try:
    from google import genai
    from google.genai import types
except ImportError:
    print(
        "Error: google-genai is not installed. Run: pip install -r requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)


ROOT = Path(__file__).resolve().parent
PROMPTS_FILE = ROOT / "prompts.json"

SIZE_RANK = {"0.5K": 0.5, "1K": 1.0, "2K": 2.0, "4K": 4.0, "8K": 8.0}


def _size_rank(size_str: str) -> float:
    if size_str in SIZE_RANK:
        return SIZE_RANK[size_str]
    m = re.match(r"^(\d+(?:\.\d+)?)K$", size_str.strip().upper())
    return float(m.group(1)) if m else 1.0


def resolve_effective_size(model: dict[str, Any], target_size: str) -> str:
    """Return the closest supported resolution tier for a model without crashing on new tiers (e.g. 8K)."""
    supported = model["supported_sizes"]
    if target_size in supported:
        return target_size
    target_rank = _size_rank(target_size)
    ranked = sorted(supported, key=_size_rank)
    candidates = [s for s in ranked if _size_rank(s) <= target_rank]
    if candidates:
        return candidates[-1]
    return ranked[0]


def extract_token_breakdown(usage: Any) -> dict[str, int | None]:
    """Extract input, total output, image output, text output, and thoughts token counts."""
    if not usage:
        return {
            "input_tokens": None,
            "output_tokens": None,
            "image_output_tokens": None,
            "text_output_tokens": None,
            "thoughts_tokens": None,
        }
    in_tok = getattr(usage, "prompt_token_count", None)
    out_tok = getattr(usage, "candidates_token_count", None)
    thoughts_tok = getattr(usage, "thoughts_token_count", None)
    img_tok: int | None = None
    txt_tok: int | None = None

    details = getattr(usage, "candidates_tokens_details", None) or []
    for d in details:
        mod = str(getattr(d, "modality", "")).upper()
        cnt = getattr(d, "token_count", None)
        if cnt is None:
            continue
        if "IMAGE" in mod:
            img_tok = (img_tok or 0) + int(cnt)
        elif "TEXT" in mod:
            txt_tok = (txt_tok or 0) + int(cnt)

    return {
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "image_output_tokens": img_tok,
        "text_output_tokens": txt_tok,
        "thoughts_tokens": thoughts_tok,
    }


def estimate_cost_usd(
    model: dict[str, Any],
    effective_size: str,
    tokens: dict[str, int | None],
) -> float:
    """Estimate USD cost separating image output tokens from text/thinking output tokens when available."""
    pricing = model["pricing"]
    input_cost = ((tokens.get("input_tokens") or 0) / 1_000_000) * pricing["input_per_1m"]
    text_rate = pricing.get("text_output_per_1m", pricing["image_output_per_1m"])
    img_rate = pricing["image_output_per_1m"]

    img_tok = tokens.get("image_output_tokens")
    txt_tok = tokens.get("text_output_tokens") or 0
    thoughts_tok = tokens.get("thoughts_tokens") or 0

    if img_tok is not None and img_tok > 0:
        img_cost = (img_tok / 1_000_000) * img_rate
        txt_cost = ((txt_tok + thoughts_tok) / 1_000_000) * text_rate
        return round(input_cost + img_cost + txt_cost, 6)

    out_tok = tokens.get("output_tokens")
    if out_tok and out_tok >= 500:
        # Fallback when API doesn't populate candidates_tokens_details
        output_cost = (out_tok / 1_000_000) * img_rate
        thoughts_cost = (thoughts_tok / 1_000_000) * text_rate
        return round(input_cost + output_cost + thoughts_cost, 6)

    base_img_cost = pricing["est_per_image"].get(
        effective_size, next(iter(pricing["est_per_image"].values()))
    )
    return round(input_cost + base_img_cost, 6)


def build_config(
    model: dict[str, Any],
    prompt_spec: dict[str, Any],
    effective_size: str,
    thinking_level: str | None,
) -> types.GenerateContentConfig:
    """Build GenerateContentConfig tailored to each model's supported features."""
    image_cfg_kwargs: dict[str, Any] = {
        "aspect_ratio": prompt_spec["aspect_ratio"],
    }
    if len(model["supported_sizes"]) > 1:
        image_cfg_kwargs["image_size"] = effective_size

    cfg_kwargs: dict[str, Any] = {
        "response_modalities": ["TEXT", "IMAGE"],
        "image_config": types.ImageConfig(**image_cfg_kwargs),
    }

    if model.get("supports_thinking_level") and thinking_level:
        cfg_kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_level=thinking_level
        )

    return types.GenerateContentConfig(**cfg_kwargs)


def extract_image_and_text(response: Any) -> tuple[Image.Image | None, str]:
    """Extract the final generated PIL Image (ignoring thought parts) and any accompanying text."""
    text_parts: list[str] = []
    pil_image: Image.Image | None = None

    parts = getattr(response, "parts", None)
    if not parts and getattr(response, "candidates", None):
        candidate = response.candidates[0]
        if getattr(candidate, "content", None):
            parts = candidate.content.parts

    for part in parts or []:
        # Skip intermediate reasoning/thought parts if present
        if getattr(part, "thought", False):
            continue
        if getattr(part, "text", None):
            text_parts.append(part.text)
        elif getattr(part, "inline_data", None) and pil_image is None:
            raw = getattr(part.inline_data, "data", None)
            if isinstance(raw, (bytes, bytearray)):
                pil_image = Image.open(io.BytesIO(raw))
            elif isinstance(raw, str):
                pil_image = Image.open(io.BytesIO(base64.b64decode(raw)))
            else:
                img_obj = part.as_image()
                img_bytes = getattr(img_obj, "image_bytes", None)
                if isinstance(img_bytes, (bytes, bytearray)):
                    pil_image = Image.open(io.BytesIO(img_bytes))
                elif isinstance(img_obj, Image.Image):
                    pil_image = img_obj

    return pil_image, "\n".join(text_parts).strip()


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc)
    return any(code in msg for code in ("429", "503", "500", "RESOURCE_EXHAUSTED", "UNAVAILABLE")) and "prepayment credits are depleted" not in msg.lower()


def run_single_generation(
    client: genai.Client,
    model: dict[str, Any],
    prompt_spec: dict[str, Any],
    output_dir: Path,
    thinking_level: str | None,
    max_retries: int = 2,
) -> dict[str, Any]:
    """Run one (model, prompt) test and return structured telemetry."""
    prompt_id = prompt_spec["id"]
    model_key = model["key"]
    img_dir = output_dir / "images" / prompt_id
    img_dir.mkdir(parents=True, exist_ok=True)
    img_path = img_dir / f"{model_key}.png"

    effective_size = resolve_effective_size(model, prompt_spec["target_size"])
    depends_on: list[str] = prompt_spec.get("depends_on", [])
    applied_thinking = thinking_level if model.get("supports_thinking_level") else None

    if model.get("placeholder") or model.get("model_id") in (None, "", "TBD"):
        return {
            "prompt_id": prompt_id,
            "model_key": model_key,
            "model_id_used": model.get("model_id") or "TBD",
            "thinking_level": None,
            "status": "placeholder",
            "reason": "Reserved slot for Nano Banana 3. Run run_nb3.py --model-id <id> when available.",
            "effective_size": effective_size,
            "requested_size": prompt_spec["target_size"],
            "aspect_ratio": prompt_spec["aspect_ratio"],
            "image_rel_path": None,
            "latency_s": None,
            "width": None,
            "height": None,
            "input_tokens": None,
            "output_tokens": None,
            "est_cost_usd": 0.0,
            "model_text": "",
        }

    if len(depends_on) > model["max_refs"]:
        return {
            "prompt_id": prompt_id,
            "model_key": model_key,
            "model_id_used": model["model_id"],
            "thinking_level": applied_thinking,
            "status": "skipped",
            "reason": (
                f"Requires {len(depends_on)} reference images; "
                f"{model['name']} supports max {model['max_refs']}."
            ),
            "effective_size": effective_size,
            "requested_size": prompt_spec["target_size"],
            "aspect_ratio": prompt_spec["aspect_ratio"],
            "image_rel_path": None,
            "latency_s": None,
            "width": None,
            "height": None,
            "input_tokens": None,
            "output_tokens": None,
            "est_cost_usd": 0.0,
            "model_text": "",
        }

    contents: list[Any] = []
    for dep_prompt_id in depends_on:
        ref_path = output_dir / "images" / dep_prompt_id / f"{model_key}.png"
        if not ref_path.exists():
            return {
                "prompt_id": prompt_id,
                "model_key": model_key,
                "model_id_used": model["model_id"],
                "thinking_level": applied_thinking,
                "status": "skipped",
                "reason": f"Missing prerequisite image from '{dep_prompt_id}'.",
                "effective_size": effective_size,
                "requested_size": prompt_spec["target_size"],
                "aspect_ratio": prompt_spec["aspect_ratio"],
                "image_rel_path": None,
                "latency_s": None,
                "width": None,
                "height": None,
                "input_tokens": None,
                "output_tokens": None,
                "est_cost_usd": 0.0,
                "model_text": "",
            }
        with Image.open(ref_path) as ref_im:
            contents.append(ref_im.copy())

    contents.append(prompt_spec["prompt"])
    config = build_config(model, prompt_spec, effective_size, applied_thinking)

    model_ids_to_try = [model["model_id"]]
    if model.get("fallback_model_id"):
        model_ids_to_try.append(model["fallback_model_id"])

    errors: list[str] = []
    for candidate_model_id in model_ids_to_try:
        for attempt in range(max_retries + 1):
            t0 = time.perf_counter()
            try:
                response = client.models.generate_content(
                    model=candidate_model_id,
                    contents=contents if len(contents) > 1 else contents[0],
                    config=config,
                )
                latency_s = round(time.perf_counter() - t0, 3)

                pil_img, model_text = extract_image_and_text(response)
                if pil_img is None:
                    errors.append(
                        f"{candidate_model_id}: No image returned. Text: {model_text[:160]}"
                    )
                    break

                pil_img.save(img_path, format="PNG")
                width, height = pil_img.size

                usage = getattr(response, "usage_metadata", None)
                tokens = extract_token_breakdown(usage)
                est_cost = estimate_cost_usd(model, effective_size, tokens)

                return {
                    "prompt_id": prompt_id,
                    "model_key": model_key,
                    "model_id_used": candidate_model_id,
                    "thinking_level": applied_thinking,
                    "status": "ok",
                    "reason": None,
                    "effective_size": effective_size,
                    "requested_size": prompt_spec["target_size"],
                    "aspect_ratio": prompt_spec["aspect_ratio"],
                    "image_rel_path": f"images/{prompt_id}/{model_key}.png",
                    "latency_s": latency_s,
                    "width": width,
                    "height": height,
                    "input_tokens": tokens["input_tokens"],
                    "output_tokens": tokens["output_tokens"],
                    "image_output_tokens": tokens["image_output_tokens"],
                    "text_output_tokens": tokens["text_output_tokens"],
                    "thoughts_tokens": tokens["thoughts_tokens"],
                    "est_cost_usd": est_cost,
                    "model_text": model_text,
                }
            except Exception as exc:
                err_str = f"{candidate_model_id}: {type(exc).__name__}: {exc}"
                if attempt < max_retries and _is_transient_error(exc):
                    time.sleep(2 ** (attempt + 1))
                    continue
                errors.append(err_str)
                break

    return {
        "prompt_id": prompt_id,
        "model_key": model_key,
        "model_id_used": model["model_id"],
        "thinking_level": applied_thinking,
        "status": "error",
        "reason": " | ".join(errors),
        "effective_size": effective_size,
        "requested_size": prompt_spec["target_size"],
        "aspect_ratio": prompt_spec["aspect_ratio"],
        "image_rel_path": None,
        "latency_s": None,
        "width": None,
        "height": None,
        "input_tokens": None,
        "output_tokens": None,
        "est_cost_usd": 0.0,
        "model_text": "",
    }


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    # Strip unquoted inline comments
    if " #" in val:
        val = val.split(" #", 1)[0].strip()
    return val


def load_env_file(env_path: Path) -> None:
    """Load GEMINI_API_KEY / GOOGLE_API_KEY from a KEY=VALUE or single raw-key file."""
    p = env_path.expanduser()
    if not p.exists():
        print(f"Error: env file not found: {p}", file=sys.stderr)
        sys.exit(1)
    non_empty_lines: list[str] = []
    for raw_line in p.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        non_empty_lines.append(line)

    for line in non_empty_lines:
        m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if m:
            k, v = m.group(1), _unquote(m.group(2))
            if v:
                os.environ[k] = v
        elif len(non_empty_lines) == 1 and not any(ch.isspace() for ch in _unquote(line)):
            os.environ["GEMINI_API_KEY"] = _unquote(line)


def _cache_entry_valid(
    row: dict[str, Any],
    model: dict[str, Any],
    prompt_spec: dict[str, Any],
    output_dir: Path,
    thinking_level: str | None,
) -> bool:
    if row.get("status") != "ok":
        return False
    rel = row.get("image_rel_path")
    if not rel or not (output_dir / rel).exists():
        return False
    allowed_ids = {model["model_id"]}
    if model.get("fallback_model_id"):
        allowed_ids.add(model["fallback_model_id"])
    if row.get("model_id_used") and row["model_id_used"] not in allowed_ids:
        return False
    if row.get("aspect_ratio") and row["aspect_ratio"] != prompt_spec["aspect_ratio"]:
        return False
    if row.get("requested_size") and row["requested_size"] != prompt_spec["target_size"]:
        return False
    if model.get("supports_thinking_level"):
        cached_tl = row.get("thinking_level")
        if cached_tl is not None and cached_tl != thinking_level:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the chronological Nano Banana image generation benchmark."
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="Optional path to an env file containing GEMINI_API_KEY (or a raw API key).",
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=["all"],
        help="Model keys to run (default: all). E.g. nb1_original nb2_1 nb3",
    )
    parser.add_argument(
        "--prompts",
        nargs="+",
        default=["all"],
        help="Prompt IDs to run (default: all).",
    )
    parser.add_argument(
        "--thinking-level",
        choices=["minimal", "medium", "high"],
        default="medium",
        help="Thinking level for models that support it (e.g. Nano Banana 2.1). Default: medium.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "results",
        help="Directory to write images, results.json, and comparison.html.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Reuse existing valid results in results.json and preserve unselected models/prompts when merging.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the test matrix and estimated cost without calling the API.",
    )
    args = parser.parse_args()

    if args.env_file:
        load_env_file(args.env_file)

    spec = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    all_models = spec["models"]
    all_prompts = spec["prompts"]

    valid_model_keys = {m["key"] for m in all_models}
    valid_prompt_ids = {p["id"] for p in all_prompts}

    if "all" not in args.models:
        unknown_m = [k for k in args.models if k not in valid_model_keys]
        if unknown_m:
            print(f"Error: Unknown --models key(s): {', '.join(unknown_m)}", file=sys.stderr)
            sys.exit(1)
        selected_models = [m for m in all_models if m["key"] in args.models]
    else:
        selected_models = all_models

    if "all" not in args.prompts:
        unknown_p = [k for k in args.prompts if k not in valid_prompt_ids]
        if unknown_p:
            print(f"Error: Unknown --prompts id(s): {', '.join(unknown_p)}", file=sys.stderr)
            sys.exit(1)
        selected_prompts = [p for p in all_prompts if p["id"] in args.prompts]
    else:
        selected_prompts = all_prompts

    if args.dry_run:
        total_est = 0.0
        print(f"Dry run: {len(selected_models)} models x {len(selected_prompts)} prompts\n")
        for p in selected_prompts:
            print(f"Prompt: {p['id']} ({p['category']}) [{p['aspect_ratio']} @ {p['target_size']}]")
            for m in selected_models:
                if m.get("placeholder") or m.get("model_id") in (None, "", "TBD"):
                    print(f"  - {m['name']:24s} -> RESERVED SLOT (placeholder)")
                    continue
                deps = p.get("depends_on", [])
                if len(deps) > m["max_refs"]:
                    print(f"  - {m['name']:24s} -> SKIP (max_refs={m['max_refs']})")
                    continue
                eff = resolve_effective_size(m, p["target_size"])
                est = m["pricing"]["est_per_image"].get(eff, 0.05)
                total_est += est
                note = f" (capped from {p['target_size']})" if eff != p["target_size"] else ""
                print(f"  - {m['name']:24s} ({m['model_id']}) @ {eff}{note} ~${est:.4f}")
        print(f"\nEstimated total API cost: ~${total_est:.2f} USD")
        return

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        print(
            "Error: Set GEMINI_API_KEY (or GOOGLE_API_KEY) in your environment or pass --env-file.",
            file=sys.stderr,
        )
        sys.exit(1)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    results_file = args.output_dir / "results.json"

    prev_runs_map: dict[tuple[str, str], dict[str, Any]] = {}
    prev_thinking_level: str | None = None
    if args.skip_existing and results_file.exists():
        prev = json.loads(results_file.read_text(encoding="utf-8"))
        prev_thinking_level = prev.get("thinking_level")
        for row in prev.get("runs", []):
            prev_runs_map[(row["prompt_id"], row["model_key"])] = row

    client = genai.Client()
    selected_model_keys = {m["key"] for m in selected_models}
    selected_prompt_ids = {p["id"] for p in selected_prompts}

    # If --skip-existing with a subset, preserve all models/prompts from results.json when merging
    is_subset = ("all" not in args.models) or ("all" not in args.prompts)
    merge_full = args.skip_existing and is_subset and results_file.exists()

    print(
        f"Running Nano Banana Benchmark: {len(selected_models)} models x {len(selected_prompts)} prompts "
        f"(thinking_level={args.thinking_level})\n"
    )

    new_runs_map: dict[tuple[str, str], dict[str, Any]] = dict(prev_runs_map) if merge_full else {}

    for p_idx, prompt_spec in enumerate(selected_prompts, start=1):
        print(f"[{p_idx}/{len(selected_prompts)}] {prompt_spec['title']} ({prompt_spec['id']})")
        for model in selected_models:
            key = (prompt_spec["id"], model["key"])
            cached = prev_runs_map.get(key)
            if args.skip_existing and cached and _cache_entry_valid(
                cached, model, prompt_spec, args.output_dir, args.thinking_level
            ):
                print(
                    f"  - {model['name']:24s} [cached] {cached['latency_s']}s "
                    f"({cached['width']}x{cached['height']})"
                )
                new_runs_map[key] = cached
                continue

            print(f"  - {model['name']:24s} ... ", end="", flush=True)
            row = run_single_generation(
                client=client,
                model=model,
                prompt_spec=prompt_spec,
                output_dir=args.output_dir,
                thinking_level=args.thinking_level,
            )
            new_runs_map[key] = row
            if row["status"] == "ok":
                print(
                    f"OK {row['latency_s']:.2f}s | {row['width']}x{row['height']} "
                    f"| ~${row['est_cost_usd']:.4f}"
                )
            elif row["status"] == "skipped":
                print(f"SKIP ({row['reason']})")
            elif row["status"] == "placeholder":
                print("RESERVED SLOT (Coming Soon)")
            else:
                print(f"ERROR ({row['reason'][:120]})")

    out_models = all_models if merge_full else selected_models
    out_prompts = all_prompts if merge_full else selected_prompts
    ordered_runs: list[dict[str, Any]] = []
    for p in out_prompts:
        for m in out_models:
            row = new_runs_map.get((p["id"], m["key"]))
            if row is not None:
                ordered_runs.append(row)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "thinking_level": prev_thinking_level if (merge_full and prev_thinking_level) else args.thinking_level,
        "models": out_models,
        "prompts": out_prompts,
        "runs": ordered_runs,
    }
    results_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved telemetry to {results_file}")

    try:
        from build_report import generate_all

        generate_all(args.output_dir)
    except Exception as exc:
        print(f"Warning: could not auto-build HTML report: {exc}", file=sys.stderr)
        print("You can run `python build_report.py` manually.")


if __name__ == "__main__":
    main()
