import copy
import json
import shutil
from pathlib import Path

import pytest
import yaml

from refarch import cli
from refarch.model import load_architecture, load_architectures, load_frameworks, validate
from refarch.render import architecture_markdown, mermaid, md

ROOT = Path(__file__).resolve().parents[1]
FRAMEWORKS = load_frameworks(ROOT / "frameworks")


def template() -> dict:
    a = yaml.safe_load((ROOT / "templates" / "architecture.yml").read_text())
    a["_path"] = "my-architecture.yml"
    return a


def errors_for(mutate) -> list[str]:
    a = template()
    mutate(a)
    return validate(a, FRAMEWORKS)


# ------------------------------------------------------------ shipped content

@pytest.mark.parametrize("path", sorted((ROOT / "architectures").glob("*.yml")), ids=lambda p: p.stem)
def test_every_shipped_architecture_is_valid(path):
    assert validate(load_architecture(path), FRAMEWORKS) == []


def test_template_is_valid():
    assert validate(template(), FRAMEWORKS) == []


def test_framework_catalogs():
    assert len(FRAMEWORKS["nist-csf"].items) == 22          # CSF 2.0 categories
    assert len(FRAMEWORKS["cis"].items) == 18               # CIS v8.1 controls
    assert len(FRAMEWORKS["owasp-llm"].items) == 10
    assert FRAMEWORKS["nist-csf"].group_of("PR.AA") == "Protect"


# ----------------------------------------------------------------- validation

@pytest.mark.parametrize("mutate, expected", [
    (lambda a: a["controls"][0].update(mitigates=[]), "doesn't mitigate any threat"),
    (lambda a: a["threats"].append({"id": "TH-02", "name": "Uncovered"}), "has no control that mitigates it"),
    (lambda a: a["controls"][0].update(where=["ghost"]), "unknown component 'ghost'"),
    (lambda a: a["controls"][0]["frameworks"].update({"nist-csf": ["PR.XX"]}), "isn't in NIST"),
    (lambda a: a["controls"][0]["frameworks"].pop("nist-csf"), "no NIST CSF 2.0 mapping"),
    (lambda a: a["controls"][0]["frameworks"].update({"iso": ["A.5"]}), "unknown framework 'iso'"),
    (lambda a: a["controls"][0].update(priority="urgent"), "priority must be one of"),
    (lambda a: a["rollout"][0].update(controls=[]), "isn't scheduled in any rollout phase"),
    (lambda a: a["rollout"].append({"name": "Again", "controls": ["CT-01"]}), "more than one rollout phase"),
    (lambda a: a["flows"].append({"from": "user", "to": "nowhere"}), "unknown 'to' component 'nowhere'"),
    (lambda a: a["components"][0].update(zone="mars"), "unknown zone 'mars'"),
    (lambda a: a["components"].append(dict(a["components"][0])), "duplicate component id 'user'"),
    (lambda a: a["components"][1].update(id="end"), "Mermaid keyword"),
    (lambda a: a["components"][1].update(id="Bad-Id"), "lowercase letters, digits and underscores"),
    (lambda a: a.update(id="other-name"), "must match the file name"),
    (lambda a: a.update(direction="sideways"), "direction must be one of"),
    (lambda a: a["references"].append({"title": "x", "url": "http://insecure"}), "https:// url"),
    (lambda a: a.pop("controls"), "missing required field 'controls'"),
])
def test_validation_catches(mutate, expected):
    errs = errors_for(mutate)
    assert any(expected in e for e in errs), errs


def test_yaml_syntax_error_is_one_readable_line(tmp_path):
    p = tmp_path / "broken.yml"
    p.write_text("id: broken\nflows:\n  - {from: a, to: b, label: Is it allowed?}\n")
    errs = validate(load_architecture(p), FRAMEWORKS)
    assert len(errs) == 1 and "YAML syntax error at line 3" in errs[0] and "quotes" in errs[0]


# ------------------------------------------------------------------ rendering

def test_mermaid_structure_and_escaping():
    a = template()
    a["components"][0]["name"] = 'User "admin" <root>'
    a["flows"].append({"from": "service", "to": "user", "label": "reply", "both_ways": True})
    out = mermaid(a)
    assert out.startswith("flowchart LR")
    assert 'subgraph z_users["Users"]' in out
    assert 'user["User #quot;admin#quot; #lt;root#gt;"]' in out
    assert 'service <-->|"reply"| user' in out


def test_markdown_cell_escaping():
    assert md("a | b\nc") == "a \\| b c"


def test_architecture_markdown_sections():
    a = load_architecture(ROOT / "architectures" / "ai-agent-security.yml")
    out = architecture_markdown(a, FRAMEWORKS, "architectures/ai-agent-security.yml")
    for section in ("## Architecture", "```mermaid", "## Threats and how they're covered", "## Controls",
                    "## Rollout plan", "## Framework coverage", "OWASP LLM"):
        assert section in out
    assert "flowchart TB" in out and "LLM03:2026" in out


# ------------------------------------------------------------------------ CLI

@pytest.fixture
def repo(tmp_path):
    for d in ("architectures", "frameworks", "templates"):
        shutil.copytree(ROOT / d, tmp_path / d)
    return tmp_path


def test_build_check_and_stale_docs(repo):
    assert cli.main(["--root", str(repo), "build", "--check"]) == 1      # no docs yet
    assert cli.main(["--root", str(repo), "build"]) == 0
    assert cli.main(["--root", str(repo), "build", "--check"]) == 0
    p = repo / "architectures" / "zero-trust-access.yml"
    p.write_text(p.read_text().replace("title: Zero Trust Access for the Workforce", "title: Changed"))
    assert cli.main(["--root", str(repo), "build", "--check"]) == 1      # docs now stale


def test_build_refuses_invalid(repo):
    p = repo / "architectures" / "enterprise-pki.yml"
    a = yaml.safe_load(p.read_text())
    a["threats"].append({"id": "TH-99", "name": "Nobody covers this"})
    p.write_text(yaml.safe_dump(a))
    assert cli.main(["--root", str(repo), "validate"]) == 1
    assert cli.main(["--root", str(repo), "build"]) == 1


def test_new_and_export(repo):
    assert cli.main(["--root", str(repo), "new", "secure-cloud-landing-zone"]) == 0
    assert cli.main(["--root", str(repo), "validate"]) == 0
    assert cli.main(["--root", str(repo), "new", "Bad Name"]) == 2
    out = repo / "all.json"
    assert cli.main(["--root", str(repo), "export", "-o", str(out)]) == 0
    data = json.loads(out.read_text())
    assert len(data["architectures"]) == 4 and "_path" not in data["architectures"][0]


def test_committed_docs_are_up_to_date():
    """The docs/ folder in the repo must match what the YAML generates."""
    assert cli.main(["--root", str(ROOT), "build", "--check"]) == 0
