"""Generate Markdown documentation with Mermaid diagrams.

GitHub renders Mermaid inside Markdown, so the generated files are readable
directly on GitHub with no website or build step.
"""
from __future__ import annotations

from collections import defaultdict

from .model import Framework, by_id

PRIORITY_LABEL = {"foundational": "Foundational", "recommended": "Recommended", "advanced": "Advanced"}
FW_ORDER = ["nist-csf", "cis", "owasp-llm"]


def md(text) -> str:
    """Make text safe inside a Markdown table cell."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def _label(text) -> str:
    """Make text safe inside a quoted Mermaid label."""
    t = " ".join(str(text or "").split())
    return t.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")


def _fw_order(frameworks: dict[str, Framework]) -> list[str]:
    return [f for f in FW_ORDER if f in frameworks] + sorted(f for f in frameworks if f not in FW_ORDER)


def mermaid(arch: dict) -> str:
    lines = [f"flowchart {arch.get('direction', 'LR')}"]
    comps_by_zone = defaultdict(list)
    for c in arch["components"]:
        comps_by_zone[c["zone"]].append(c)
    for z in arch["zones"]:
        lines.append(f'  subgraph z_{z["id"]}["{_label(z["name"])}"]')
        for c in comps_by_zone.get(z["id"], []):
            lines.append(f'    {c["id"]}["{_label(c["name"])}"]')
        lines.append("  end")
    for f in arch["flows"]:
        arrow = "<-->" if f.get("both_ways") else "-->"
        label = f.get("label")
        lines.append(f'  {f["from"]} {arrow}|"{_label(label)}"| {f["to"]}' if label
                     else f'  {f["from"]} {arrow} {f["to"]}')
    return "\n".join(lines)


def _mapping(item: dict, fw_id: str) -> list[str]:
    return [str(x) for x in ((item.get("frameworks") or {}).get(fw_id) or [])]


def architecture_markdown(arch: dict, frameworks: dict[str, Framework], source: str) -> str:
    comps, threats, controls = by_id(arch["components"]), by_id(arch["threats"]), by_id(arch["controls"])
    order = _fw_order(frameworks)
    used_fws = [f for f in order if any(_mapping(c, f) for c in arch["controls"] + arch["threats"])]
    out: list[str] = []
    w = out.append

    w(f"<!-- Generated from {source}. Edit that file, then run: refarch build -->\n")
    w(f"# {arch['title']}\n")
    meta = [f"**Version** {arch.get('version', '1.0')}", f"**Status** {arch.get('status', 'draft')}",
            f"**{len(arch['components'])}** components", f"**{len(arch['threats'])}** threats",
            f"**{len(arch['controls'])}** controls", f"**{len(arch['rollout'])}** rollout phases"]
    w(" · ".join(meta) + "\n")
    w(" ".join(str(arch["summary"]).split()) + "\n")

    if arch.get("problem"):
        w("## The problem\n")
        w(" ".join(str(arch["problem"]).split()) + "\n")
    for key, title in (("when_to_use", "Use this when"), ("not_for", "Not covered here"),
                       ("assumptions", "Assumptions")):
        if arch.get(key):
            w(f"## {title}\n")
            out.extend(f"- {' '.join(str(x).split())}" for x in arch[key])
            w("")

    w("## Architecture\n")
    w("```mermaid\n" + mermaid(arch) + "\n```\n")

    w("## Components\n")
    w("| Component | Zone | What it does | Examples |\n|---|---|---|---|")
    zones = by_id(arch["zones"])
    for c in arch["components"]:
        w(f"| **{md(c['name'])}** | {md(zones[c['zone']]['name'])} | {md(c.get('role'))} | "
          f"{md(', '.join(c.get('examples') or []))} |")
    w("")

    w("## Threats and how they're covered\n")
    hdr = "| ID | Threat | Covered by |"
    sep = "|---|---|---|"
    if "owasp-llm" in used_fws:
        hdr, sep = hdr + " OWASP LLM |", sep + "---|"
    w(hdr + "\n" + sep)
    for t in arch["threats"]:
        covering = [c["id"] for c in arch["controls"] if t["id"] in (c.get("mitigates") or [])]
        row = (f"| {t['id']} | **{md(t['name'])}**: {md(t.get('description'))} | "
               f"{', '.join(f'[{cid}](#{cid.lower()})' for cid in covering)} |")
        if "owasp-llm" in used_fws:
            row += f" {', '.join(_mapping(t, 'owasp-llm'))} |"
        w(row)
    w("")

    w("## Controls\n")
    for c in arch["controls"]:
        w(f"### {c['id']}\n")
        w(f"**{c['name']}** · {PRIORITY_LABEL.get(c['priority'], c['priority'])}\n")
        w(" ".join(str(c.get("description", "")).split()) + "\n")
        w(f"- **Where:** {', '.join(comps[x]['name'] for x in c['where'])}")
        mitigates = ", ".join(f"{m} {threats[m]['name']}" for m in c["mitigates"])
        w(f"- **Mitigates:** {mitigates}")
        for fw_id in used_fws:
            refs = _mapping(c, fw_id)
            if refs:
                fw = frameworks[fw_id]
                w(f"- **{fw.short}:** " + "; ".join(f"{r} {fw.items[r]}" for r in refs))
        w("")

    w("## Rollout plan\n")
    for i, p in enumerate(arch["rollout"], 1):
        w(f"**Phase {i}: {md(p['name'])}.**" + (f" {' '.join(str(p['goal']).split())}" if p.get("goal") else ""))
        w("")
        out.extend(f"- [{cid}](#{cid.lower()}) {controls[cid]['name']}" for cid in p["controls"])
        w("")

    if arch.get("metrics"):
        w("## How to measure it\n")
        w("| Metric | Target |\n|---|---|")
        out.extend(f"| {md(m['name'])} | {md(m.get('target'))} |" for m in arch["metrics"])
        w("")

    w("## Framework coverage\n")
    for fw_id in used_fws:
        fw = frameworks[fw_id]
        hits = defaultdict(list)
        for c in arch["controls"]:
            for r in _mapping(c, fw_id):
                hits[r].append(c["id"])
        for t in arch["threats"]:
            for r in _mapping(t, fw_id):
                hits[r].append(t["id"])
        plural = {"category": "categories"}.get(fw.level, f"{fw.level or 'item'}s")
        w(f"**{fw.name}**: {len(hits)} of {len(fw.items)} {plural} addressed\n")
        w(f"| {fw.short} | Name | Addressed by |\n|---|---|---|")
        for ref, title in fw.items.items():
            ids = sorted(set(hits.get(ref, [])))
            w(f"| {ref} | {md(title)} | {', '.join(ids) if ids else '·'} |")
        w("")

    if arch.get("references"):
        w("## References\n")
        out.extend(f"- [{r['title']}]({r['url']})" for r in arch["references"])
        w("")
    return "\n".join(out).rstrip() + "\n"


def index_markdown(archs: list[dict]) -> str:
    out = ["<!-- Generated by refarch build. -->\n", "# Reference architectures\n",
           "| Architecture | What it's for | Threats | Controls |", "|---|---|---|---|"]
    for a in archs:
        out.append(f"| [{md(a['title'])}]({a['id']}.md) | {md(a['summary'])} | {len(a['threats'])} | "
                   f"{len(a['controls'])} |")
    out += ["", "See [coverage.md](coverage.md) for how all architectures map to each framework together."]
    return "\n".join(out) + "\n"


def coverage_markdown(archs: list[dict], frameworks: dict[str, Framework]) -> str:
    out = ["<!-- Generated by refarch build. -->\n", "# Framework coverage across all architectures\n",
           "Numbers are how many controls (and, for risk lists, threats) in each architecture address that item. "
           "A dot means the architecture doesn't address it. Rows that are dots across the board are gaps "
           "a new architecture could fill.\n"]
    for fw_id in _fw_order(frameworks):
        fw = frameworks[fw_id]
        relevant = [a for a in archs if any(_mapping(x, fw_id) for x in a["controls"] + a["threats"])]
        if not relevant:
            continue
        out.append(f"## {fw.name}\n")
        out.append("| " + fw.short + " | Name | " + " | ".join(md(a["title"]) for a in relevant) + " |")
        out.append("|---|---|" + "---|" * len(relevant))
        gaps = []
        for ref, title in fw.items.items():
            counts = [sum(ref in _mapping(x, fw_id) for x in a["controls"] + a["threats"]) for a in relevant]
            if not any(counts):
                gaps.append(f"{ref} {title}")
            out.append(f"| {ref} | {md(title)} | " + " | ".join(str(n) if n else "·" for n in counts) + " |")
        out.append("")
        if gaps:
            out.append(f"**Not addressed by any architecture yet:** {'; '.join(gaps)}\n")
    return "\n".join(out).rstrip() + "\n"
