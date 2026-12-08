#!/usr/bin/env python3
"""
Builds:
  1. results/comparison.html   - Interactive viewer with always-visible prompts,
                                 Per-Model 4-Turn Sequence Viewer, Full-Size Tab Switcher,
                                 Card Grid, A/B Split-Slider, Zoom Lightbox, and Slot #6 support
  2. results/article_metrics.md - Ready-to-paste Markdown tables (escaped for math renderers)

Usage:
  python build_report.py
  python build_report.py --output-dir results
"""

from __future__ import annotations

import argparse
import html
import json
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


def _md_escape_cell(text: str) -> str:
    return text.replace("\n", " ").replace("\r", " ").replace("|", "\\|").strip()


def _fmt_num(val: float | None, fmt: str, fallback: str = "—") -> str:
    if val is None:
        return fallback
    return fmt.format(val)


def compute_model_summaries(data: dict[str, Any]) -> list[dict[str, Any]]:
    models = data["models"]
    runs = data["runs"]
    summaries: list[dict[str, Any]] = []

    for m in models:
        is_placeholder = bool(m.get("placeholder")) or m.get("model_id") in (None, "", "TBD")
        m_runs = [r for r in runs if r["model_key"] == m["key"]]
        ok_runs = [r for r in m_runs if r["status"] == "ok"]
        latencies = [r["latency_s"] for r in ok_runs if r.get("latency_s") is not None]
        costs = [r["est_cost_usd"] for r in ok_runs if r.get("est_cost_usd") is not None]

        summaries.append(
            {
                "key": m["key"],
                "name": m["name"],
                "model_id": m["model_id"],
                "release_date": m["release_date"],
                "status": m["status"],
                "tier": m["tier"],
                "placeholder": is_placeholder,
                "ok_count": len(ok_runs),
                "total_count": len(m_runs),
                "avg_latency_s": round(statistics.mean(latencies), 2) if latencies else None,
                "median_latency_s": round(statistics.median(latencies), 2) if latencies else None,
                "total_cost_usd": round(sum(costs), 4) if costs else 0.0,
                "avg_cost_usd": round(statistics.mean(costs), 4) if costs else None,
            }
        )
    return summaries


def build_article_metrics_md(data: dict[str, Any], summaries: list[dict[str, Any]]) -> str:
    lines: list[str] = [
        "# Nano Banana Benchmark — Measured Results",
        "",
        f"- **Generated:** `{data.get('generated_at', '')}`",
        f"- **Nano Banana 2.1 Thinking Level:** `{data.get('thinking_level', 'medium')}`",
        "",
        "## Model Performance & Cost Summary (Oldest → Newest)",
        "",
        "| Model | Model ID | Released | Passed | Avg Latency | Median Latency | Avg Cost / Image | Total Run Cost |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in summaries:
        if s["placeholder"]:
            lines.append(
                f"| *{_md_escape_cell(s['name'])}* | `{s['model_id']}` | {s['release_date']} | *TBD* | — | — | — | — |"
            )
            continue
        avg_l = _fmt_num(s["avg_latency_s"], "{:.2f}s")
        med_l = _fmt_num(s["median_latency_s"], "{:.2f}s")
        avg_c = _fmt_num(s["avg_cost_usd"], "\\${:.4f}")
        tot_c = _fmt_num(s["total_cost_usd"], "\\${:.4f}")
        lines.append(
            f"| **{_md_escape_cell(s['name'])}** | `{s['model_id']}` | {s['release_date']} "
            f"| {s['ok_count']}/{s['total_count']} | {avg_l} | {med_l} | {avg_c} | {tot_c} |"
        )

    lines.extend(["", "## Per-Prompt Breakdown", ""])
    run_lookup = {(r["prompt_id"], r["model_key"]): r for r in data["runs"]}
    models = data["models"]

    for p in data["prompts"]:
        lines.append(f"### {p['title']} (`{p['id']}`)")
        lines.append(f"- **Category:** {p['category']} | **Aspect Ratio:** `{p['aspect_ratio']}` | **Target Size:** `{p['target_size']}`")
        lines.append("")
        lines.append("| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :--- |")
        for m in models:
            r = run_lookup.get((p["id"], m["key"]))
            if not r:
                continue
            if r["status"] == "ok":
                res = f"{r.get('width', '—')}×{r.get('height', '—')} ({r.get('effective_size', '—')})"
                lat = _fmt_num(r.get("latency_s"), "{:.2f}s")
                tok = f"{r.get('input_tokens') or '—'} / {r.get('output_tokens') or '—'}"
                cost = _fmt_num(r.get("est_cost_usd"), "\\${:.4f}")
                img = f"`{r['image_rel_path']}`"
            elif r["status"] == "placeholder":
                res = lat = tok = cost = "—"
                img = "*Reserved Slot #6 (Coming Soon)*"
            else:
                res = lat = tok = cost = "—"
                img = _md_escape_cell(str(r.get("reason") or r["status"]))
            lines.append(f"| {_md_escape_cell(m['name'])} | {r['status'].upper()} | {res} | {lat} | {tok} | {cost} | {img} |")
        lines.append("")

    return "\n".join(lines)


def build_html(data: dict[str, Any], summaries: list[dict[str, Any]]) -> str:
    safe_json = json.dumps(data).replace("</", "<\\/")

    categories: list[str] = []
    for p in data["prompts"]:
        if p["category"] not in categories:
            categories.append(p["category"])

    has_placeholder = any(s["placeholder"] for s in summaries)
    subtitle_extra = " + Reserved Slot #6" if has_placeholder else ""
    grid_label = f"Card Grid ({len(summaries)} models)" if len(summaries) != 6 else "2×3 Card Grid"

    summary_rows_html = []
    for s in summaries:
        if s["placeholder"]:
            summary_rows_html.append(
                f"""<tr class="placeholder-row">
                  <td><strong>{html.escape(s['name'])}</strong><br><code class="muted">{html.escape(s['model_id'])}</code></td>
                  <td>{html.escape(s['release_date'])}</td>
                  <td><span class="badge soon">Coming Soon</span></td>
                  <td class="num">TBD</td>
                  <td class="num">—</td>
                  <td class="num">—</td>
                  <td class="num">—</td>
                  <td class="num">—</td>
                </tr>"""
            )
            continue
        avg_l = _fmt_num(s["avg_latency_s"], "{:.2f}s")
        med_l = _fmt_num(s["median_latency_s"], "{:.2f}s")
        avg_c = _fmt_num(s["avg_cost_usd"], "${:.4f}")
        tot_c = _fmt_num(s["total_cost_usd"], "${:.4f}")
        summary_rows_html.append(
            f"""<tr>
              <td><strong>{html.escape(s['name'])}</strong><br><code class="muted">{html.escape(s['model_id'])}</code></td>
              <td>{html.escape(s['release_date'])}</td>
              <td>{html.escape(s['status'])}</td>
              <td class="num">{s['ok_count']}/{s['total_count']}</td>
              <td class="num">{avg_l}</td>
              <td class="num">{med_l}</td>
              <td class="num">{avg_c}</td>
              <td class="num">{tot_c}</td>
            </tr>"""
        )

    cat_buttons = ['<button type="button" class="chip active" aria-pressed="true" data-category="all">All Categories</button>']
    for cat in categories:
        cat_buttons.append(
            f'<button type="button" class="chip" aria-pressed="false" data-category="{html.escape(cat)}">{html.escape(cat)}</button>'
        )

    model_toggles = []
    for m in data["models"]:
        model_toggles.append(
            f"""<label class="toggle">
              <input type="checkbox" checked data-model-toggle="{html.escape(m['key'])}">
              <span>{html.escape(m['name'])}</span>
            </label>"""
        )

    run_lookup = {(r["prompt_id"], r["model_key"]): r for r in data["runs"]}

    # Dedicated Per-Model 4-Turn Sequence Viewer
    seq_prompts = [p for p in data["prompts"] if p.get("sequence_group") == "maya_4turn"]
    sequence_section_html = ""
    if len(seq_prompts) >= 2:
        seq_tabs = []
        seq_panels = []
        for m_idx, m in enumerate(data["models"]):
            is_ph = bool(m.get("placeholder")) or m.get("model_id") in (None, "", "TBD")
            act = " active" if m_idx == 0 else ""
            sel = "true" if m_idx == 0 else "false"
            ph_cls = " is-placeholder" if is_ph else ""
            seq_tabs.append(
                f'<button type="button" role="tab" aria-selected="{sel}" class="tab-btn{act}{ph_cls}" '
                f'data-seq-model="{html.escape(m["key"])}">'
                f'<span class="order-num">#{m_idx + 1}</span> {html.escape(m["name"])}</button>'
            )
            step_cards = []
            for s_idx, sp in enumerate(seq_prompts, start=1):
                r = run_lookup.get((sp["id"], m["key"]))
                if r and r["status"] == "ok" and r.get("image_rel_path"):
                    media = (
                        f'<button type="button" class="img-btn seq-img-btn" '
                        f'data-lightbox-prompt="{html.escape(sp["id"])}" '
                        f'data-lightbox-index="{m_idx}">'
                        f'<img src="{html.escape(r["image_rel_path"])}" alt="Turn {s_idx} - {html.escape(m["name"])}" loading="lazy" decoding="async">'
                        f"</button>"
                    )
                    meta = (
                        f'<div class="meta">'
                        f'<span>{_fmt_num(r.get("latency_s"), "{:.2f}s")}</span>'
                        f'<span>{r.get("width", "—")}×{r.get("height", "—")}</span>'
                        f'<span>{_fmt_num(r.get("est_cost_usd"), "${:.4f}")}</span>'
                        f"</div>"
                    )
                elif is_ph:
                    media = '<div class="placeholder slot-empty"><span class="slot-tag">SLOT #6</span><strong>Coming Soon</strong></div>'
                    meta = '<div class="meta"><span>TBD</span></div>'
                else:
                    media = '<div class="placeholder"><strong>N/A</strong></div>'
                    meta = '<div class="meta"><span>—</span></div>'
                step_cards.append(
                    f"""<article class="card{ph_cls}">
                      <header class="card-head">
                        <strong>Turn {s_idx}: {html.escape(sp['title'].split(' (Turn')[0])}</strong>
                      </header>
                      {media}
                      {meta}
                      <div class="seq-prompt">{html.escape(sp['prompt'])}</div>
                    </article>"""
                )
            hidden_cls = "" if m_idx == 0 else " hidden"
            seq_panels.append(
                f'<div class="seq-grid{hidden_cls}" role="tabpanel" data-seq-panel="{html.escape(m["key"])}">{"".join(step_cards)}</div>'
            )

        sequence_section_html = f"""<section class="prompt-section sequence-section" data-category="Multi-Reference &amp; Editing">
          <div class="prompt-header">
            <div>
              <span class="cat-label">Multi-Step Consistency (All 4 Turns From One Model Together)</span>
              <h2>4-Turn Chained Edit Progression: Track Identity Drift Per Model</h2>
            </div>
            <div class="prompt-actions">
              <span class="pill">Turn 1 → Turn 2 → Turn 3 → Turn 4</span>
            </div>
          </div>
          <p class="subtitle" style="margin:6px 0 14px;">Select a model below to inspect all 4 consecutive edits side-by-side and see how well face, glasses, wardrobe, and cumulative props hold up across turns.</p>
          <div class="tab-bar" role="tablist" aria-label="Models for 4-turn sequence">{"".join(seq_tabs)}</div>
          {"".join(seq_panels)}
        </section>"""

    prompt_sections_html = []
    for p in data["prompts"]:
        cards = []
        tab_buttons = []
        first_ok_idx = 0
        for idx, m in enumerate(data["models"]):
            r = run_lookup.get((p["id"], m["key"]))
            if r and r["status"] == "ok":
                first_ok_idx = idx
                break

        for idx, m in enumerate(data["models"]):
            r = run_lookup.get((p["id"], m["key"]))
            if not r:
                continue
            is_ph = r["status"] == "placeholder"
            active_cls = " active" if idx == first_ok_idx else ""
            sel = "true" if idx == first_ok_idx else "false"
            ph_cls = " is-placeholder" if is_ph else ""
            tab_buttons.append(
                f'<button type="button" role="tab" aria-selected="{sel}" class="tab-btn{active_cls}{ph_cls}" '
                f'data-tab-prompt="{html.escape(p["id"])}" data-tab-index="{idx}" data-model-key="{html.escape(m["key"])}">'
                f'<span class="order-num">#{idx + 1}</span> {html.escape(m["name"])}</button>'
            )

            badge_cap = ""
            if not is_ph and r.get("effective_size") != r.get("requested_size"):
                badge_cap = f' <span class="badge warn">capped @ {html.escape(str(r["effective_size"]))}</span>'

            if r["status"] == "ok" and r.get("image_rel_path"):
                media = (
                    f'<button type="button" class="img-btn" '
                    f'data-lightbox-prompt="{html.escape(p["id"])}" '
                    f'data-lightbox-index="{idx}" '
                    f'aria-label="Inspect {html.escape(m["name"])} output for {html.escape(p["title"])}">'
                    f'<img src="{html.escape(r["image_rel_path"])}" '
                    f'alt="{html.escape(m["name"])} - {html.escape(p["title"])}" '
                    f'loading="lazy" decoding="async">'
                    f"</button>"
                )
                meta = (
                    f'<div class="meta">'
                    f'<span>{_fmt_num(r.get("latency_s"), "{:.2f}s")}</span>'
                    f'<span>{r.get("width", "—")}×{r.get("height", "—")}</span>'
                    f'<span>{_fmt_num(r.get("est_cost_usd"), "${:.4f}")}</span>'
                    f"</div>"
                )
            elif is_ph:
                media = (
                    '<div class="placeholder slot-empty">'
                    '<span class="slot-tag">RESERVED SLOT #6</span>'
                    f'<strong>{html.escape(m["name"])}</strong>'
                    '<p>Run <code>run_nb3.py --model-id &lt;id&gt;</code> when available.</p>'
                    "</div>"
                )
                meta = '<div class="meta"><span>Coming soon</span></div>'
            else:
                reason = html.escape(str(r.get("reason") or r["status"]))
                media = f'<div class="placeholder"><strong>{html.escape(r["status"].upper())}</strong><p>{reason}</p></div>'
                meta = '<div class="meta"><span>—</span></div>'

            cards.append(
                f"""<article class="card{ph_cls}" data-model="{html.escape(m['key'])}">
                  <header class="card-head">
                    <div>
                      <span class="order-num">#{idx + 1}</span>
                      <strong>{html.escape(m['name'])}</strong>{badge_cap}
                    </div>
                    <span class="release">{html.escape(m['release_date'])}</span>
                  </header>
                  {media}
                  {meta}
                </article>"""
            )

        init_m = data["models"][first_ok_idx]
        init_r = run_lookup.get((p["id"], init_m["key"]), {})
        init_ok = init_r.get("status") == "ok" and bool(init_r.get("image_rel_path"))
        init_img = html.escape(init_r.get("image_rel_path") or "") if init_ok else ""
        init_meta = (
            f"#{first_ok_idx + 1} {html.escape(init_m['name'])} ({html.escape(init_m['release_date'])}) "
            f"· {_fmt_num(init_r.get('latency_s'), '{:.2f}s')} · {init_r.get('width', '—')}×{init_r.get('height', '—')} "
            f"· {_fmt_num(init_r.get('est_cost_usd'), '${:.4f}')}"
            if init_ok
            else "No output"
        )
        zoom_disabled = "" if init_ok else " disabled"

        prompt_sections_html.append(
            f"""<section class="prompt-section" data-category="{html.escape(p['category'])}" id="prompt-{html.escape(p['id'])}">
              <div class="prompt-header">
                <div>
                  <span class="cat-label">{html.escape(p['category'])}</span>
                  <h2>{html.escape(p['title'])}</h2>
                </div>
                <div class="prompt-actions">
                  <span class="pill">{html.escape(p['aspect_ratio'])}</span>
                  <span class="pill">Target {html.escape(p['target_size'])}</span>
                  <button type="button" class="btn-secondary" data-compare-prompt="{html.escape(p['id'])}">A/B Slider</button>
                </div>
              </div>

              <div class="prompt-card">
                <div class="prompt-card-label">Prompt Sent to Every Model</div>
                <p>{html.escape(p['prompt'])}</p>
              </div>

              <div class="spotlight-view" data-spotlight-prompt="{html.escape(p['id'])}" data-active-index="{first_ok_idx}">
                <div class="tab-bar" role="tablist" aria-label="Models for {html.escape(p['title'])}">{"".join(tab_buttons)}</div>
                <div class="spotlight-stage">
                  <button type="button" class="nav-arrow prev" data-step="-1" aria-label="Older model">‹</button>
                  <div class="spotlight-media">
                    <img class="spotlight-img{'' if init_ok else ' hidden'}" src="{init_img}" alt="{html.escape(p['title'])}">
                    <div class="spotlight-empty{' hidden' if init_ok else ''}"></div>
                  </div>
                  <button type="button" class="nav-arrow next" data-step="1" aria-label="Newer model">›</button>
                </div>
                <div class="spotlight-caption">
                  <span class="caption-text">{init_meta}</span>
                  <button type="button" class="btn-secondary spotlight-zoom"{zoom_disabled}>Inspect Full-Res</button>
                </div>
              </div>

              <div class="grid hidden">{"".join(cards)}</div>
            </section>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nano Banana Image Generation Benchmark (Oldest → Newest)</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: light-dark(#f8f9fb, #0f1115);
      --surface: light-dark(#ffffff, #171a21);
      --surface-2: light-dark(#f0f2f6, #1f242e);
      --border: light-dark(#dce1ea, #2c3340);
      --text: light-dark(#141821, #eef1f7);
      --muted: light-dark(#5b6475, #9aa4b6);
      --accent: light-dark(#2563eb, #60a5fa);
      --warn-bg: light-dark(#fef3c7, #422006);
      --warn-fg: light-dark(#92400e, #fcd34d);
      --soon-bg: light-dark(#e0e7ff, #1e1b4b);
      --soon-fg: light-dark(#3730a3, #a5b4fc);
      --radius: 12px;
    }}
    html[data-theme="light"] {{ color-scheme: light; }}
    html[data-theme="dark"] {{ color-scheme: dark; }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    body:has(dialog[open]) {{ overflow: hidden; }}
    .wrap {{ max-width: 1420px; margin: 0 auto; padding: 24px 20px 64px; }}
    .topbar {{
      display: flex; flex-wrap: wrap; gap: 16px;
      align-items: center; justify-content: space-between;
      margin-bottom: 24px;
    }}
    h1 {{ margin: 0; font-size: clamp(1.45rem, 2.5vw, 2rem); }}
    .subtitle {{ margin: 4px 0 0; color: var(--muted); font-size: 0.95rem; }}
    .table-wrap {{
      overflow-x: auto; background: var(--surface);
      border: 1px solid var(--border); border-radius: var(--radius);
      margin-bottom: 24px;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    caption {{
      text-align: left; padding: 12px 14px 6px;
      font-size: 0.85rem; color: var(--muted); font-weight: 600;
    }}
    th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid var(--border); }}
    th {{ background: var(--surface-2); font-weight: 600; white-space: nowrap; }}
    tr:last-child td {{ border-bottom: none; }}
    .placeholder-row {{ opacity: 0.78; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .muted {{ color: var(--muted); font-size: 0.82rem; }}
    .controls {{
      display: flex; flex-wrap: wrap; gap: 14px;
      align-items: center; justify-content: space-between;
      padding: 14px 16px; background: var(--surface);
      border: 1px solid var(--border); border-radius: var(--radius);
      margin-bottom: 28px; position: sticky; top: 10px; z-index: 10;
    }}
    @media (max-width: 640px) {{ .controls {{ position: static; }} }}
    .chips, .toggles, .view-switch {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .chip, .btn-secondary, .tab-btn {{
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      padding: 6px 12px; border-radius: 999px; font-size: 0.85rem; cursor: pointer;
    }}
    .chip.active, .tab-btn.active {{
      background: var(--accent); color: #fff; border-color: var(--accent);
      box-shadow: inset 0 -2px 0 rgba(255,255,255,0.45);
    }}
    .tab-btn.active .order-num {{ color: #fff; }}
    .tab-btn.is-placeholder {{ border-style: dashed; opacity: 0.82; }}
    button:disabled {{ opacity: 0.45; cursor: not-allowed; }}
    .toggle {{ display: inline-flex; gap: 6px; align-items: center; font-size: 0.84rem; cursor: pointer; }}
    .prompt-section {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 22px; margin-bottom: 32px;
    }}
    .prompt-section.hidden, .hidden {{ display: none !important; }}
    .prompt-header {{
      display: flex; flex-wrap: wrap; gap: 12px;
      align-items: flex-start; justify-content: space-between;
    }}
    .prompt-header h2 {{ margin: 2px 0 0; font-size: 1.25rem; }}
    .cat-label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--accent); font-weight: 600; }}
    .prompt-actions {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
    .pill {{
      font-size: 0.78rem; padding: 4px 10px; border-radius: 999px;
      background: var(--surface-2); border: 1px solid var(--border); color: var(--muted);
    }}
    .prompt-card {{
      margin: 14px 0 18px; padding: 14px 16px;
      background: var(--surface-2);
      border-left: 4px solid var(--accent);
      border-radius: 8px;
    }}
    .prompt-card-label {{
      font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em;
      color: var(--muted); font-weight: 700; margin-bottom: 6px;
    }}
    .prompt-card p {{ margin: 0; white-space: pre-wrap; font-size: 0.92rem; }}
    .tab-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }}
    .spotlight-stage {{
      position: relative; background: #090b10; border-radius: 10px;
      display: flex; align-items: center; justify-content: center;
      min-height: 420px; overflow: hidden; border: 1px solid var(--border);
    }}
    .spotlight-media {{ width: 100%; display: flex; align-items: center; justify-content: center; padding: 12px 54px; }}
    .spotlight-img {{ max-width: 100%; max-height: 70vh; object-fit: contain; border-radius: 6px; display: block; transition: opacity 0.15s ease; }}
    .spotlight-img.loading {{ opacity: 0.25; }}
    .spotlight-empty {{
      text-align: center; padding: 48px 24px; max-width: 480px;
      color: #cbd5e1;
    }}
    .spotlight-empty h3, .spotlight-empty strong {{ color: #f8fafc; margin: 10px 0 6px; }}
    .spotlight-empty code {{ color: #93c5fd; }}
    .nav-arrow {{
      position: absolute; top: 50%; transform: translateY(-50%);
      width: 40px; height: 40px; border-radius: 50%;
      border: 1px solid rgba(255,255,255,0.22); background: rgba(15,17,21,0.72);
      color: #fff; font-size: 1.5rem; cursor: pointer; display: grid; place-items: center;
    }}
    .nav-arrow.prev {{ left: 10px; }}
    .nav-arrow.next {{ right: 10px; }}
    .spotlight-caption {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 10px; margin-top: 10px; font-size: 0.9rem; color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    .grid {{
      display: grid; gap: 16px;
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }}
    .seq-grid {{
      display: grid; gap: 14px;
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }}
    @media (max-width: 1100px) {{ .seq-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    @media (max-width: 980px) {{ .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    @media (max-width: 640px) {{ .grid, .seq-grid {{ grid-template-columns: 1fr; }} }}
    .seq-img-btn {{ aspect-ratio: 3 / 4; }}
    .seq-prompt {{
      padding: 10px 12px; font-size: 0.78rem; color: var(--muted);
      border-top: 1px solid var(--border); line-height: 1.45;
    }}
    .card {{
      background: var(--surface-2); border: 1px solid var(--border);
      border-radius: 10px; overflow: hidden; display: flex; flex-direction: column;
    }}
    .card.is-placeholder {{ border-style: dashed; opacity: 0.85; }}
    .card-head {{
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
      padding: 10px 12px; font-size: 0.88rem; border-bottom: 1px solid var(--border);
    }}
    .order-num {{ color: var(--accent); font-weight: 700; margin-right: 4px; }}
    .release {{ color: var(--muted); font-size: 0.78rem; white-space: nowrap; }}
    .badge {{ font-size: 0.7rem; padding: 2px 6px; border-radius: 6px; font-weight: 600; }}
    .badge.warn {{ background: var(--warn-bg); color: var(--warn-fg); }}
    .badge.soon {{ background: var(--soon-bg); color: var(--soon-fg); }}
    .img-btn {{
      border: none; padding: 0; background: #000; cursor: zoom-in;
      display: block; width: 100%; aspect-ratio: 4 / 3; overflow: hidden;
    }}
    .img-btn img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .placeholder {{
      padding: 28px 16px; text-align: center; color: var(--muted);
      font-size: 0.85rem; min-height: 220px;
      display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 8px;
    }}
    .slot-tag {{
      font-size: 0.72rem; letter-spacing: 0.08em; font-weight: 700;
      padding: 3px 9px; border-radius: 999px; background: var(--soon-bg); color: var(--soon-fg);
    }}
    .meta {{
      display: flex; justify-content: space-between; gap: 8px;
      padding: 8px 12px; font-size: 0.8rem; color: var(--muted);
      font-variant-numeric: tabular-nums; margin-top: auto;
    }}
    dialog {{
      border: 1px solid var(--border); border-radius: var(--radius);
      background: var(--surface); color: var(--text);
      max-width: min(94vw, 1320px); max-height: 92vh; padding: 0;
    }}
    dialog::backdrop {{ background: rgba(0, 0, 0, 0.76); backdrop-filter: blur(4px); }}
    .dlg-head {{
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      padding: 12px 16px; border-bottom: 1px solid var(--border);
    }}
    .dlg-body {{ padding: 16px; overflow: auto; text-align: center; }}
    .dlg-body img {{ max-width: 100%; max-height: 74vh; object-fit: contain; border-radius: 6px; }}
    .ab-controls {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: center; margin-bottom: 12px; }}
    .ab-stage {{
      position: relative; display: inline-block; width: min(86vw, 960px);
      aspect-ratio: 16 / 9; user-select: none; overflow: hidden;
      border-radius: 8px; background: #000; touch-action: none; cursor: ew-resize;
    }}
    .ab-stage img {{
      position: absolute; inset: 0; width: 100%; height: 100%;
      object-fit: contain; display: block; pointer-events: none;
    }}
    .ab-overlay {{ position: absolute; inset: 0; overflow: hidden; clip-path: inset(0 50% 0 0); }}
    .ab-divider {{
      position: absolute; top: 0; bottom: 0; left: 50%; width: 2px;
      background: #fff; box-shadow: 0 0 8px rgba(0,0,0,0.8); pointer-events: none;
    }}
    .ab-tag {{
      position: absolute; top: 10px; padding: 3px 9px; border-radius: 6px;
      background: rgba(15,17,21,0.78); color: #fff; font-size: 0.78rem;
      pointer-events: none; z-index: 2;
    }}
    .ab-tag.left {{ left: 10px; }}
    .ab-tag.right {{ right: 10px; }}
    .ab-slider {{ width: min(86vw, 520px); margin-top: 12px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <div>
        <h1>Nano Banana Image Generation Benchmark</h1>
        <p class="subtitle">Chronological comparison from oldest available (Aug 2025) to newest{subtitle_extra} &middot; Thinking level: <code>{html.escape(str(data.get('thinking_level', 'medium')))}</code></p>
      </div>
      <div class="view-switch">
        <button type="button" class="chip active" aria-pressed="true" id="viewSpotlightBtn">Tab Switcher (Large)</button>
        <button type="button" class="chip" aria-pressed="false" id="viewGridBtn">{html.escape(grid_label)}</button>
        <button type="button" class="btn-secondary" id="themeToggle">Light / Dark</button>
      </div>
    </header>

    <div class="table-wrap" tabindex="0">
      <table>
        <caption>Summary of measured latency, pass counts, and estimated API cost per model</caption>
        <thead>
          <tr>
            <th scope="col">Model (Oldest → Newest)</th>
            <th scope="col">Released</th>
            <th scope="col">Status</th>
            <th scope="col" class="num">Passed</th>
            <th scope="col" class="num">Avg Latency</th>
            <th scope="col" class="num">Median Latency</th>
            <th scope="col" class="num">Avg Cost</th>
            <th scope="col" class="num">Total Cost</th>
          </tr>
        </thead>
        <tbody>
          {"".join(summary_rows_html)}
        </tbody>
      </table>
    </div>

    <div class="controls">
      <div class="chips">{"".join(cat_buttons)}</div>
      <div class="toggles">{"".join(model_toggles)}</div>
    </div>

    <main>
      {sequence_section_html}
      {"".join(prompt_sections_html)}
    </main>
  </div>

  <dialog id="lightboxDialog" closedby="any" aria-labelledby="lbTitle">
    <div class="dlg-head">
      <strong id="lbTitle"></strong>
      <div style="display:flex;gap:8px;align-items:center;">
        <button type="button" class="btn-secondary" id="lbPrev">← Older</button>
        <button type="button" class="btn-secondary" id="lbNext">Newer →</button>
        <button type="button" class="btn-secondary" id="lbClose">Close</button>
      </div>
    </div>
    <div class="dlg-body">
      <img id="lbImg" alt="">
      <p class="muted" id="lbMeta"></p>
    </div>
  </dialog>

  <dialog id="abDialog" closedby="any" aria-labelledby="abTitle">
    <div class="dlg-head">
      <strong id="abTitle">A/B Comparison</strong>
      <button type="button" class="btn-secondary" id="abClose">Close</button>
    </div>
    <div class="dlg-body">
      <div class="ab-controls">
        <label>Left (A): <select id="abSelectA"></select></label>
        <label>Right (B): <select id="abSelectB"></select></label>
      </div>
      <div class="ab-stage" id="abStage">
        <span class="ab-tag left" id="abTagA"></span>
        <span class="ab-tag right" id="abTagB"></span>
        <img id="abImgB" alt="Model B">
        <div class="ab-overlay" id="abOverlay"><img id="abImgA" alt="Model A"></div>
        <div class="ab-divider" id="abDivider"></div>
      </div>
      <div>
        <input type="range" min="0" max="100" value="50" class="ab-slider" id="abRange" aria-label="Split comparison position">
      </div>
    </div>
  </dialog>

  <script>
    const DATA = {safe_json};
    const runMap = new Map(DATA.runs.map(r => [`${{r.prompt_id}}::${{r.model_key}}`, r]));

    function fmtNum(val, suffix, digits) {{
      return typeof val === 'number' ? `${{val.toFixed(digits)}}${{suffix}}` : '—';
    }}
    function fmtUsd(val) {{
      return typeof val === 'number' ? `$${{val.toFixed(4)}}` : '—';
    }}
    function isModelVisible(key) {{
      const chk = document.querySelector(`[data-model-toggle="${{key}}"]`);
      return !chk || chk.checked;
    }}
    function visibleModelIndices() {{
      return DATA.models.map((m, i) => isModelVisible(m.key) ? i : -1).filter(i => i >= 0);
    }}
    function setImageLoading(imgEl, src) {{
      imgEl.classList.add('loading');
      imgEl.onload = () => imgEl.classList.remove('loading');
      imgEl.onerror = () => imgEl.classList.remove('loading');
      imgEl.removeAttribute('src');
      imgEl.src = src;
    }}
    function buildEmptyNode(container, tagText, headingText, bodyText) {{
      container.replaceChildren();
      if (tagText) {{
        const tag = document.createElement('span');
        tag.className = 'slot-tag';
        tag.textContent = tagText;
        container.appendChild(tag);
      }}
      const h = document.createElement('h3');
      h.textContent = headingText;
      container.appendChild(h);
      const p = document.createElement('p');
      p.textContent = bodyText;
      container.appendChild(p);
    }}
    function backdropClickClose(dlg, e) {{
      const rect = dlg.getBoundingClientRect();
      const inside = e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom;
      if (!inside) dlg.close();
    }}

    // Theme toggle
    document.getElementById('themeToggle').addEventListener('click', () => {{
      const root = document.documentElement;
      const cur = root.getAttribute('data-theme');
      const prefersDark = matchMedia('(prefers-color-scheme: dark)').matches;
      const next = cur ? (cur === 'dark' ? 'light' : 'dark') : (prefersDark ? 'light' : 'dark');
      root.setAttribute('data-theme', next);
    }});

    // Global view mode switcher
    const viewSpotlightBtn = document.getElementById('viewSpotlightBtn');
    const viewGridBtn = document.getElementById('viewGridBtn');
    function setViewMode(mode) {{
      const isSpot = mode === 'spotlight';
      viewSpotlightBtn.classList.toggle('active', isSpot);
      viewSpotlightBtn.setAttribute('aria-pressed', String(isSpot));
      viewGridBtn.classList.toggle('active', !isSpot);
      viewGridBtn.setAttribute('aria-pressed', String(!isSpot));
      document.querySelectorAll('.spotlight-view').forEach(el => el.classList.toggle('hidden', !isSpot));
      document.querySelectorAll('.grid').forEach(el => el.classList.toggle('hidden', isSpot));
    }}
    viewSpotlightBtn.addEventListener('click', () => setViewMode('spotlight'));
    viewGridBtn.addEventListener('click', () => setViewMode('grid'));

    // Spotlight / Tab-Switcher logic per prompt
    function updateSpotlight(container, index) {{
      const vis = visibleModelIndices();
      const promptId = container.dataset.spotlightPrompt;
      const img = container.querySelector('.spotlight-img');
      const empty = container.querySelector('.spotlight-empty');
      const caption = container.querySelector('.caption-text');
      const zoomBtn = container.querySelector('.spotlight-zoom');

      if (!vis.length) {{
        img.classList.add('hidden');
        empty.classList.remove('hidden');
        buildEmptyNode(empty, '', 'No models selected', 'Check at least one model in the toolbar above.');
        caption.textContent = 'No models selected';
        zoomBtn.disabled = true;
        return;
      }}

      const idx = vis.includes(index) ? index : vis[0];
      container.dataset.activeIndex = String(idx);
      const model = DATA.models[idx];
      const run = runMap.get(`${{promptId}}::${{model.key}}`);

      container.querySelectorAll('.tab-btn').forEach(b => {{
        const active = Number(b.dataset.tabIndex) === idx;
        b.classList.toggle('active', active);
        b.setAttribute('aria-selected', String(active));
      }});

      if (run && run.status === 'ok' && run.image_rel_path) {{
        setImageLoading(img, run.image_rel_path);
        img.classList.remove('hidden');
        empty.classList.add('hidden');
        caption.textContent = `#${{idx + 1}} ${{model.name}} (${{model.release_date}}) · ${{fmtNum(run.latency_s, 's', 2)}} · ${{run.width ?? '—'}}×${{run.height ?? '—'}} · ${{fmtUsd(run.est_cost_usd)}}`;
        zoomBtn.disabled = false;
      }} else if (run && run.status === 'placeholder') {{
        img.classList.add('hidden');
        empty.classList.remove('hidden');
        buildEmptyNode(empty, `RESERVED SLOT #${{idx + 1}}`, model.name, 'Ready for launch day. Run run_nb3.py --model-id <id> to populate this slot.');
        caption.textContent = `#${{idx + 1}} ${{model.name}} · Reserved Slot`;
        zoomBtn.disabled = true;
      }} else {{
        img.classList.add('hidden');
        empty.classList.remove('hidden');
        buildEmptyNode(empty, '', (run?.status || 'N/A').toUpperCase(), run?.reason || 'No output available.');
        caption.textContent = `#${{idx + 1}} ${{model.name}} · ${{run?.status || 'N/A'}}`;
        zoomBtn.disabled = true;
      }}
    }}

    document.querySelectorAll('.spotlight-view').forEach(container => {{
      container.querySelectorAll('.tab-btn').forEach(btn => {{
        btn.addEventListener('click', () => updateSpotlight(container, Number(btn.dataset.tabIndex)));
      }});
      container.querySelectorAll('.nav-arrow').forEach(btn => {{
        btn.addEventListener('click', () => {{
          const vis = visibleModelIndices();
          if (!vis.length) return;
          const cur = Number(container.dataset.activeIndex || 0);
          const pos = Math.max(0, vis.indexOf(cur));
          const step = Number(btn.dataset.step);
          const nextIdx = vis[(pos + step + vis.length) % vis.length];
          updateSpotlight(container, nextIdx);
        }});
      }});
      container.querySelector('.spotlight-zoom').addEventListener('click', () => {{
        lbPromptId = container.dataset.spotlightPrompt;
        lbIndex = Number(container.dataset.activeIndex || 0);
        renderLightbox();
        lbDlg.showModal();
      }});
    }});

    // Per-Model 4-Turn Sequence Switcher
    function activateSeqModel(key) {{
      document.querySelectorAll('[data-seq-model]').forEach(b => {{
        const active = b.dataset.seqModel === key;
        b.classList.toggle('active', active);
        b.setAttribute('aria-selected', String(active));
      }});
      document.querySelectorAll('[data-seq-panel]').forEach(p => {{
        p.classList.toggle('hidden', p.dataset.seqPanel !== key);
      }});
    }}
    document.querySelectorAll('[data-seq-model]').forEach(btn => {{
      btn.addEventListener('click', () => activateSeqModel(btn.dataset.seqModel));
    }});

    // Category filter
    document.querySelectorAll('[data-category].chip').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('[data-category].chip').forEach(b => {{
          const act = b === btn;
          b.classList.toggle('active', act);
          b.setAttribute('aria-pressed', String(act));
        }});
        const cat = btn.dataset.category;
        document.querySelectorAll('.prompt-section').forEach(sec => {{
          sec.classList.toggle('hidden', cat !== 'all' && sec.dataset.category !== cat);
        }});
      }});
    }});

    // Model visibility toggles (syncs Grid, Spotlight, Sequence Viewer)
    document.querySelectorAll('[data-model-toggle]').forEach(chk => {{
      chk.addEventListener('change', () => {{
        const key = chk.dataset.modelToggle;
        const idx = DATA.models.findIndex(m => m.key === key);
        document.querySelectorAll(`.card[data-model="${{key}}"]`).forEach(card => {{
          card.classList.toggle('hidden', !chk.checked);
        }});
        document.querySelectorAll(`.tab-btn[data-model-key="${{key}}"]`).forEach(btn => {{
          btn.classList.toggle('hidden', !chk.checked);
        }});
        document.querySelectorAll(`[data-seq-model="${{key}}"]`).forEach(btn => {{
          btn.classList.toggle('hidden', !chk.checked);
        }});
        // Auto-advance any Spotlight currently pointing at a hidden model
        document.querySelectorAll('.spotlight-view').forEach(container => {{
          if (Number(container.dataset.activeIndex) === idx && !chk.checked) {{
            updateSpotlight(container, idx);
          }}
        }});
        // Auto-advance Sequence Viewer if its active model was hidden
        const activeSeq = document.querySelector('[data-seq-model].active');
        if (activeSeq && activeSeq.dataset.seqModel === key && !chk.checked) {{
          const firstVis = DATA.models.find(m => isModelVisible(m.key));
          if (firstVis) activateSeqModel(firstVis.key);
        }}
      }});
    }});

    // Lightbox with keyboard navigation (skips hidden & non-ok slots)
    const lbDlg = document.getElementById('lightboxDialog');
    let lbPromptId = null;
    let lbIndex = 0;

    function okVisibleIndicesForPrompt(promptId) {{
      return DATA.models
        .map((m, i) => {{
          if (!isModelVisible(m.key)) return -1;
          const r = runMap.get(`${{promptId}}::${{m.key}}`);
          return (r && r.status === 'ok' && r.image_rel_path) ? i : -1;
        }})
        .filter(i => i >= 0);
    }}

    function renderLightbox() {{
      const prompt = DATA.prompts.find(p => p.id === lbPromptId);
      const valid = okVisibleIndicesForPrompt(lbPromptId);
      if (valid.length && !valid.includes(lbIndex)) lbIndex = valid[0];
      const model = DATA.models[lbIndex];
      const run = runMap.get(`${{lbPromptId}}::${{model.key}}`);
      document.getElementById('lbTitle').textContent = `${{prompt.title}} — #${{lbIndex + 1}} ${{model.name}} (${{model.release_date}})`;
      const img = document.getElementById('lbImg');
      const meta = document.getElementById('lbMeta');
      if (run && run.status === 'ok' && run.image_rel_path) {{
        setImageLoading(img, run.image_rel_path);
        img.style.display = 'inline-block';
        meta.textContent = `${{run.width ?? '—'}}×${{run.height ?? '—'}} | ${{fmtNum(run.latency_s, 's', 2)}} | ~${{fmtUsd(run.est_cost_usd)}} | model: ${{run.model_id_used}}`;
      }} else {{
        img.style.display = 'none';
        meta.textContent = run ? `${{run.status.toUpperCase()}}: ${{run.reason || ''}}` : 'No result';
      }}
    }}

    document.querySelectorAll('[data-lightbox-prompt]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        lbPromptId = btn.dataset.lightboxPrompt;
        lbIndex = Number(btn.dataset.lightboxIndex);
        renderLightbox();
        lbDlg.showModal();
      }});
    }});
    function stepLightbox(delta) {{
      const valid = okVisibleIndicesForPrompt(lbPromptId);
      if (!valid.length) return;
      const pos = Math.max(0, valid.indexOf(lbIndex));
      lbIndex = valid[(pos + delta + valid.length) % valid.length];
      renderLightbox();
    }}
    document.getElementById('lbPrev').addEventListener('click', () => stepLightbox(-1));
    document.getElementById('lbNext').addEventListener('click', () => stepLightbox(1));
    document.getElementById('lbClose').addEventListener('click', () => lbDlg.close());
    lbDlg.addEventListener('click', e => backdropClickClose(lbDlg, e));
    document.addEventListener('keydown', e => {{
      if (!lbDlg.open) return;
      if (e.key === 'ArrowLeft') stepLightbox(-1);
      if (e.key === 'ArrowRight') stepLightbox(1);
    }});

    // A/B Slider Dialog (visible ok models only, pointer drag + aligned stage aspect ratio)
    const abDlg = document.getElementById('abDialog');
    const abSelectA = document.getElementById('abSelectA');
    const abSelectB = document.getElementById('abSelectB');
    const abRange = document.getElementById('abRange');
    const abOverlay = document.getElementById('abOverlay');
    const abDivider = document.getElementById('abDivider');
    const abStage = document.getElementById('abStage');
    const abTagA = document.getElementById('abTagA');
    const abTagB = document.getElementById('abTagB');
    let abPromptId = null;

    function updateAbSplit() {{
      const pct = Number(abRange.value);
      abOverlay.style.clipPath = `inset(0 ${{100 - pct}}% 0 0)`;
      abDivider.style.left = `${{pct}}%`;
    }}
    function updateAbImages() {{
      const runA = runMap.get(`${{abPromptId}}::${{abSelectA.value}}`);
      const runB = runMap.get(`${{abPromptId}}::${{abSelectB.value}}`);
      const mA = DATA.models.find(m => m.key === abSelectA.value);
      const mB = DATA.models.find(m => m.key === abSelectB.value);
      abTagA.textContent = mA ? `A: ${{mA.name}}` : '';
      abTagB.textContent = mB ? `B: ${{mB.name}}` : '';
      if (runA?.image_rel_path) setImageLoading(document.getElementById('abImgA'), runA.image_rel_path);
      if (runB?.image_rel_path) setImageLoading(document.getElementById('abImgB'), runB.image_rel_path);
    }}

    document.querySelectorAll('[data-compare-prompt]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        abPromptId = btn.dataset.comparePrompt;
        const prompt = DATA.prompts.find(p => p.id === abPromptId);
        document.getElementById('abTitle').textContent = `A/B Comparison — ${{prompt.title}}`;
        const [aw, ah] = (prompt.aspect_ratio || '16:9').split(':').map(Number);
        if (aw && ah) abStage.style.aspectRatio = `${{aw}} / ${{ah}}`;

        const okModels = DATA.models.filter(m => {{
          if (!isModelVisible(m.key)) return false;
          const r = runMap.get(`${{abPromptId}}::${{m.key}}`);
          return r && r.status === 'ok' && r.image_rel_path;
        }});
        if (okModels.length < 2) {{
          alert('Need at least 2 visible successful model outputs for this prompt to compare.');
          return;
        }}
        abSelectA.replaceChildren(...okModels.map(m => new Option(m.name, m.key)));
        abSelectB.replaceChildren(...okModels.map(m => new Option(m.name, m.key)));
        abSelectA.value = okModels[0].key;
        abSelectB.value = okModels[okModels.length - 1].key;
        abRange.value = 50;
        updateAbImages();
        updateAbSplit();
        abDlg.showModal();
      }});
    }});
    abSelectA.addEventListener('change', updateAbImages);
    abSelectB.addEventListener('change', updateAbImages);
    abRange.addEventListener('input', updateAbSplit);
    abStage.addEventListener('pointerdown', e => {{
      const move = ev => {{
        const rect = abStage.getBoundingClientRect();
        const pct = Math.max(0, Math.min(100, ((ev.clientX - rect.left) / rect.width) * 100));
        abRange.value = String(Math.round(pct));
        updateAbSplit();
      }};
      move(e);
      abStage.setPointerCapture(e.pointerId);
      abStage.addEventListener('pointermove', move);
      abStage.addEventListener('pointerup', () => abStage.removeEventListener('pointermove', move), {{ once: true }});
    }});
    document.getElementById('abClose').addEventListener('click', () => abDlg.close());
    abDlg.addEventListener('click', e => backdropClickClose(abDlg, e));
  </script>
</body>
</html>
"""


def generate_all(output_dir: Path) -> None:
    results_file = output_dir / "results.json"
    if not results_file.exists():
        raise FileNotFoundError(f"Missing {results_file}. Run benchmark.py first.")

    data = json.loads(results_file.read_text(encoding="utf-8"))
    summaries = compute_model_summaries(data)

    html_path = output_dir / "comparison.html"
    html_path.write_text(build_html(data, summaries), encoding="utf-8")

    md_path = output_dir / "article_metrics.md"
    md_path.write_text(build_article_metrics_md(data, summaries), encoding="utf-8")

    print(f"Built HTML viewer:   {html_path}")
    print(f"Built article stats: {md_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build HTML gallery and article metrics from results.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    try:
        generate_all(args.output_dir)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
