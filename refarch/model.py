"""Load architectures and frameworks, and check that every architecture is complete.

An architecture is "complete" when every threat has at least one control, every
control mitigates something, runs somewhere, maps to NIST CSF 2.0 and is
scheduled in a rollout phase, and every reference points at something real.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")          # zones/components: safe in diagrams
ARCH_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")  # matches the file name
PRIORITIES = ("foundational", "recommended", "advanced")
DIRECTIONS = ("LR", "RL", "TB", "BT")
# words Mermaid treats as keywords: not allowed as zone or component ids
RESERVED = {"end", "graph", "subgraph", "flowchart", "style", "class", "classdef", "click",
            "default", "linkstyle", "direction", "call", "href"}
REQUIRED = ("id", "title", "summary", "zones", "components", "flows", "threats", "controls", "rollout")
REQUIRED_FRAMEWORK = "nist-csf"


@dataclass
class Framework:
    id: str
    name: str
    short: str
    level: str
    url: str
    items: dict[str, str]
    groups: dict[str, str] = field(default_factory=dict)

    def group_of(self, item: str) -> str:
        prefix = item.split(".")[0]
        return self.groups.get(prefix, "")


def load_frameworks(directory: Path) -> dict[str, Framework]:
    out = {}
    for path in sorted(Path(directory).glob("*.yml")):
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
        fw = Framework(d["id"], d["name"], d.get("short", d["id"]), d.get("level", ""), d.get("url", ""),
                       {str(k): str(v) for k, v in d["items"].items()}, d.get("groups") or {})
        out[fw.id] = fw
    return out


def load_architecture(path: Path) -> dict:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f"line {mark.line + 1}, column {mark.column + 1}" if mark else "unknown position"
        problem = getattr(exc, "problem", None) or str(exc)
        hint = " (tip: put text containing : , ? # or { } in quotes)"
        return {"_path": str(path), "_error": f"YAML syntax error at {where}: {problem}{hint}"}
    if not isinstance(data, dict):
        return {"_path": str(path), "_error": "file must contain a YAML mapping (key: value pairs)"}
    data["_path"] = str(path)
    return data


def load_architectures(directory: Path) -> list[dict]:
    return [load_architecture(p) for p in sorted(Path(directory).glob("*.yml"))]


def by_id(items: list[dict]) -> dict[str, dict]:
    return {i["id"]: i for i in items or [] if isinstance(i, dict) and "id" in i}


def _dupes(items: list[dict]) -> list[str]:
    seen, dup = set(), []
    for i in items or []:
        k = i.get("id")
        if k in seen:
            dup.append(k)
        seen.add(k)
    return dup


def validate(arch: dict, frameworks: dict[str, Framework]) -> list[str]:
    """Return a list of problems. An empty list means the architecture is complete."""
    errs: list[str] = []
    name = Path(arch.get("_path", "?")).name

    def err(msg: str):
        errs.append(f"{name}: {msg}")

    if arch.get("_error"):
        err(arch["_error"])
        return errs

    for key in REQUIRED:
        if not arch.get(key):
            err(f"missing required field '{key}'")
    if errs:
        return errs

    if not ARCH_ID_RE.match(arch["id"]):
        err(f"id '{arch['id']}' must be lowercase letters, digits and hyphens")
    if "_path" in arch and Path(arch["_path"]).stem != arch["id"]:
        err(f"id '{arch['id']}' must match the file name '{Path(arch['_path']).stem}.yml'")

    for section in ("zones", "components", "threats", "controls"):
        for d in _dupes(arch[section]):
            err(f"duplicate {section[:-1]} id '{d}'")

    zones, comps = by_id(arch["zones"]), by_id(arch["components"])
    threats, controls = by_id(arch["threats"]), by_id(arch["controls"])

    if arch.get("direction", "LR") not in DIRECTIONS:
        err(f"direction must be one of {', '.join(DIRECTIONS)}")
    for reserved in (set(zones) | set(comps)) & RESERVED:
        err(f"'{reserved}' is a Mermaid keyword: pick another zone or component id")
    for z in zones:
        if not ID_RE.match(z):
            err(f"zone id '{z}' must be lowercase letters, digits and underscores")
    for cid, c in comps.items():
        if not ID_RE.match(cid):
            err(f"component id '{cid}' must be lowercase letters, digits and underscores")
        if c.get("zone") not in zones:
            err(f"component '{cid}' is in unknown zone '{c.get('zone')}'")
        if not c.get("name"):
            err(f"component '{cid}' has no name")

    for i, f in enumerate(arch["flows"], 1):
        for end in ("from", "to"):
            if f.get(end) not in comps:
                err(f"flow #{i} has unknown '{end}' component '{f.get(end)}'")

    def check_frameworks(owner: str, mapping: dict | None):
        for fw_id, refs in (mapping or {}).items():
            fw = frameworks.get(fw_id)
            if fw is None:
                err(f"{owner} maps to unknown framework '{fw_id}' (known: {', '.join(sorted(frameworks))})")
                continue
            for ref in refs or []:
                if str(ref) not in fw.items:
                    err(f"{owner} maps to '{ref}', which isn't in {fw.name}")

    for tid, t in threats.items():
        if not t.get("name"):
            err(f"threat '{tid}' has no name")
        check_frameworks(f"threat '{tid}'", t.get("frameworks"))

    mitigated: set[str] = set()
    for cid, c in controls.items():
        owner = f"control '{cid}'"
        if not c.get("name"):
            err(f"{owner} has no name")
        if c.get("priority") not in PRIORITIES:
            err(f"{owner} priority must be one of {', '.join(PRIORITIES)}")
        if not c.get("where"):
            err(f"{owner} doesn't say where it applies ('where')")
        for w in c.get("where") or []:
            if w not in comps:
                err(f"{owner} applies to unknown component '{w}'")
        if not c.get("mitigates"):
            err(f"{owner} doesn't mitigate any threat")
        for m in c.get("mitigates") or []:
            if m not in threats:
                err(f"{owner} mitigates unknown threat '{m}'")
            mitigated.add(m)
        fws = c.get("frameworks") or {}
        if not fws.get(REQUIRED_FRAMEWORK):
            err(f"{owner} has no NIST CSF 2.0 mapping ('frameworks: {{nist-csf: [...]}}')")
        check_frameworks(owner, fws)

    for tid in threats:
        if tid not in mitigated:
            err(f"threat '{tid}' has no control that mitigates it")

    scheduled: dict[str, int] = {}
    for p in arch["rollout"]:
        for cid in p.get("controls") or []:
            if cid not in controls:
                err(f"rollout phase '{p.get('name')}' lists unknown control '{cid}'")
            elif cid in scheduled:
                err(f"control '{cid}' is scheduled in more than one rollout phase")
            scheduled[cid] = 1
    for cid in controls:
        if cid not in scheduled:
            err(f"control '{cid}' isn't scheduled in any rollout phase")

    for r in arch.get("references") or []:
        if not (r.get("title") and str(r.get("url", "")).startswith("https://")):
            err(f"reference '{r.get('title', '?')}' needs a title and an https:// url")
    return errs
