"""refarch command line.

  refarch validate              check every architecture for gaps
  refarch build                 validate, then generate docs/
  refarch build --check         fail if docs/ is out of date (for CI)
  refarch new my-architecture   start a new architecture from the template
  refarch coverage              framework coverage summary in the terminal
  refarch export -o out.json    everything as one JSON file, for websites and other tools
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .model import ARCH_ID_RE, load_architectures, load_frameworks, validate
from .render import architecture_markdown, coverage_markdown, index_markdown


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _load(root: Path):
    frameworks = load_frameworks(root / "frameworks")
    archs = load_architectures(root / "architectures")
    return frameworks, archs


def _validate_all(frameworks, archs) -> list[str]:
    errors: list[str] = []
    for a in archs:
        errors += validate(a, frameworks)
    return errors


def cmd_validate(a) -> int:
    frameworks, archs = _load(a.root)
    errors = _validate_all(frameworks, archs)
    for e in errors:
        print(f"  ✗ {e}")
    if errors:
        log(f"{len(errors)} problem(s) in {len(archs)} architecture(s)")
        return 1
    for arch in archs:
        print(f"  ✓ {arch['id']}: {len(arch['threats'])} threats, {len(arch['controls'])} controls, "
              f"every threat covered")
    log(f"{len(archs)} architecture(s) valid")
    return 0


def render_all(root: Path, frameworks, archs) -> dict[Path, str]:
    docs = root / "docs"
    files = {docs / "README.md": index_markdown(archs), docs / "coverage.md": coverage_markdown(archs, frameworks)}
    for arch in archs:
        source = f"architectures/{Path(arch['_path']).name}"
        files[docs / f"{arch['id']}.md"] = architecture_markdown(arch, frameworks, source)
    return files


def cmd_build(a) -> int:
    frameworks, archs = _load(a.root)
    errors = _validate_all(frameworks, archs)
    if errors:
        for e in errors:
            print(f"  ✗ {e}")
        log("fix these first: docs are only built from complete architectures")
        return 1
    files = render_all(a.root, frameworks, archs)
    if a.check:
        stale = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"  out of date: {p.relative_to(a.root)}")
        if stale:
            log("docs/ is out of date: run 'refarch build' and commit the result")
            return 1
        log("docs/ is up to date")
        return 0
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        print(f"  wrote {p.relative_to(a.root)}")
    return 0


def cmd_new(a) -> int:
    if not ARCH_ID_RE.match(a.id):
        log("id must be lowercase letters, digits and hyphens, e.g. secure-cloud-landing-zone")
        return 2
    target = a.root / "architectures" / f"{a.id}.yml"
    if target.exists():
        log(f"{target} already exists")
        return 1
    template = (a.root / "templates" / "architecture.yml").read_text(encoding="utf-8")
    target.write_text(template.replace("my-architecture", a.id), encoding="utf-8")
    log(f"created {target.relative_to(a.root)}. Fill it in, then run: refarch validate")
    return 0


def cmd_coverage(a) -> int:
    frameworks, archs = _load(a.root)
    for fw in frameworks.values():
        covered = {str(r) for arch in archs for x in arch.get("controls", []) + arch.get("threats", [])
                   for r in (x.get("frameworks") or {}).get(fw.id, [])}
        if not covered:
            continue
        print(f"\n{fw.name}: {len(covered & set(fw.items))} of {len(fw.items)} addressed")
        missing = [f"{k} {v}" for k, v in fw.items.items() if k not in covered]
        for m in missing:
            print(f"  not yet: {m}")
    return 0


def cmd_export(a) -> int:
    frameworks, archs = _load(a.root)
    errors = _validate_all(frameworks, archs)
    if errors:
        log("fix validation errors first (refarch validate)")
        return 1
    data = {
        "frameworks": {f.id: {"name": f.name, "url": f.url, "items": f.items} for f in frameworks.values()},
        "architectures": [{k: v for k, v in arch.items() if not k.startswith("_")} for arch in archs],
    }
    Path(a.out).write_text(json.dumps(data, indent=2), encoding="utf-8")
    log(f"wrote {a.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="refarch", description="Security reference architectures as code.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--root", type=Path, default=Path("."), help="repository folder (default: current folder)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate", help="check every architecture for gaps").set_defaults(func=cmd_validate)
    b = sub.add_parser("build", help="validate, then generate docs/")
    b.add_argument("--check", action="store_true", help="only check that docs/ is up to date")
    b.set_defaults(func=cmd_build)
    n = sub.add_parser("new", help="create a new architecture from the template")
    n.add_argument("id", help="e.g. secure-cloud-landing-zone")
    n.set_defaults(func=cmd_new)
    sub.add_parser("coverage", help="framework coverage summary").set_defaults(func=cmd_coverage)
    e = sub.add_parser("export", help="export everything as one JSON file")
    e.add_argument("-o", "--out", default="refarch.json")
    e.set_defaults(func=cmd_export)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
