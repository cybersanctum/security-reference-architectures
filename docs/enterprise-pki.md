<!-- Generated from architectures/enterprise-pki.yml. Edit that file, then run: refarch build -->

# Enterprise PKI and Certificate Lifecycle

**Version** 1.0 · **Status** stable · **14** components · **9** threats · **14** controls · **5** rollout phases

Run internal certificate authorities safely, automate every certificate from request to renewal, watch public issuance for your domains, and prepare the move to post-quantum cryptography.

## The problem

Certificates protect almost every connection, yet most organizations can't say how many they have, who owns them or when they expire. Public TLS certificate lifetimes are shrinking under CA/Browser Forum ballot SC-081v3: a maximum of 200 days from 15 March 2026, 100 days from 15 March 2027 and 47 days from 15 March 2029. Manual renewal stops being possible, and a compromised CA key or a forgotten certificate can still cause an outage or a breach.

## Use this when

- You run, or plan to run, internal CAs for TLS, device, Wi-Fi/VPN or workload certificates.
- Certificate-related outages have happened, or certificate ownership is unclear.
- You need a plan for shorter certificate lifetimes and post-quantum cryptography.

## Not covered here

- Code-signing and document-signing PKI (similar principles, different issuance controls).
- Customer-facing digital signature services.

## Assumptions

- Internet-facing services use certificates from public CAs; internal services use your own CAs.
- Hardware security modules (on-premises or cloud HSM) are available for CA keys.

## Architecture

```mermaid
flowchart LR
  subgraph z_offline["Offline root (air-gapped)"]
    root_ca["Offline root CA"]
  end
  subgraph z_ca["CA tier"]
    hsm["Hardware security modules"]
    issuing_ca["Issuing CAs"]
    revocation["Revocation services"]
  end
  subgraph z_automation["Automation and lifecycle"]
    clm["Certificate lifecycle manager"]
    enroll["Enrollment endpoints"]
    secrets["Workload identity and secrets"]
  end
  subgraph z_consumers["Certificate consumers"]
    servers["Servers and load balancers"]
    devices["Endpoints and network devices"]
    workloads["Services and service mesh"]
  end
  subgraph z_public["Public trust"]
    public_ca["Public CAs"]
    ct_logs["Certificate Transparency logs"]
  end
  subgraph z_soc["Security operations"]
    monitor["Certificate monitoring"]
    siem["SIEM"]
  end
  root_ca -->|"Signs issuing CA certificates (ceremony)"| issuing_ca
  issuing_ca <-->|"Key operations stay in the HSM"| hsm
  clm -->|"Policy: key types, lifetimes, allowed names"| enroll
  enroll -->|"Approved requests"| issuing_ca
  servers -->|"ACME automatic renewal"| enroll
  devices -->|"EST/SCEP via device management"| enroll
  workloads -->|"Short-lived workload certificates"| secrets
  secrets -->|"Workload intermediate CA"| issuing_ca
  clm -->|"Public TLS via ACME or API"| public_ca
  public_ca -->|"Every certificate logged"| ct_logs
  monitor -->|"Watch for unexpected issuance"| ct_logs
  monitor -->|"Live expiry and configuration checks"| servers
  servers -->|"Revocation status (OCSP/CRL)"| revocation
  issuing_ca -->|"CA audit and issuance logs"| siem
  monitor -->|"Alerts"| siem
```

## Components

| Component | Zone | What it does | Examples |
|---|---|---|---|
| **Offline root CA** | Offline root (air-gapped) | Signs only the issuing CAs. Powered off and air-gapped, used only in recorded key ceremonies. |  |
| **Hardware security modules** | CA tier | Generate and hold CA private keys so they can't be copied, with FIPS 140-3 validated hardware. | Thales Luna, Entrust nShield, AWS CloudHSM, Azure Managed HSM |
| **Issuing CAs** | CA tier | Separate CAs per purpose (server TLS, devices, users, workloads), each limited by name constraints and policy. | Microsoft AD CS, EJBCA, AWS Private CA, Google CAS, Smallstep |
| **Revocation services** | CA tier | Publish CRLs and answer OCSP queries so relying parties can reject revoked certificates. |  |
| **Certificate lifecycle manager** | Automation and lifecycle | Inventory, ownership, policy, approvals, renewal tracking and reporting across every CA. | Keyfactor, CyberArk Certificate Manager, AppViewX, DigiCert Trust Lifecycle Manager |
| **Enrollment endpoints** | Automation and lifecycle | Automated issuance and renewal with ACME for servers and EST or SCEP for devices. | ACME, EST, SCEP, cert-manager |
| **Workload identity and secrets** | Automation and lifecycle | Issues short-lived certificates to services and keeps private keys out of code and config files. | HashiCorp Vault, SPIFFE/SPIRE, cloud KMS |
| **Servers and load balancers** | Certificate consumers | Web servers, load balancers, ingress controllers and APIs using TLS certificates. |  |
| **Endpoints and network devices** | Certificate consumers | Laptops, phones, Wi-Fi, VPN and network gear using certificates for device identity (802.1X, mTLS). |  |
| **Services and service mesh** | Certificate consumers | Microservices authenticating to each other with mutual TLS. |  |
| **Public CAs** | Public trust | Issue browser-trusted certificates for internet-facing names. | Let's Encrypt, DigiCert, Sectigo, Google Trust Services |
| **Certificate Transparency logs** | Public trust | Public, append-only logs where every browser-trusted certificate must be recorded. |  |
| **Certificate monitoring** | Security operations | Watches CT logs for unexpected issuance and look-alike domains, and checks live certificates for expiry and weak settings. | certwatch, Cert Spotter, CLM discovery scans |
| **SIEM** | Security operations | Collects CA audit, issuance and monitoring events and alerts on anomalies. |  |

## Threats and how they're covered

| ID | Threat | Covered by |
|---|---|---|
| TH-01 | **CA private key compromise**: An attacker with a CA key can issue certificates your systems trust for any name. | [CT-01](#ct-01), [CT-02](#ct-02), [CT-12](#ct-12), [CT-14](#ct-14) |
| TH-02 | **Expired certificate outage**: A forgotten certificate expires and takes down a site, API or VPN. Shorter lifetimes make this far more likely without automation. | [CT-04](#ct-04), [CT-05](#ct-05), [CT-11](#ct-11) |
| TH-03 | **Unauthorized or mis-issued certificates**: Certificates are issued for your names by a CA or person you didn't approve, through shadow IT, a compromised account or a CA error. | [CT-02](#ct-02), [CT-03](#ct-03), [CT-06](#ct-06), [CT-07](#ct-07), [CT-12](#ct-12) |
| TH-04 | **Weak or deprecated cryptography**: Short RSA keys, SHA-1 signatures or outdated protocols stay in use because nobody tracks them. | [CT-03](#ct-03), [CT-11](#ct-11), [CT-13](#ct-13) |
| TH-05 | **Private key theft**: Server and workload private keys are copied from files, backups or code repositories. | [CT-04](#ct-04), [CT-08](#ct-08), [CT-09](#ct-09) |
| TH-06 | **Revocation that doesn't work**: A compromised certificate can't be revoked quickly, or relying parties never check. | [CT-09](#ct-09), [CT-10](#ct-10) |
| TH-07 | **No certificate inventory**: Without a full list of certificates and owners, a CA distrust event or a key compromise can't be handled in time. | [CT-05](#ct-05), [CT-14](#ct-14) |
| TH-08 | **Quantum risk and no crypto agility**: Data captured today could be decrypted by future quantum computers, and hard-coded algorithms make migration slow. | [CT-13](#ct-13) |
| TH-09 | **Look-alike domains with valid certificates**: Attackers get real certificates for names resembling yours to make phishing sites look trustworthy. | [CT-07](#ct-07) |

## Controls

### CT-01

**Offline root with controlled key ceremonies** · Foundational

Keep the root CA offline in an HSM, use it only in scripted, recorded ceremonies with dual control and split knowledge, and store backups in separate secure locations.

- **Where:** Offline root CA, Hardware security modules
- **Mitigates:** TH-01 CA private key compromise
- **CSF 2.0:** PR.DS Data Security; PR.PS Platform Security; PR.AA Identity Management, Authentication, and Access Control
- **CIS v8.1:** 3 Data Protection; 4 Secure Configuration of Enterprise Assets and Software

### CT-02

**HSM-protected issuing CAs, separated by purpose** · Foundational

Generate issuing CA keys inside FIPS 140-3 validated HSMs. Use separate issuing CAs per purpose, with name constraints and certificate profiles that limit what each can issue.

- **Where:** Issuing CAs, Hardware security modules
- **Mitigates:** TH-01 CA private key compromise, TH-03 Unauthorized or mis-issued certificates
- **CSF 2.0:** PR.DS Data Security; PR.PS Platform Security
- **CIS v8.1:** 3 Data Protection; 4 Secure Configuration of Enterprise Assets and Software

### CT-03

**Certificate policy** · Foundational

Write down which key types and sizes are allowed, maximum lifetimes, who may request which names, approval rules and every certificate's required owner. Enforce it in the lifecycle tooling.

- **Where:** Certificate lifecycle manager
- **Mitigates:** TH-03 Unauthorized or mis-issued certificates, TH-04 Weak or deprecated cryptography
- **CSF 2.0:** GV.PO Policy; PR.PS Platform Security
- **CIS v8.1:** 4 Secure Configuration of Enterprise Assets and Software

### CT-04

**Automated issuance and renewal everywhere** · Foundational

Use ACME for servers and EST or SCEP for devices, so certificates renew automatically well before expiry. Design for 47-day public certificates now, not in 2029.

- **Where:** Enrollment endpoints, Certificate lifecycle manager, Servers and load balancers, Endpoints and network devices
- **Mitigates:** TH-02 Expired certificate outage, TH-05 Private key theft
- **CSF 2.0:** PR.PS Platform Security; PR.IR Technology Infrastructure Resilience
- **CIS v8.1:** 4 Secure Configuration of Enterprise Assets and Software

### CT-05

**Complete certificate inventory with owners** · Foundational

Discover certificates from every CA, CT logs and network scans. Record an owner, purpose and renewal method for each. A certificate without an owner is a future outage.

- **Where:** Certificate lifecycle manager, Certificate monitoring
- **Mitigates:** TH-07 No certificate inventory, TH-02 Expired certificate outage
- **CSF 2.0:** ID.AM Asset Management
- **CIS v8.1:** 1 Inventory and Control of Enterprise Assets; 2 Inventory and Control of Software Assets

### CT-06

**CAA records for every domain** · Foundational

Publish DNS CAA records listing the only public CAs allowed to issue for your domains, with an iodef contact for violation reports.

- **Where:** Public CAs
- **Mitigates:** TH-03 Unauthorized or mis-issued certificates
- **CSF 2.0:** PR.PS Platform Security
- **CIS v8.1:** 4 Secure Configuration of Enterprise Assets and Software

### CT-07

**Certificate Transparency monitoring** · Foundational

Watch CT logs for every certificate issued for your domains and alert on unexpected CAs, unknown hostnames and new certificates for look-alike domains.

- **Where:** Certificate monitoring, Certificate Transparency logs
- **Mitigates:** TH-03 Unauthorized or mis-issued certificates, TH-09 Look-alike domains with valid certificates
- **CSF 2.0:** DE.CM Continuous Monitoring
- **CIS v8.1:** 13 Network Monitoring and Defense

### CT-08

**Keys that never leave where they're used** · Recommended

Generate private keys on the server, device or HSM that uses them, mark them non-exportable where supported, and scan code repositories for committed keys.

- **Where:** Servers and load balancers, Services and service mesh, Workload identity and secrets
- **Mitigates:** TH-05 Private key theft
- **CSF 2.0:** PR.DS Data Security
- **CIS v8.1:** 3 Data Protection; 16 Application Software Security

### CT-09

**Short-lived workload certificates** · Recommended

Issue service certificates that last hours or days through workload identity, so a stolen key expires before it's useful and revocation matters less.

- **Where:** Workload identity and secrets, Services and service mesh
- **Mitigates:** TH-05 Private key theft, TH-06 Revocation that doesn't work
- **CSF 2.0:** PR.AA Identity Management, Authentication, and Access Control; PR.DS Data Security
- **CIS v8.1:** 6 Access Control Management

### CT-10

**Reliable, tested revocation** · Recommended

Run CRL and OCSP services with high availability, make relying applications check them, and test the revocation runbook regularly.

- **Where:** Revocation services
- **Mitigates:** TH-06 Revocation that doesn't work
- **CSF 2.0:** PR.IR Technology Infrastructure Resilience; RS.MI Incident Mitigation
- **CIS v8.1:** 17 Incident Response Management

### CT-11

**Expiry and configuration monitoring** · Foundational

Check live certificates daily. Alert owners 30 days before expiry and escalate at 7, and flag weak keys, SHA-1 signatures and untrusted chains.

- **Where:** Certificate monitoring, SIEM
- **Mitigates:** TH-02 Expired certificate outage, TH-04 Weak or deprecated cryptography
- **CSF 2.0:** DE.CM Continuous Monitoring
- **CIS v8.1:** 7 Continuous Vulnerability Management

### CT-12

**CA audit logging and alerting** · Recommended

Send CA administration, issuance and HSM events to the SIEM, and alert on issuance outside policy, new CA administrators and off-hours ceremonies.

- **Where:** Issuing CAs, SIEM
- **Mitigates:** TH-01 CA private key compromise, TH-03 Unauthorized or mis-issued certificates
- **CSF 2.0:** DE.CM Continuous Monitoring; DE.AE Adverse Event Analysis
- **CIS v8.1:** 8 Audit Log Management

### CT-13

**Crypto inventory and post-quantum migration plan** · Advanced

Inventory algorithms and key sizes in use, prioritize long-lived sensitive data, pilot hybrid and post-quantum algorithms (ML-KEM in FIPS 203, ML-DSA in FIPS 204), and require vendors to publish their PQC roadmaps.

- **Where:** Certificate lifecycle manager
- **Mitigates:** TH-08 Quantum risk and no crypto agility, TH-04 Weak or deprecated cryptography
- **CSF 2.0:** ID.AM Asset Management; ID.RA Risk Assessment; GV.SC Cybersecurity Supply Chain Risk Management
- **CIS v8.1:** 3 Data Protection

### CT-14

**Mass replacement playbook** · Advanced

A rehearsed plan to revoke and reissue every certificate from one CA within days, driven from the inventory, for CA compromise or CA distrust.

- **Where:** Certificate lifecycle manager, Issuing CAs
- **Mitigates:** TH-01 CA private key compromise, TH-07 No certificate inventory
- **CSF 2.0:** RS.MA Incident Management; RC.RP Incident Recovery Plan Execution
- **CIS v8.1:** 17 Incident Response Management

## Rollout plan

**Phase 1: Know what you have.** Find every certificate, give each an owner, and start watching.

- [CT-05](#ct-05) Complete certificate inventory with owners
- [CT-11](#ct-11) Expiry and configuration monitoring
- [CT-07](#ct-07) Certificate Transparency monitoring
- [CT-06](#ct-06) CAA records for every domain

**Phase 2: Secure the CAs.** Protect the keys that everything else depends on.

- [CT-01](#ct-01) Offline root with controlled key ceremonies
- [CT-02](#ct-02) HSM-protected issuing CAs, separated by purpose
- [CT-03](#ct-03) Certificate policy
- [CT-12](#ct-12) CA audit logging and alerting

**Phase 3: Automate everything.** No certificate renewed by hand.

- [CT-04](#ct-04) Automated issuance and renewal everywhere
- [CT-08](#ct-08) Keys that never leave where they're used
- [CT-09](#ct-09) Short-lived workload certificates

**Phase 4: Be ready for incidents.** Revoke and replace at scale when needed.

- [CT-10](#ct-10) Reliable, tested revocation
- [CT-14](#ct-14) Mass replacement playbook

**Phase 5: Crypto agility.** Be able to change algorithms without a multi-year project.

- [CT-13](#ct-13) Crypto inventory and post-quantum migration plan

## How to measure it

| Metric | Target |
|---|---|
| Certificates renewed automatically | 100% public, 95%+ internal |
| Outages caused by expired certificates | 0 |
| Certificates without an owner | 0 |
| Certificates with RSA under 2048 bits or SHA-1 | 0 |
| Time to detect unexpected public issuance | Under 24 hours |
| Time to replace all certificates from one CA | Under 1 week, rehearsed yearly |

## Framework coverage

**NIST Cybersecurity Framework 2.0**: 13 of 22 categories addressed

| CSF 2.0 | Name | Addressed by |
|---|---|---|
| GV.OC | Organizational Context | · |
| GV.RM | Risk Management Strategy | · |
| GV.RR | Roles, Responsibilities, and Authorities | · |
| GV.PO | Policy | CT-03 |
| GV.OV | Oversight | · |
| GV.SC | Cybersecurity Supply Chain Risk Management | CT-13 |
| ID.AM | Asset Management | CT-05, CT-13 |
| ID.RA | Risk Assessment | CT-13 |
| ID.IM | Improvement | · |
| PR.AA | Identity Management, Authentication, and Access Control | CT-01, CT-09 |
| PR.AT | Awareness and Training | · |
| PR.DS | Data Security | CT-01, CT-02, CT-08, CT-09 |
| PR.PS | Platform Security | CT-01, CT-02, CT-03, CT-04, CT-06 |
| PR.IR | Technology Infrastructure Resilience | CT-04, CT-10 |
| DE.CM | Continuous Monitoring | CT-07, CT-11, CT-12 |
| DE.AE | Adverse Event Analysis | CT-12 |
| RS.MA | Incident Management | CT-14 |
| RS.AN | Incident Analysis | · |
| RS.CO | Incident Response Reporting and Communication | · |
| RS.MI | Incident Mitigation | CT-10 |
| RC.RP | Incident Recovery Plan Execution | CT-14 |
| RC.CO | Incident Recovery Communication | · |

**CIS Critical Security Controls v8.1**: 10 of 18 controls addressed

| CIS v8.1 | Name | Addressed by |
|---|---|---|
| 1 | Inventory and Control of Enterprise Assets | CT-05 |
| 2 | Inventory and Control of Software Assets | CT-05 |
| 3 | Data Protection | CT-01, CT-02, CT-08, CT-13 |
| 4 | Secure Configuration of Enterprise Assets and Software | CT-01, CT-02, CT-03, CT-04, CT-06 |
| 5 | Account Management | · |
| 6 | Access Control Management | CT-09 |
| 7 | Continuous Vulnerability Management | CT-11 |
| 8 | Audit Log Management | CT-12 |
| 9 | Email and Web Browser Protections | · |
| 10 | Malware Defenses | · |
| 11 | Data Recovery | · |
| 12 | Network Infrastructure Management | · |
| 13 | Network Monitoring and Defense | CT-07 |
| 14 | Security Awareness and Skills Training | · |
| 15 | Service Provider Management | · |
| 16 | Application Software Security | CT-08 |
| 17 | Incident Response Management | CT-10, CT-14 |
| 18 | Penetration Testing | · |

## References

- [CA/Browser Forum Ballot SC-081v3: reducing certificate validity periods](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/)
- [RFC 8555: Automatic Certificate Management Environment (ACME)](https://www.rfc-editor.org/rfc/rfc8555)
- [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/rfc/rfc9162)
- [RFC 8659: DNS Certification Authority Authorization (CAA)](https://www.rfc-editor.org/rfc/rfc8659)
- [NIST SP 800-57 Part 1 Rev. 5: Recommendation for Key Management](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism (ML-KEM)](https://csrc.nist.gov/pubs/fips/203/final)
- [FIPS 204: Module-Lattice-Based Digital Signature (ML-DSA)](https://csrc.nist.gov/pubs/fips/204/final)
