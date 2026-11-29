<!-- Generated from architectures/zero-trust-access.yml. Edit that file, then run: refarch build -->

# Zero Trust Access for the Workforce

**Version** 1.0 · **Status** stable · **11** components · **9** threats · **12** controls · **5** rollout phases

Give employees and contractors access to private applications and SaaS based on who they are, the health of their device and the application they need, instead of putting them on the network through a VPN.

## The problem

Traditional remote access puts a user on the network once the VPN accepts their password, and the network then trusts them. Stolen credentials, an infected laptop or an exploited VPN appliance give an attacker the same broad reach. Internet-facing VPN appliances have been among the most exploited systems of recent years, and a single phished session is often enough to start a breach.

## Use this when

- You're replacing or reducing a network VPN for remote and hybrid workers.
- You have SaaS and private applications and want one consistent access policy for both.
- You need to show auditors who can reach what, and why.

## Not covered here

- Machine-to-machine and workload access inside your data center or cloud (see a service mesh or workload identity design).
- Customer and partner identity (CIAM).

## Assumptions

- One identity provider is, or will become, the source of truth for workforce identities.
- Company devices are enrolled in device management and run an endpoint security agent.
- A security service edge (SSE) or ZTNA service is available, cloud-delivered or self-hosted.

## Architecture

```mermaid
flowchart LR
  subgraph z_users["Users and devices"]
    user["Workforce user"]
    device["Managed device"]
  end
  subgraph z_identity["Identity and policy"]
    idp["Identity provider"]
    mdm["Device management"]
    policy["Access policy engine"]
    pam["Privileged access management"]
  end
  subgraph z_edge["Security service edge"]
    sse["Security service edge"]
  end
  subgraph z_apps["Private applications"]
    connector["App connector"]
    private_app["Private applications"]
  end
  subgraph z_saas["SaaS"]
    saas_app["SaaS applications"]
  end
  subgraph z_soc["Security operations"]
    siem["SIEM and SOAR"]
  end
  user -->|"SSO with phishing-resistant MFA"| idp
  device -->|"Posture check-in"| mdm
  mdm -->|"Device compliance signal"| idp
  idp -->|"Identity, groups and risk"| policy
  device -->|"All traffic through the access client"| sse
  sse -->|"Is this request allowed?"| policy
  connector -->|"Outbound-only tunnel"| sse
  connector -->|"Only the approved app"| private_app
  sse -->|"Inline CASB and DLP"| saas_app
  idp -->|"SAML / OIDC federation"| saas_app
  pam -->|"Brokered admin sessions"| private_app
  idp -->|"Sign-in and risk logs"| siem
  sse -->|"Access and web logs"| siem
  pam -->|"Privileged session logs"| siem
```

## Components

| Component | Zone | What it does | Examples |
|---|---|---|---|
| **Workforce user** | Users and devices | Employee or contractor who signs in once and reaches only the apps their role allows. |  |
| **Managed device** | Users and devices | Company laptop or phone with disk encryption, endpoint detection and response, and the access client. | Windows, macOS, iOS, Android |
| **Identity provider** | Identity and policy | Single sign-on, phishing-resistant MFA, conditional access and the joiner-mover-leaver lifecycle. | Microsoft Entra ID, Okta, Ping Identity, Google Workspace |
| **Device management** | Identity and policy | Enrolls devices, enforces configuration baselines and reports compliance to the identity provider. | Microsoft Intune, Jamf, Workspace ONE |
| **Access policy engine** | Identity and policy | Decides each access request from identity, group, device health, location and risk (the policy decision point). | Conditional access, ZTNA policy engine |
| **Privileged access management** | Identity and policy | Grants admin rights just in time, brokers and records privileged sessions. | CyberArk, BeyondTrust, Delinea, Entra PIM |
| **Security service edge** | Security service edge | Enforces policy on every connection (the policy enforcement point) with ZTNA, secure web gateway, CASB and DLP. | Zscaler, Netskope, Palo Alto Prisma Access, Cloudflare One |
| **App connector** | Private applications | Runs next to private apps and dials out to the SSE, so apps need no inbound ports. |  |
| **Private applications** | Private applications | Internal web apps, SSH and RDP targets, file shares and APIs in data centers or cloud. |  |
| **SaaS applications** | SaaS | Business SaaS federated to the identity provider. | Microsoft 365, Salesforce, ServiceNow, Workday |
| **SIEM and SOAR** | Security operations | Collects identity, access and session logs, runs detections and automated response. | Splunk, Microsoft Sentinel, Google SecOps, Elastic |

## Threats and how they're covered

| ID | Threat | Covered by |
|---|---|---|
| TH-01 | **Credential phishing and MFA fatigue**: Stolen passwords, one-time codes or approved push prompts give an attacker a valid sign-in. | [CT-01](#ct-01), [CT-02](#ct-02), [CT-11](#ct-11) |
| TH-02 | **Session token theft**: Session cookies or tokens stolen by an adversary-in-the-middle page or infostealer are replayed from the attacker's machine. | [CT-03](#ct-03), [CT-04](#ct-04), [CT-11](#ct-11), [CT-12](#ct-12) |
| TH-03 | **Compromised or unmanaged device**: An infected or personal device reaches company apps with valid credentials. | [CT-03](#ct-03), [CT-12](#ct-12) |
| TH-04 | **Lateral movement**: A foothold from one user or device spreads across a flat network that the VPN exposed. | [CT-05](#ct-05), [CT-07](#ct-07) |
| TH-05 | **Exploited remote access infrastructure**: Internet-facing VPN concentrators and published apps are attacked directly through vulnerabilities. | [CT-05](#ct-05), [CT-06](#ct-06) |
| TH-06 | **Standing privileged access**: Permanent admin accounts are stolen or misused, giving instant high-impact access. | [CT-08](#ct-08) |
| TH-07 | **Data exfiltration**: Data is moved to personal cloud storage, unsanctioned SaaS or AI tools. | [CT-09](#ct-09) |
| TH-08 | **Misuse of valid access goes unnoticed**: A compromised account or insider behaves abnormally and nobody sees it. | [CT-11](#ct-11), [CT-12](#ct-12) |
| TH-09 | **Access creep**: Users keep access after changing roles or leaving, so the blast radius grows over time. | [CT-01](#ct-01), [CT-07](#ct-07), [CT-10](#ct-10) |

## Controls

### CT-01

**Single sign-on for every application** · Foundational

Put every SaaS and private application behind the one identity provider, and disable local app passwords where the app allows it. One place to enforce MFA, policy and offboarding.

- **Where:** Identity provider, SaaS applications, Private applications
- **Mitigates:** TH-01 Credential phishing and MFA fatigue, TH-09 Access creep
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 6 Access Control Management

### CT-02

**Phishing-resistant MFA** · Foundational

Use FIDO2 security keys, passkeys or certificate-based authentication, starting with admins and high-risk roles. Remove SMS, voice and simple push approval as fallbacks.

- **Where:** Identity provider, Managed device
- **Mitigates:** TH-01 Credential phishing and MFA fatigue
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 6 Access Control Management

### CT-03

**Device health in every access decision** · Foundational

Allow access only from enrolled, compliant devices with a healthy endpoint agent, or give unmanaged devices browser-only, no-download access.

- **Where:** Device management, Identity provider, Access policy engine
- **Mitigates:** TH-03 Compromised or unmanaged device, TH-02 Session token theft
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; PR.PS Platform Security
- **CIS v8.1:** 1 Inventory and Control of Enterprise Assets; 4 Secure Configuration of Enterprise Assets and Software

### CT-04

**Short sessions and continuous evaluation** · Recommended

Keep session lifetimes short, re-check risk during the session, bind tokens to the device where supported, and revoke sessions immediately when risk changes.

- **Where:** Identity provider, Access policy engine
- **Mitigates:** TH-02 Session token theft
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 6 Access Control Management

### CT-05

**Per-application access instead of network access** · Foundational

Users connect to a named application, never to a network segment. The SSE checks policy on every request and the user can't see or scan anything else.

- **Where:** Security service edge, Access policy engine
- **Mitigates:** TH-04 Lateral movement, TH-05 Exploited remote access infrastructure
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; PR.IR Technology Infrastructure Resilience
- **CIS v8.1:** 12 Network Infrastructure Management

### CT-06

**Outbound-only connectors, retire the VPN** · Recommended

Publish private apps through connectors that dial out, remove inbound firewall rules, then decommission internet-facing VPN appliances once traffic has moved.

- **Where:** App connector, Private applications
- **Mitigates:** TH-05 Exploited remote access infrastructure
- **CSF 2.0:** PR.IR Technology Infrastructure Resilience; PR.PS Platform Security
- **CIS v8.1:** 12 Network Infrastructure Management; 4 Secure Configuration of Enterprise Assets and Software

### CT-07

**Least-privilege app segments** · Foundational

Grant each group only the applications and ports its role needs. Start from current usage logs, not from "allow all".

- **Where:** Access policy engine, App connector
- **Mitigates:** TH-04 Lateral movement, TH-09 Access creep
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 6 Access Control Management

### CT-08

**Just-in-time privileged access** · Recommended

No standing admin rights. Admins request elevation for a time-boxed task with approval, and sessions are brokered and recorded.

- **Where:** Privileged access management, Private applications
- **Mitigates:** TH-06 Standing privileged access
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; DE.CM Continuous Monitoring
- **CIS v8.1:** 5 Account Management; 6 Access Control Management

### CT-09

**Inline data protection** · Recommended

Inspect web and SaaS traffic, block uploads to unsanctioned apps and personal storage, and apply DLP to sensitive data, including what's pasted into AI tools.

- **Where:** Security service edge
- **Mitigates:** TH-07 Data exfiltration
- **CSF 2.0:** PR.DS Data Security
- **CIS v8.1:** 3 Data Protection; 9 Email and Web Browser Protections

### CT-10

**Automated joiner-mover-leaver and access reviews** · Foundational

Drive accounts and group membership from HR records, remove access on the same day someone leaves, and review privileged and sensitive access every quarter.

- **Where:** Identity provider
- **Mitigates:** TH-09 Access creep
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; GV.RR Roles, Responsibilities, and Authorities
- **CIS v8.1:** 5 Account Management; 6 Access Control Management

### CT-11

**Identity and access detections** · Foundational

Send sign-in, policy, SSE and privileged session logs to the SIEM. Alert on impossible travel, token replay, MFA method changes, new admin grants and unusual data volumes.

- **Where:** SIEM and SOAR
- **Mitigates:** TH-08 Misuse of valid access goes unnoticed, TH-02 Session token theft, TH-01 Credential phishing and MFA fatigue
- **CSF 2.0:** DE.CM Continuous Monitoring; DE.AE Adverse Event Analysis
- **CIS v8.1:** 8 Audit Log Management; 13 Network Monitoring and Defense

### CT-12

**Automated response** · Advanced

Playbooks that revoke sessions, reset credentials, disable accounts and isolate devices within minutes of a high-confidence alert.

- **Where:** SIEM and SOAR, Identity provider
- **Mitigates:** TH-08 Misuse of valid access goes unnoticed, TH-02 Session token theft, TH-03 Compromised or unmanaged device
- **CSF 2.0:** RS.MA Incident Management; RS.MI Incident Mitigation
- **CIS v8.1:** 17 Incident Response Management

## Rollout plan

**Phase 1: Identity foundation.** One identity provider, strong MFA and visibility before changing how people connect.

- [CT-01](#ct-01) Single sign-on for every application
- [CT-02](#ct-02) Phishing-resistant MFA
- [CT-10](#ct-10) Automated joiner-mover-leaver and access reviews
- [CT-11](#ct-11) Identity and access detections

**Phase 2: Device trust.** Only healthy, managed devices get full access.

- [CT-03](#ct-03) Device health in every access decision
- [CT-04](#ct-04) Short sessions and continuous evaluation

**Phase 3: Replace the VPN.** Move users app by app from network access to per-application access.

- [CT-05](#ct-05) Per-application access instead of network access
- [CT-07](#ct-07) Least-privilege app segments
- [CT-06](#ct-06) Outbound-only connectors, retire the VPN

**Phase 4: Privilege and data.** Remove standing admin rights and control where data goes.

- [CT-08](#ct-08) Just-in-time privileged access
- [CT-09](#ct-09) Inline data protection

**Phase 5: Automate response.** Contain account and device compromise in minutes.

- [CT-12](#ct-12) Automated response

## How to measure it

| Metric | Target |
|---|---|
| Applications behind single sign-on | 100% |
| Users on phishing-resistant MFA | 100% of admins, 95%+ of all users |
| Access requests from compliant devices | 95%+ |
| Internet-facing remote access services | 0 |
| Standing admin accounts | 0 (break-glass only) |
| Time to remove access after someone leaves | Under 1 hour |

## Framework coverage

**NIST Cybersecurity Framework 2.0**: 9 of 22 categories addressed

| CSF 2.0 | Name | Addressed by |
|---|---|---|
| GV.OC | Organizational Context | · |
| GV.RM | Risk Management Strategy | · |
| GV.RR | Roles, Responsibilities, and Authorities | CT-10 |
| GV.PO | Policy | · |
| GV.OV | Oversight | · |
| GV.SC | Cybersecurity Supply Chain Risk Management | · |
| ID.AM | Asset Management | · |
| ID.RA | Risk Assessment | · |
| ID.IM | Improvement | · |
| PR.AA | Identity Management, Authentication, and Access Control | CT-01, CT-02, CT-03, CT-04, CT-05, CT-07, CT-08, CT-10 |
| PR.AT | Awareness and Training | · |
| PR.DS | Data Security | CT-09 |
| PR.PS | Platform Security | CT-03, CT-06 |
| PR.IR | Technology Infrastructure Resilience | CT-05, CT-06 |
| DE.CM | Continuous Monitoring | CT-08, CT-11 |
| DE.AE | Adverse Event Analysis | CT-11 |
| RS.MA | Incident Management | CT-12 |
| RS.AN | Incident Analysis | · |
| RS.CO | Incident Response Reporting and Communication | · |
| RS.MI | Incident Mitigation | CT-12 |
| RC.RP | Incident Recovery Plan Execution | · |
| RC.CO | Incident Recovery Communication | · |

**CIS Critical Security Controls v8.1**: 10 of 18 controls addressed

| CIS v8.1 | Name | Addressed by |
|---|---|---|
| 1 | Inventory and Control of Enterprise Assets | CT-03 |
| 2 | Inventory and Control of Software Assets | · |
| 3 | Data Protection | CT-09 |
| 4 | Secure Configuration of Enterprise Assets and Software | CT-03, CT-06 |
| 5 | Account Management | CT-08, CT-10 |
| 6 | Access Control Management | CT-01, CT-02, CT-04, CT-07, CT-08, CT-10 |
| 7 | Continuous Vulnerability Management | · |
| 8 | Audit Log Management | CT-11 |
| 9 | Email and Web Browser Protections | CT-09 |
| 10 | Malware Defenses | · |
| 11 | Data Recovery | · |
| 12 | Network Infrastructure Management | CT-05, CT-06 |
| 13 | Network Monitoring and Defense | CT-11 |
| 14 | Security Awareness and Skills Training | · |
| 15 | Service Provider Management | · |
| 16 | Application Software Security | · |
| 17 | Incident Response Management | CT-12 |
| 18 | Penetration Testing | · |

## References

- [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)
- [CISA Zero Trust Maturity Model](https://www.cisa.gov/zero-trust-maturity-model)
- [NIST Cybersecurity Framework 2.0](https://www.nist.gov/cyberframework)
- [CIS Critical Security Controls](https://www.cisecurity.org/controls)
