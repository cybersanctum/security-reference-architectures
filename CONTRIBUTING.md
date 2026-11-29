# Contributing

Thanks for helping. New architectures, better controls, framework catalogs, corrections and diagram improvements are all welcome.

## Set up

```bash
git clone https://github.com/cybersanctum/security-reference-architectures.git
cd security-reference-architectures
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q
```

## The workflow

1. Edit or create a file in `architectures/` (start a new one with `refarch new <name>`).
2. Run `refarch validate` until it's clean.
3. Run `refarch build` to regenerate `docs/`.
4. Commit the YAML **and** the regenerated `docs/` together. CI fails if they don't match.
5. Optional: run `scripts/render-images.sh` to refresh the PNG diagrams.

Never edit files in `docs/` by hand: they're overwritten on every build.

## What makes a good architecture

- **Specific controls.** "Use phishing-resistant MFA (FIDO2 or passkeys), starting with admins" beats "use strong authentication".
- **Real threats.** Describe what an attacker does and what happens if it works.
- **Vendor-neutral.** Product names go in `examples`, and several are listed where possible.
- **Honest mappings.** Map a control to a framework item only if it genuinely supports it.
- **A realistic rollout.** Foundational controls first, each phase with a clear goal.
- **Credible references.** Standards, RFCs and official guidance, linked with https.

## Adding a framework

Create `frameworks/<name>.yml`:

```yaml
id: iso27001
name: ISO/IEC 27001:2022 Annex A
short: ISO 27001
level: control
url: https://www.iso.org/standard/27001
items:
  "A.5.1": Policies for information security
```

Controls can then use `frameworks: {iso27001: ["A.5.1"]}`. Only include item names you're allowed to publish.

## Pull requests

- One architecture or one change per pull request.
- `python -m pytest -q` must pass. It also checks that `docs/` is up to date.
- Explain in the description why a change improves the design.
