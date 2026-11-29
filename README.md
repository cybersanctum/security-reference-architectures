# Security Reference Architectures

[![ci](https://github.com/cybersanctum/security-reference-architectures/actions/workflows/ci.yml/badge.svg)](https://github.com/cybersanctum/security-reference-architectures/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-green)

**Ready-to-use security designs, written as code: diagrams, threats, controls, rollout plans and framework mappings you can read, adapt and check automatically.**

## Why this exists

Most security architecture lives in slide decks and wiki pages. It goes out of date, nobody can tell whether every risk is actually covered, and every team starts from a blank page.

This repository treats architecture like code:

- Each design is one **YAML file**: its components, data flows, threats, controls and rollout plan.
- A small tool **checks the design for gaps**: every threat needs a control, every control needs a place, a framework mapping and a rollout phase.
- **Documentation and diagrams are generated** from the YAML, so they never drift from the design.
- Every control is **mapped to NIST CSF 2.0 and the CIS Controls**, and AI controls to the **OWASP Top 10 for LLM Applications 2026**.

It's for security architects, engineers and leaders who want a solid starting point, and for anyone learning how these systems fit together.

## The architectures

| Architecture | What it's for | Threats | Controls |
|---|---|---|---|
| [Zero Trust Access for the Workforce](docs/zero-trust-access.md) | Replace network VPN access with per-application access based on identity and device health | 9 | 12 |
| [Enterprise PKI and Certificate Lifecycle](docs/enterprise-pki.md) | Run internal CAs safely, automate every certificate, prepare for 47-day certificates and post-quantum crypto | 9 | 14 |
| [Secure AI Agents and LLM Applications](docs/ai-agent-security.md) | Let AI agents use company data and tools without prompt injection turning them against you | 10 | 15 |

Each page includes:
- a diagram
- what every component does, with example products
- every threat and the controls that cover it
- controls with priorities and framework mappings
- a phased rollout plan
- metrics to track

[See how all of them map to each framework](docs/coverage.md).

![Secure AI agents architecture](docs/images/ai-agent-security.png)

## How to use it

**Just reading?** No installation needed. Open any architecture in [docs/](docs/README.md). GitHub draws the diagrams for you.

**Adapting it for your organization:**

1. **Fork or copy** this repository.
2. **Edit the YAML** in `architectures/`:
   - replace the example products with the ones you use
   - remove what doesn't apply, and add your own controls
   - put links to your internal policies in `references`
3. **Check and rebuild:**
   ```bash
   refarch validate      # tells you exactly what's missing
   refarch build         # regenerates docs/ with your changes
   ```
4. **Use the output:**
   - the rollout plan becomes your roadmap
   - the metrics become your KPIs
   - the framework coverage tables support audits and board reporting

## Quick start

You need Python 3.10 or newer.

```bash
git clone https://github.com/cybersanctum/security-reference-architectures.git
cd security-reference-architectures
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -e .

refarch validate                        # check every architecture
refarch build                           # regenerate docs/
refarch coverage                        # which framework areas are covered, and which aren't
```

## Commands

| Command | What it does |
|---|---|
| `refarch validate` | Checks every architecture and lists anything missing or inconsistent |
| `refarch build` | Validates, then writes `docs/` (one page per architecture, an index and a coverage matrix) |
| `refarch build --check` | Fails if `docs/` doesn't match the YAML. Used in CI. |
| `refarch new <name>` | Creates `architectures/<name>.yml` from the template, ready to fill in |
| `refarch coverage` | Shows which framework categories are covered and which aren't yet |
| `refarch export -o all.json` | Exports everything as one JSON file for portals, websites or other tools |

## What "valid" means

`refarch validate` checks that each architecture:

- covers **every threat** with at least one control
- has every control **mitigating a threat**, **applied to a component**, **mapped to NIST CSF 2.0** and **scheduled in exactly one rollout phase**
- references only components, zones, threats and framework IDs that actually exist
- uses an https link for every reference

If anything is wrong, it tells you the file, the item and the fix, including the line number for YAML typos.

## Scaling it up

- **Add an architecture:** `refarch new secure-cloud-landing-zone`, fill in the file, run `refarch validate`. The template explains every field and validates as-is, so you always start from something that works.
- **Add a framework:** drop a YAML file in `frameworks/` (ISO/IEC 27001 Annex A, SOC 2, PCI DSS or your own internal control catalog) with an `id`, `name` and `items`. Controls can then map to it, and validation checks every ID.
- **Enforce it in CI:** the included GitHub Action runs `validate`, `build --check` and the tests on every change, so a design with a gap can't be merged.
- **Feed other tools:** `refarch export` gives you all designs as JSON for an internal portal, a CMDB or an architecture website.
- **Make images for slides:** `scripts/render-images.sh` renders every diagram to PNG (needs [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli)).
- **Find what to build next:** `refarch coverage` lists framework categories that no architecture addresses yet. That's the roadmap below.

## Roadmap

Based on today's coverage gaps:

- Ransomware-resilient backup and recovery (CIS 10 and 11, CSF Recover)
- Secure cloud landing zone
- SASE rollout for branch offices
- Security operations and incident communications (CSF RS.AN, RS.CO, RC.CO)
- Security governance and risk management (CSF GV.OC, GV.RM, GV.OV)

## Good to know

- These are **reference designs**, a strong starting point. Adapt them to your environment, risk appetite and regulations.
- Framework mappings are at **NIST CSF 2.0 category level** and **CIS Controls level**. They show which areas a control supports, not a compliance certification.
- Product names are examples, not endorsements. Every design is vendor-neutral.

## Contributing

New architectures, better controls, extra framework catalogs and corrections are all welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. Free to use, change and share. Framework names belong to their respective owners (NIST, Center for Internet Security, OWASP Foundation).
