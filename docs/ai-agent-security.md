<!-- Generated from architectures/ai-agent-security.yml. Edit that file, then run: refarch build -->

# Secure AI Agents and LLM Applications

**Version** 1.0 · **Status** stable · **13** components · **10** threats · **15** controls · **5** rollout phases

Run AI assistants and agents that read company data and call tools, without letting prompt injection, over-broad permissions or leaked context turn them into an attacker's tool.

## The problem

An AI agent reads untrusted text (emails, web pages, documents) and can act through tools (send email, query databases, run code). Anything it reads can try to give it instructions. If the agent holds broad credentials or acts without checks, one poisoned document can make it leak data or take harmful actions. The model can't be relied on to tell instructions from data, so the protection has to come from the architecture around it.

## Use this when

- You're building an internal assistant, copilot or agent that uses retrieval (RAG) or tools.
- You're connecting agents to business systems through APIs or MCP servers.
- You need to show auditors how AI use is controlled and logged.

## Not covered here

- Training or fine-tuning pipelines and model hosting security in depth.
- Choosing whether a use case is appropriate for AI (governance decisions upstream of this design).

## Assumptions

- Users sign in through the company identity provider.
- The model may be a hosted API or self-hosted; the controls are the same.
- Tools are reached through an API layer you control, not directly from the model.

## Architecture

```mermaid
flowchart TB
  subgraph z_users["People"]
    user["User"]
    approver["Human approver"]
  end
  subgraph z_untrusted["Untrusted content"]
    content["External content"]
  end
  subgraph z_app["AI application"]
    gateway["AI gateway"]
    guardrails["Input and output guardrails"]
    orchestrator["Agent orchestrator"]
  end
  subgraph z_model["Model"]
    llm["Language model"]
  end
  subgraph z_tools["Tools and data"]
    vectordb["Retrieval index"]
    tool_broker["Tool broker"]
    business_apps["Business systems"]
    sandbox["Code sandbox"]
  end
  subgraph z_ops["Operations and governance"]
    registry["Model, prompt and tool registry"]
    telemetry["AI telemetry and SIEM"]
  end
  user -->|"Signed-in request"| gateway
  gateway -->|"Input screening"| guardrails
  guardrails -->|"Screened request"| orchestrator
  content -->|"Untrusted data, never instructions"| orchestrator
  orchestrator -->|"Prompt without secrets"| llm
  orchestrator -->|"Retrieval filtered by the user's permissions"| vectordb
  orchestrator -->|"Structured tool requests"| tool_broker
  tool_broker -->|"Approval for high-impact actions"| approver
  tool_broker -->|"Scoped, short-lived credentials"| business_apps
  tool_broker -->|"Isolated code execution"| sandbox
  orchestrator -->|"Output screening"| guardrails
  registry -->|"Approved versions only"| orchestrator
  gateway -->|"Calls, tokens, cost"| telemetry
  tool_broker -->|"Tool calls and approvals"| telemetry
```

## Components

| Component | Zone | What it does | Examples |
|---|---|---|---|
| **User** | People | Signs in and asks the assistant or agent to do something. |  |
| **Human approver** | People | Confirms high-impact actions before they run, often the user themselves. |  |
| **External content** | Untrusted content | Emails, web pages, tickets, uploaded files and tool results. Any of it can contain hidden instructions. |  |
| **AI gateway** | AI application | Authenticates users, routes to models, enforces rate, token and spend limits, and logs every call. | LiteLLM, Kong AI Gateway, cloud API gateways |
| **Input and output guardrails** | AI application | Screens inputs for injection and policy violations, and redacts secrets and personal data from outputs. | NeMo Guardrails, Llama Guard, Azure AI Content Safety, Amazon Bedrock Guardrails |
| **Agent orchestrator** | AI application | Holds the instructions, plans steps, retrieves context and requests tool calls. | LangGraph, Semantic Kernel, custom code |
| **Language model** | Model | Generates text and tool-call requests. Treated as untrusted, because it can be manipulated. | Hosted model API, self-hosted open-weight model |
| **Retrieval index** | Tools and data | Searchable company knowledge for RAG, with document permissions kept alongside the content. | pgvector, Pinecone, OpenSearch, Azure AI Search |
| **Tool broker** | Tools and data | The only path from the agent to real systems. Enforces the tool allowlist, holds scoped credentials and asks for approval. | MCP gateway, API gateway with policy engine |
| **Business systems** | Tools and data | Email, CRM, ticketing, databases and internal APIs the agent is allowed to use. |  |
| **Code sandbox** | Tools and data | Runs generated code in an isolated, short-lived environment without network access by default. | gVisor, Firecracker microVMs, managed code interpreters |
| **Model, prompt and tool registry** | Operations and governance | Versioned, reviewed models, system prompts and tool definitions, with evaluation results attached. |  |
| **AI telemetry and SIEM** | Operations and governance | Records prompts, retrieved documents, tool calls, approvals and model versions, and runs detections. |  |

## Threats and how they're covered

| ID | Threat | Covered by | OWASP LLM |
|---|---|---|---|
| TH-01 | **Direct prompt injection**: A user crafts input that overrides the agent's instructions or safety rules. | [CT-04](#ct-04), [CT-05](#ct-05), [CT-12](#ct-12) | LLM01:2026 |
| TH-02 | **Indirect prompt injection**: Instructions hidden in an email, web page or document the agent reads make it act for the attacker. | [CT-03](#ct-03), [CT-04](#ct-04), [CT-12](#ct-12) | LLM01:2026 |
| TH-03 | **Excessive agency**: The agent has more tools, permissions or autonomy than its task needs, so a manipulation or mistake causes real damage. | [CT-01](#ct-01), [CT-02](#ct-02), [CT-03](#ct-03), [CT-09](#ct-09), [CT-13](#ct-13), [CT-15](#ct-15) | LLM03:2026 |
| TH-04 | **Sensitive data disclosure**: The agent reveals data the user isn't allowed to see, including through retrieval that ignores permissions. | [CT-01](#ct-01), [CT-05](#ct-05), [CT-06](#ct-06) | LLM02:2026, LLM09:2026 |
| TH-05 | **Hidden context exposure**: System prompts, tool definitions or credentials placed in the model's context are extracted. | [CT-02](#ct-02), [CT-07](#ct-07) | LLM08:2026 |
| TH-06 | **Improper output handling**: Model output is used directly in a browser, query, shell or API call, leading to XSS, injection or code execution. | [CT-08](#ct-08), [CT-09](#ct-09) | LLM10:2026 |
| TH-07 | **Poisoned supply chain and data**: A malicious model, plugin, MCP server or poisoned knowledge-base document changes the agent's behavior. | [CT-11](#ct-11), [CT-12](#ct-12), [CT-15](#ct-15) | LLM04:2026, LLM05:2026 |
| TH-08 | **Unbounded consumption**: Loops, abuse or floods of requests drive up cost or take the service down. | [CT-10](#ct-10), [CT-13](#ct-13) | LLM06:2026 |
| TH-09 | **Acting on wrong answers**: Confident but incorrect output is trusted for decisions with real consequences. | [CT-03](#ct-03), [CT-12](#ct-12), [CT-14](#ct-14) | LLM07:2026 |
| TH-10 | **No audit trail**: Nobody can reconstruct what the agent read, decided and did, so incidents can't be investigated. | [CT-13](#ct-13) |  |

## Controls

### CT-01

**Agents act with the user's identity and permissions** · Foundational

Authenticate users at the gateway and pass their identity through to tools and retrieval. Never give an agent a shared service account that can do more than the user can.

- **Where:** AI gateway, Tool broker
- **Mitigates:** TH-03 Excessive agency, TH-04 Sensitive data disclosure
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 6 Access Control Management

### CT-02

**Least-privilege tool allowlist with brokered credentials** · Foundational

Each agent gets only the tools its job needs, with the narrowest scopes. The broker holds short-lived credentials and attaches them to approved calls. The model never sees them.

- **Where:** Tool broker
- **Mitigates:** TH-03 Excessive agency, TH-05 Hidden context exposure
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 5 Account Management; 6 Access Control Management

### CT-03

**Human approval for high-impact actions** · Foundational

Payments, deletions, permission changes, external emails and anything irreversible need explicit confirmation, showing exactly what will happen, before the broker executes it.

- **Where:** Tool broker, Human approver
- **Mitigates:** TH-03 Excessive agency, TH-02 Indirect prompt injection, TH-09 Acting on wrong answers
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; GV.RR Roles, Responsibilities, and Authorities
- **CIS v8.1:** 6 Access Control Management

### CT-04

**Untrusted content stays data** · Foundational

Label and isolate retrieved and external content from instructions, strip hidden text and invisible Unicode, and never let content read in a session unlock privileged tools without approval.

- **Where:** Agent orchestrator, Input and output guardrails
- **Mitigates:** TH-02 Indirect prompt injection, TH-01 Direct prompt injection
- **CSF 2.0:** PR.PS Platform Security; PR.DS Data Security
- **CIS v8.1:** 16 Application Software Security

### CT-05

**Input and output guardrails** · Recommended

Screen inputs with injection and policy classifiers, and redact secrets and personal data from outputs. Treat guardrails as one layer: they reduce risk but can be bypassed.

- **Where:** Input and output guardrails
- **Mitigates:** TH-01 Direct prompt injection, TH-04 Sensitive data disclosure
- **CSF 2.0:** PR.DS Data Security; DE.CM Continuous Monitoring
- **CIS v8.1:** 3 Data Protection; 16 Application Software Security

### CT-06

**Permission-aware retrieval** · Foundational

Store document permissions with every indexed chunk and filter at query time by the user's access. Keep separate indexes per tenant or sensitivity level.

- **Where:** Retrieval index, Agent orchestrator
- **Mitigates:** TH-04 Sensitive data disclosure
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; PR.DS Data Security
- **CIS v8.1:** 3 Data Protection; 6 Access Control Management

### CT-07

**Nothing secret in the prompt** · Foundational

Keep credentials, internal URLs and sensitive business rules out of system prompts and tool descriptions. Assume anything in the model's context can be read out.

- **Where:** Agent orchestrator, Model, prompt and tool registry
- **Mitigates:** TH-05 Hidden context exposure
- **CSF 2.0:** PR.DS Data Security
- **CIS v8.1:** 3 Data Protection; 16 Application Software Security

### CT-08

**Validate model output before use** · Foundational

Require structured output with schemas, validate tool arguments, encode output for the place it's used (HTML, SQL, shell), and never execute model output directly.

- **Where:** Agent orchestrator, Tool broker
- **Mitigates:** TH-06 Improper output handling
- **CSF 2.0:** PR.PS Platform Security
- **CIS v8.1:** 16 Application Software Security

### CT-09

**Sandboxed code execution** · Recommended

Run generated code in short-lived, isolated sandboxes with no network access by default, strict CPU, memory and time limits, and no access to credentials.

- **Where:** Code sandbox
- **Mitigates:** TH-06 Improper output handling, TH-03 Excessive agency
- **CSF 2.0:** PR.PS Platform Security; PR.IR Technology Infrastructure Resilience
- **CIS v8.1:** 4 Secure Configuration of Enterprise Assets and Software; 16 Application Software Security

### CT-10

**Rate, token and spend limits** · Recommended

Set per-user and per-agent limits on requests, tokens, tool calls and cost, detect loops, and cut off runaway sessions automatically.

- **Where:** AI gateway
- **Mitigates:** TH-08 Unbounded consumption
- **CSF 2.0:** PR.IR Technology Infrastructure Resilience
- **CIS v8.1:** 16 Application Software Security

### CT-11

**Controlled AI supply chain** · Recommended

Use only approved models, prompts, plugins and MCP servers from the registry, pin versions, review third-party tools before use, and track where knowledge-base content comes from.

- **Where:** Model, prompt and tool registry, Retrieval index
- **Mitigates:** TH-07 Poisoned supply chain and data
- **CSF 2.0:** GV.SC Cybersecurity Supply Chain Risk Management; ID.AM Asset Management
- **CIS v8.1:** 2 Inventory and Control of Software Assets; 15 Service Provider Management; 16 Application Software Security

### CT-12

**Evaluations and red teaming before every release** · Recommended

Run prompt-injection, data-leak and jailbreak test suites, plus task accuracy checks, before deploying any change to the model, prompt, tools or retrieval data.

- **Where:** Model, prompt and tool registry
- **Mitigates:** TH-01 Direct prompt injection, TH-02 Indirect prompt injection, TH-07 Poisoned supply chain and data, TH-09 Acting on wrong answers
- **CSF 2.0:** ID.RA Risk Assessment; ID.IM Improvement
- **CIS v8.1:** 16 Application Software Security; 18 Penetration Testing

### CT-13

**Complete AI telemetry** · Foundational

Log prompts, retrieved document IDs, tool calls with arguments, approvals, model and prompt versions and cost, then send them to the SIEM with detections for injection attempts and unusual tool use.

- **Where:** AI telemetry and SIEM, AI gateway, Tool broker
- **Mitigates:** TH-10 No audit trail, TH-03 Excessive agency, TH-08 Unbounded consumption
- **CSF 2.0:** DE.CM Continuous Monitoring; DE.AE Adverse Event Analysis
- **CIS v8.1:** 8 Audit Log Management

### CT-14

**Grounded answers and user awareness** · Recommended

Show sources for answers, signal uncertainty, and train users that AI output needs checking before it's used for decisions with consequences.

- **Where:** Agent orchestrator
- **Mitigates:** TH-09 Acting on wrong answers
- **CSF 2.0:** PR.AT Awareness and Training
- **CIS v8.1:** 14 Security Awareness and Skills Training

### CT-15

**AI kill switch and incident playbook** · Advanced

Be able to disable an agent's tools, revoke its credentials and roll back a model or prompt version within minutes, with a rehearsed playbook for AI incidents.

- **Where:** Tool broker, Model, prompt and tool registry
- **Mitigates:** TH-03 Excessive agency, TH-07 Poisoned supply chain and data
- **CSF 2.0:** RS.MA Incident Management; RS.MI Incident Mitigation
- **CIS v8.1:** 17 Incident Response Management

## Rollout plan

**Phase 1: Limit the blast radius.** Even a fully manipulated agent can only do what a careful user could.

- [CT-01](#ct-01) Agents act with the user's identity and permissions
- [CT-02](#ct-02) Least-privilege tool allowlist with brokered credentials
- [CT-03](#ct-03) Human approval for high-impact actions
- [CT-07](#ct-07) Nothing secret in the prompt
- [CT-08](#ct-08) Validate model output before use

**Phase 2: Protect the data.** The agent only sees what the user may see, and untrusted text can't take control.

- [CT-06](#ct-06) Permission-aware retrieval
- [CT-04](#ct-04) Untrusted content stays data
- [CT-05](#ct-05) Input and output guardrails

**Phase 3: See everything.** Every action is recorded and costs are capped.

- [CT-13](#ct-13) Complete AI telemetry
- [CT-10](#ct-10) Rate, token and spend limits

**Phase 4: Assure changes.** No model, prompt or tool reaches production untested.

- [CT-11](#ct-11) Controlled AI supply chain
- [CT-12](#ct-12) Evaluations and red teaming before every release
- [CT-09](#ct-09) Sandboxed code execution

**Phase 5: Operate safely.** Users know the limits, and incidents can be stopped in minutes.

- [CT-14](#ct-14) Grounded answers and user awareness
- [CT-15](#ct-15) AI kill switch and incident playbook

## How to measure it

| Metric | Target |
|---|---|
| Tool calls using brokered | 100% |
| High-impact actions executed without approval | 0 |
| Prompt-injection test cases blocked or contained | 95%+, tracked per release |
| Agent sessions with full telemetry | 100% |
| Time to disable an agent's tools | Under 15 minutes |
| Agents with secrets in prompts or tool definitions | 0 |

## Framework coverage

**NIST Cybersecurity Framework 2.0**: 14 of 22 categories addressed

| CSF 2.0 | Name | Addressed by |
|---|---|---|
| GV.OC | Organizational Context | · |
| GV.RM | Risk Management Strategy | · |
| GV.RR | Roles, Responsibilities, and Authorities | CT-03 |
| GV.PO | Policy | · |
| GV.OV | Oversight | · |
| GV.SC | Cybersecurity Supply Chain Risk Management | CT-11 |
| ID.AM | Asset Management | CT-11 |
| ID.RA | Risk Assessment | CT-12 |
| ID.IM | Improvement | CT-12 |
| PR.AA | Identity Management, Authentication, and Access Control | CT-01, CT-02, CT-03, CT-06 |
| PR.AT | Awareness and Training | CT-14 |
| PR.DS | Data Security | CT-04, CT-05, CT-06, CT-07 |
| PR.PS | Platform Security | CT-04, CT-08, CT-09 |
| PR.IR | Technology Infrastructure Resilience | CT-09, CT-10 |
| DE.CM | Continuous Monitoring | CT-05, CT-13 |
| DE.AE | Adverse Event Analysis | CT-13 |
| RS.MA | Incident Management | CT-15 |
| RS.AN | Incident Analysis | · |
| RS.CO | Incident Response Reporting and Communication | · |
| RS.MI | Incident Mitigation | CT-15 |
| RC.RP | Incident Recovery Plan Execution | · |
| RC.CO | Incident Recovery Communication | · |

**CIS Critical Security Controls v8.1**: 11 of 18 controls addressed

| CIS v8.1 | Name | Addressed by |
|---|---|---|
| 1 | Inventory and Control of Enterprise Assets | · |
| 2 | Inventory and Control of Software Assets | CT-11 |
| 3 | Data Protection | CT-05, CT-06, CT-07 |
| 4 | Secure Configuration of Enterprise Assets and Software | CT-09 |
| 5 | Account Management | CT-02 |
| 6 | Access Control Management | CT-01, CT-02, CT-03, CT-06 |
| 7 | Continuous Vulnerability Management | · |
| 8 | Audit Log Management | CT-13 |
| 9 | Email and Web Browser Protections | · |
| 10 | Malware Defenses | · |
| 11 | Data Recovery | · |
| 12 | Network Infrastructure Management | · |
| 13 | Network Monitoring and Defense | · |
| 14 | Security Awareness and Skills Training | CT-14 |
| 15 | Service Provider Management | CT-11 |
| 16 | Application Software Security | CT-04, CT-05, CT-07, CT-08, CT-09, CT-10, CT-11, CT-12 |
| 17 | Incident Response Management | CT-15 |
| 18 | Penetration Testing | CT-12 |

**OWASP Top 10 for LLM Applications 2026**: 10 of 10 risks addressed

| OWASP LLM 2026 | Name | Addressed by |
|---|---|---|
| LLM01:2026 | Prompt Injection | TH-01, TH-02 |
| LLM02:2026 | Sensitive Information Disclosure | TH-04 |
| LLM03:2026 | Excessive Agency | TH-03 |
| LLM04:2026 | Supply Chain | TH-07 |
| LLM05:2026 | Data and Model Poisoning | TH-07 |
| LLM06:2026 | Unbounded Consumption | TH-08 |
| LLM07:2026 | Misinformation | TH-09 |
| LLM08:2026 | Hidden Context Exposure | TH-05 |
| LLM09:2026 | Vector and Embedding Weaknesses | TH-04 |
| LLM10:2026 | Improper Output Handling | TH-06 |

## References

- [OWASP GenAI Security Project: Top 10 for LLM Applications and Agentic Applications](https://genai.owasp.org/)
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
- [NIST AI 600-1: Generative AI Profile](https://doi.org/10.6028/NIST.AI.600-1)
- [MITRE ATLAS](https://atlas.mitre.org/)
