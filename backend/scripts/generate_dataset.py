"""Generate 28 synthetic Enterprise IT Support & Security Operations documents
across 5 categories and 4 file formats (PDF, DOCX, Markdown, CSV), plus data/metadata.json.
"""

import csv
import html
import json
import sys
import textwrap
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

DOCS_DIR = BASE_DIR / "data" / "documents"
METADATA_PATH = BASE_DIR / "data" / "metadata.json"


DOCUMENTS = [
    # ==================== 1. INCIDENT RESPONSE (6 docs) ====================
    {
        "source": "ir_p1_critical_outage_runbook.pdf",
        "title": "P1 Critical Production Outage Runbook",
        "category": "incident_response",
        "version": "2.3",
        "effective_date": "2026-01-15",
        "access_level": "it_staff",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Severity Classification", "A Priority 1 (P1) Critical Outage is declared when a core customer-facing service, authentication gateway, or corporate network backbone is completely unavailable or experiencing greater than 25% error rate for more than 5 minutes."),
            ("2. Initial Response & War Room", "The on-call Site Reliability Engineer (SRE) must acknowledge the P1 PagerDuty alert within 5 minutes. Within 10 minutes of acknowledgement, the Incident Commander (IC) must open the dedicated Slack channel #inc-p1-warroom and launch the Zoom bridge link pinned in the #ops-status channel."),
            ("3. Status Page & Executive Escalation", "External status updates on status.enterprise-it.internal must be posted every 30 minutes until resolution. If a P1 outage exceeds 45 minutes, the IC must notify the VP of Engineering and Chief Information Security Officer (CISO) via the executive paging group."),
            ("4. Post-Incident Review (PIR)", "A blameless Post-Incident Review document must be drafted within 48 hours of resolution and reviewed in the weekly Reliability Council meeting. Every P1 PIR requires at least two preventive action items with assigned owners and target dates."),
        ],
    },
    {
        "source": "ir_ransomware_containment_playbook.docx",
        "title": "Ransomware Containment & Eradication Playbook",
        "category": "incident_response",
        "version": "3.0",
        "effective_date": "2026-02-01",
        "access_level": "security_admin",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Immediate Host Isolation", "Upon confirmed ransomware execution or suspicious mass file encryption (canary file tripwire alert), SOC Analysts must immediately isolate the affected endpoint in CrowdStrike Falcon using the 'Contain Host' action. Do NOT power off the machine, as volatile memory (RAM) is required for forensic key extraction."),
            ("2. Credential & Session Revocation", "Revoke all active Kerberos TGTs, Okta OAuth refresh tokens, and VPN certificates for the compromised user account within 15 minutes. Disable the associated Active Directory account and rotate any service account credentials stored on the host."),
            ("3. Network Segmentation & Lateral Movement Block", "Block East-West SMB (TCP 445), RDP (TCP 3389), and WinRM (TCP 5985/5986) traffic from the affected subnet at the Palo Alto perimeter firewall. Preserve firewall logs and NetFlow captures to the immutable forensics S3 bucket s3://sec-forensics-immutable."),
            ("4. Legal & Regulatory Notification", "The CISO and General Counsel must be notified within 30 minutes of confirmed ransomware. Never pay a ransom or communicate with threat actors without written authorization from the Executive Crisis Committee and external cyber counsel."),
        ],
    },
    {
        "source": "ir_phishing_triage_sop.md",
        "title": "Phishing & Suspicious Email Triage SOP",
        "category": "incident_response",
        "version": "1.8",
        "effective_date": "2025-11-20",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "content": """# Phishing & Suspicious Email Triage SOP (v1.8)

## Reporting Suspicious Emails
All employees must report suspicious emails immediately using the **Report Phish** button in Microsoft Outlook or by forwarding the email as an `.eml` attachment to `phishing@sentinel-it.internal`. Do not click links, download attachments, or reply to the sender.

## If You Clicked a Link or Entered Credentials
1. Disconnect your laptop from Wi-Fi or unplug Ethernet immediately.
2. Call the IT Security Hotline at extension `4911` (available 24/7).
3. Do not attempt to clear your browser history; SOC needs the URL artifacts for investigation.

## SOC Triage SLA
- Reported emails are automatically analyzed by the SOAR phishing sandbox within 3 minutes.
- Confirmed malicious campaigns trigger organization-wide inbox purge within 15 minutes.
- Users who submitted credentials receive a mandatory Okta session reset and hardware MFA token verification.
""",
    },
    {
        "source": "ir_ddos_mitigation_guide.md",
        "title": "DDoS Detection & Traffic Scrubbing Guide",
        "category": "incident_response",
        "version": "1.4",
        "effective_date": "2025-10-10",
        "access_level": "it_staff",
        "status": "active",
        "format": "md",
        "content": """# DDoS Detection & Traffic Scrubbing Guide (v1.4)

## Trigger Thresholds
Automated Cloudflare Magic Transit and AWS Shield Advanced alerts fire when:
- Volumetric SYN/UDP flood exceeds **50 Gbps** or **15 million packets per second (Mpps)**.
- Layer 7 HTTP(S) request rate exceeds **100,000 requests/minute** from anomalous ASNs or JA3 fingerprints.

## Mitigation Steps
1. Verify traffic anomaly in Grafana `Network Edge > DDoS Telemetry`.
2. Enable **Under Attack Mode** on Cloudflare for the targeted public hostname.
3. Apply rate-limiting WAF rule `RL-STRICT-100` (100 req/min per IP) for API endpoints `/api/v1/auth/*` and `/api/v1/search`.
4. Never null-route primary BGP prefixes without approval from the Principal Network Architect.
""",
    },
    {
        "source": "ir_database_failover_runbook.pdf",
        "title": "PostgreSQL Primary Database Failover Runbook",
        "category": "incident_response",
        "version": "2.1",
        "effective_date": "2026-01-05",
        "access_level": "it_staff",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Pre-Failover Verification", "Before promoting a read replica, confirm the primary PostgreSQL 16 node is unreachable for at least 3 consecutive health checks (90 seconds) and verify replication lag on the standby replica `pg-prod-standby-01` is under 500 milliseconds."),
            ("2. Automated Patroni Switchover", "Run `patronictl -c /etc/patroni/postgres.yml switchover --candidate pg-prod-standby-01` from the bastion jump host. Confirm the VIP `10.40.12.10` has migrated to the new primary."),
            ("3. Application Connection Pool Drain", "Restart PgBouncer pools on `app-proxy-01` and `app-proxy-02` using `systemctl reload pgbouncer` so stale connections are cleanly recycled within 15 seconds."),
        ],
    },
    {
        "source": "ir_escalation_matrix.csv",
        "title": "Incident Escalation & On-Call Contact Matrix",
        "category": "incident_response",
        "version": "2.0",
        "effective_date": "2026-01-20",
        "access_level": "it_staff",
        "status": "active",
        "format": "csv",
        "rows": [
            ["severity", "initial_ack_sla", "war_room_channel", "primary_owner", "escalation_target", "update_cadence"],
            ["P1-Critical", "5 minutes", "#inc-p1-warroom", "On-Call SRE", "VP Engineering & CISO (after 45m)", "Every 30 minutes"],
            ["P2-High", "15 minutes", "#inc-p2-triage", "Tier-2 Ops Lead", "Engineering Manager (after 2h)", "Every 1 hour"],
            ["P3-Medium", "2 hours", "#helpdesk-ops", "Tier-1 Support", "Team Lead (after 8h)", "Every 4 hours"],
            ["P4-Low", "1 business day", "Jira Service Desk", "Assigned Analyst", "Service Owner (after 3d)", "Daily"],
        ],
    },

    # ==================== 2. ACCESS CONTROL (6 docs) ====================
    {
        "source": "ac_mfa_and_passwordless_policy_v2.docx",
        "title": "Enterprise MFA & Passwordless Authentication Policy",
        "category": "access_control",
        "version": "2.0",
        "effective_date": "2026-01-10",
        "access_level": "employee",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Mandatory Phishing-Resistant MFA", "All employees and contractors must enroll in phishing-resistant Multi-Factor Authentication (FIDO2/WebAuthn hardware security keys such as YubiKey 5, or Okta FastPass with biometrics). SMS and voice-call OTPs are prohibited for corporate SSO as of January 2026."),
            ("2. Password Requirements (Legacy Fallback)", "Where legacy applications still require a password, the minimum length is 14 characters (16 characters for privileged accounts). Passwords expire only upon suspected compromise, eliminating arbitrary 90-day forced rotations."),
            ("3. Session Timeout & Device Trust", "Corporate web SSO sessions expire after 12 hours of inactivity or 24 hours maximum lifetime. Privileged admin consoles require re-authentication every 4 hours and must originate from a CrowdStrike-verified managed device."),
        ],
    },
    {
        "source": "ac_password_policy_v1_deprecated.md",
        "title": "Legacy Password Policy (DEPRECATED)",
        "category": "access_control",
        "version": "1.0",
        "effective_date": "2023-04-01",
        "access_level": "employee",
        "status": "deprecated",
        "format": "md",
        "content": """# Legacy Password Policy (v1.0 - DEPRECATED)

> **NOTICE**: This policy was superseded on 2026-01-10 by `ac_mfa_and_passwordless_policy_v2.docx`.

- Minimum password length: 8 characters with uppercase, lowercase, and symbol.
- Passwords must be rotated every 90 days.
- SMS OTP is permitted as a secondary MFA factor for remote workers.
""",
    },
    {
        "source": "ac_privileged_access_pam_sop.pdf",
        "title": "Privileged Access Management (PAM) & Just-In-Time Elevation SOP",
        "category": "access_control",
        "version": "2.2",
        "effective_date": "2026-02-10",
        "access_level": "security_admin",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Zero Standing Privileges", "Production AWS root, Azure Global Administrator, and Domain Admin accounts must maintain zero standing privileges. All administrative tasks require Just-In-Time (JIT) elevation via CyberArk Privilege Cloud."),
            ("2. Approval & Time-Bound Grants", "JIT elevation requests require a valid Jira Change Ticket ID and peer approval from a second Security Admin. Elevated sessions are automatically terminated after a maximum duration of 2 hours."),
            ("3. Break-Glass Emergency Accounts", "Two physical break-glass accounts (`bg-azure-01` and `bg-aws-01`) are stored in dual-custody hardware safes. Any login to a break-glass account triggers an immediate P1 alert to the CISO and SOC."),
        ],
    },
    {
        "source": "ac_rbac_provisioning_guide.md",
        "title": "Role-Based Access Control (RBAC) & Joiner-Mover-Leaver Guide",
        "category": "access_control",
        "version": "1.9",
        "effective_date": "2025-12-01",
        "access_level": "it_staff",
        "status": "active",
        "format": "md",
        "content": """# Role-Based Access Control (RBAC) & JML Guide (v1.9)

## Joiner (New Hire Onboarding)
- HR Workday triggers automatic Okta provisioning 24 hours before the employee's start date.
- Baseline `employee` role grants access to Email, Slack, Jira, Confluence, and standard SaaS apps.

## Mover (Role Transfer)
- Department transfers require manager sign-off in SailPoint IdentityNow.
- Previous department entitlements are automatically revoked after a 5-day transition window unless explicitly renewed.

## Leaver (Offboarding)
- **Voluntary termination**: Access is revoked at 17:00 local time on the final working day.
- **Involuntary termination**: Immediate kill-switch execution in Okta and Active Directory within **15 minutes** of HR notification.
""",
    },
    {
        "source": "ac_service_account_governance.docx",
        "title": "Service Account & API Key Governance Standard",
        "category": "access_control",
        "version": "1.5",
        "effective_date": "2025-11-15",
        "access_level": "it_staff",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Naming Convention & Ownership", "All non-human service accounts must follow the naming pattern `svc-<app>-<env>` (e.g., `svc-billing-prod`) and have a designated human owner in the Service Registry."),
            ("2. Secret Storage & Rotation", "API keys, database passwords, and TLS private keys must never be hardcoded in Git repositories or `.env` files committed to source control. Secrets must be stored in HashiCorp Vault or Azure Key Vault and rotated every 90 days."),
        ],
    },
    {
        "source": "ac_rbac_role_matrix.csv",
        "title": "Enterprise RBAC Role & Resource Permission Matrix",
        "category": "access_control",
        "version": "2.0",
        "effective_date": "2026-01-15",
        "access_level": "employee",
        "status": "active",
        "format": "csv",
        "rows": [
            ["role", "allowed_doc_levels", "vpn_profile", "production_ssh", "admin_console_access", "max_session_hours"],
            ["employee", "employee", "Standard-SplitTunnel", "No", "No", "12"],
            ["it_staff", "employee, it_staff", "IT-FullTunnel", "Bastion-Only (JIT)", "Read-Only", "8"],
            ["security_admin", "employee, it_staff, security_admin", "SOC-Isolated", "JIT-Approved", "Full-JIT (2h max)", "4"],
        ],
    },

    # ==================== 3. NETWORK & CLOUD (6 docs) ====================
    {
        "source": "nc_vpn_remote_access_v2.pdf",
        "title": "Corporate WireGuard VPN & Zero-Trust Remote Access SOP",
        "category": "network_cloud",
        "version": "2.1",
        "effective_date": "2026-01-25",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Approved VPN Client", "All remote employees must connect using the Tailscale / WireGuard Enterprise client (`v1.78+`) integrated with Okta SSO. Legacy Cisco AnyConnect and PPTP/L2TP tunnels have been decommissioned."),
            ("2. Split-Tunnel vs Full-Tunnel", "Standard employees use the `Standard-SplitTunnel` profile, routing only `10.0.0.0/8` internal traffic through the corporate gateway. IT Staff and Security Admins must use `IT-FullTunnel` or `SOC-Isolated` when accessing production consoles."),
            ("3. Troubleshooting Connectivity", "If VPN fails with error `WG-ERR-401`, verify your CrowdStrike agent is running and your Okta FastPass session has not expired. If DNS resolution for `*.internal` fails, flush the local DNS cache and verify `10.10.0.53` is reachable."),
        ],
    },
    {
        "source": "nc_vpn_remote_access_v1_deprecated.md",
        "title": "Legacy Cisco AnyConnect VPN Guide (DEPRECATED)",
        "category": "network_cloud",
        "version": "1.0",
        "effective_date": "2023-06-01",
        "access_level": "employee",
        "status": "deprecated",
        "format": "md",
        "content": """# Legacy Cisco AnyConnect VPN Guide (v1.0 - DEPRECATED)

> **NOTICE**: This document is deprecated as of 2026-01-25. Use `nc_vpn_remote_access_v2.pdf` instead.

- Connect to `vpn-legacy.enterprise-it.com` using Cisco AnyConnect v4.10.
- Use your Active Directory username and 6-digit SMS OTP code.
""",
    },
    {
        "source": "nc_aws_azure_cloud_guardrails.docx",
        "title": "AWS & Azure Cloud Infrastructure Security Guardrails",
        "category": "network_cloud",
        "version": "2.0",
        "effective_date": "2026-01-12",
        "access_level": "it_staff",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Public Storage Prohibition", "Amazon S3 buckets and Azure Blob Storage containers must have `BlockPublicAccess` enabled at the account/subscription level. Any exception for static web assets must route through CloudFront or Azure Front Door with WAF enabled."),
            ("2. Approved Regions & Encryption", "Production workloads may only be deployed in `us-east-1`, `us-west-2`, or `eu-central-1` (Azure: `eastus2`, `westeurope`). All EBS volumes, RDS instances, and Azure Disks must use customer-managed KMS keys (CMK) with TLS 1.3 enforced in transit."),
            ("3. Tagging Mandate", "Every cloud resource must include four mandatory tags: `Owner`, `Environment`, `CostCenter`, and `DataClassification`. Untagged resources in sandbox accounts are automatically terminated after 7 days."),
        ],
    },
    {
        "source": "nc_firewall_change_request_sop.md",
        "title": "Firewall Rule & Security Group Change SOP",
        "category": "network_cloud",
        "version": "1.6",
        "effective_date": "2025-12-10",
        "access_level": "it_staff",
        "status": "active",
        "format": "md",
        "content": """# Firewall Rule & Security Group Change SOP (v1.6)

## Prohibited Rules
- Inbound `0.0.0.0/0` on SSH (TCP 22), RDP (TCP 3389), PostgreSQL (TCP 5432), or Redis (TCP 6379) is **strictly forbidden**.
- All administrative access must traverse the Teleport Bastion (`bastion.internal:443`).

## Change Workflow
1. Submit a Terraform PR in `infra-network-rules` referencing a Jira `NETCHG` ticket.
2. Automated `tfsec` and OPA policy checks must pass with zero critical findings.
3. Production firewall changes require approval from both a Network Engineer and a Security Engineer.
4. Changes are applied during the Tuesday/Thursday 02:00–04:00 UTC maintenance window unless marked Emergency P1.
""",
    },
    {
        "source": "nc_dns_tls_certificate_sop.md",
        "title": "Internal DNS & TLS Certificate Lifecycle SOP",
        "category": "network_cloud",
        "version": "1.3",
        "effective_date": "2025-10-25",
        "access_level": "it_staff",
        "status": "active",
        "format": "md",
        "content": """# Internal DNS & TLS Certificate Lifecycle SOP (v1.3)

## Certificate Authority & Validity
- Public-facing TLS certificates are managed automatically via Let's Encrypt / AWS ACM with 90-day validity.
- Internal `*.internal` services use our private Vault PKI CA with 30-day short-lived certificates renewed automatically by `cert-manager`.

## Expiry Alerts
- Monitoring fires a Warning alert at **14 days** before expiration and a P2 Critical alert at **3 days** before expiration.
- Minimum supported TLS version is **TLS 1.2** (TLS 1.3 preferred). TLS 1.0 and 1.1 are disabled across all load balancers.
""",
    },
    {
        "source": "nc_approved_ports_allowlist.csv",
        "title": "Approved Network Ports & Protocols Allowlist",
        "category": "network_cloud",
        "version": "1.5",
        "effective_date": "2026-01-08",
        "access_level": "it_staff",
        "status": "active",
        "format": "csv",
        "rows": [
            ["port", "protocol", "service", "allowed_source", "encryption_required", "notes"],
            ["443", "TCP", "HTTPS / API Gateway", "0.0.0.0/0 (via WAF)", "TLS 1.2+", "Public web traffic"],
            ["51820", "UDP", "WireGuard VPN", "0.0.0.0/0", "Noise/ChaCha20", "Corporate remote access"],
            ["22", "TCP", "SSH", "10.20.0.0/16 (Bastion)", "ED25519 Key + MFA", "Never expose publicly"],
            ["5432", "TCP", "PostgreSQL", "10.30.0.0/16 (App Tier)", "TLS 1.3", "Internal DB tier only"],
            ["445", "TCP", "SMB", "Blocked East-West", "SMB 3.1.1", "Restricted to file server VLAN"],
        ],
    },

    # ==================== 4. HELPDESK SOP (5 docs) ====================
    {
        "source": "hd_laptop_onboarding_provisioning.pdf",
        "title": "Employee Laptop Provisioning & Zero-Touch Enrollment SOP",
        "category": "helpdesk_sop",
        "version": "2.0",
        "effective_date": "2026-01-18",
        "access_level": "employee",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Standard Hardware & OS", "Standard engineering laptops are MacBook Pro 14-inch (M4 Pro, 32GB RAM) running macOS 15+ or Dell XPS 15 (Ubuntu 24.04 LTS / Windows 11 Enterprise). All devices ship with FileVault or BitLocker full-disk encryption enabled."),
            ("2. Zero-Touch MDM Enrollment", "macOS devices enroll automatically via Apple Business Manager into Jamf Pro; Windows devices enroll via Autopilot into Microsoft Intune. Required baseline agents: CrowdStrike Falcon, Tailscale VPN, Okta Verify, and 1Password Enterprise."),
            ("3. Replacement & Hardware SLA", "Broken or lost laptops must be reported to `#it-helpdesk` within 2 hours. Loaner laptops are dispatched from regional IT hubs within 4 business hours for local staff or overnight courier for remote staff."),
        ],
    },
    {
        "source": "hd_software_request_approval.docx",
        "title": "Software Procurement & License Approval SOP",
        "category": "helpdesk_sop",
        "version": "1.7",
        "effective_date": "2025-11-30",
        "access_level": "employee",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Pre-Approved Software Catalog", "Tools listed in the Pre-Approved Software Catalog (e.g., VS Code, Docker Desktop, Postman, Slack, Notion, Python) can be self-installed via Jamf Self Service or Company Portal without a ticket."),
            ("2. Paid Licenses & Security Review", "Software requiring paid licenses over $250/year or handling customer data requires a Jira `SOFTREQ` ticket, Manager approval, and a Third-Party Security Review (TPRM) before procurement."),
            ("3. Prohibited Software", "Tor Browser, unauthorized peer-to-peer torrent clients, cracked software, and unapproved AI coding extensions that upload proprietary code to unvetted endpoints are strictly prohibited."),
        ],
    },
    {
        "source": "hd_ticket_triage_sla_guide.md",
        "title": "IT Helpdesk Ticket Triage & SLA Guide",
        "category": "helpdesk_sop",
        "version": "2.1",
        "effective_date": "2026-01-05",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "content": """# IT Helpdesk Ticket Triage & SLA Guide (v2.1)

## How to Submit a Ticket
- **Portal**: `https://helpdesk.enterprise-it.internal`
- **Slack**: Use `/it-ticket` in `#it-helpdesk`
- **Urgent Lockouts**: Call extension `4900` (24/7 Identity Desk)

## Response & Resolution SLAs
- **Urgent (Account Lockout / Broken Laptop)**: First response in **15 minutes**, target resolution in **2 hours**.
- **High (VPN Failure / Software Blocker)**: First response in **1 hour**, target resolution in **4 hours**.
- **Normal (New Software / Peripheral Request)**: First response in **4 business hours**, target resolution in **2 business days**.
""",
    },
    {
        "source": "hd_printer_and_wifi_troubleshooting.md",
        "title": "Corporate Wi-Fi (CorpNet-8021X) & Secure Print Guide",
        "category": "helpdesk_sop",
        "version": "1.4",
        "effective_date": "2025-09-15",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "content": """# Corporate Wi-Fi & Secure Print Guide (v1.4)

## Wi-Fi Networks
- **CorpNet-8021X**: Primary corporate Wi-Fi using EAP-TLS machine certificates pushed via Jamf/Intune. Never enter your Okta password for Wi-Fi.
- **CorpGuest**: Isolated guest network requiring sponsor approval via the captive portal; guest passes expire every 24 hours.

## Secure Print (Follow-Me Printing)
- Print jobs are held in the encrypted PaperCut queue for **12 hours** and automatically purged if unclaimed.
- Tap your employee NFC badge at any Ricoh multifunction printer to release your queued documents.
""",
    },
    {
        "source": "hd_approved_software_catalog.csv",
        "title": "Pre-Approved Enterprise Software Catalog",
        "category": "helpdesk_sop",
        "version": "2.3",
        "effective_date": "2026-02-01",
        "access_level": "employee",
        "status": "active",
        "format": "csv",
        "rows": [
            ["software_name", "category", "approval_required", "installer_source", "license_tier", "notes"],
            ["VS Code", "Developer IDE", "No (Pre-Approved)", "Jamf / Intune", "Free", "Use approved extensions only"],
            ["Docker Desktop", "Containers", "No (Pre-Approved)", "Jamf / Intune", "Enterprise", "Configured with corporate registry"],
            ["1Password Enterprise", "Password Manager", "No (Mandatory)", "Auto-Provisioned", "Enterprise", "Required for all staff"],
            ["JetBrains IntelliJ IDEA", "Developer IDE", "Manager Approval", "Jira SOFTREQ", "Paid ($599/yr)", "Engineering & Data teams"],
            ["Figma Organization", "Design", "Manager + Design Lead", "Jira SOFTREQ", "Paid ($540/yr)", "Product & UX teams"],
        ],
    },

    # ==================== 5. SECURITY COMPLIANCE (5 docs) ====================
    {
        "source": "sc_vulnerability_patching_sla.pdf",
        "title": "Vulnerability Management & Patching SLA Policy",
        "category": "security_compliance",
        "version": "2.4",
        "effective_date": "2026-01-22",
        "access_level": "it_staff",
        "status": "active",
        "format": "pdf",
        "sections": [
            ("1. Continuous Scanning", "Qualys and Wiz agents perform continuous vulnerability scanning across all cloud VMs, containers, and corporate endpoints every 24 hours. CVSS v3.1 scores combined with CISA KEV status determine remediation priority."),
            ("2. Mandatory Remediation SLAs", "Critical vulnerabilities (CVSS 9.0–10.0 or CISA KEV) must be patched within 48 hours. High vulnerabilities (CVSS 7.0–8.9) must be patched within 14 days. Medium vulnerabilities (CVSS 4.0–6.9) must be patched within 30 days."),
            ("3. Risk Exception Process", "If a patch breaks production compatibility, the System Owner must submit a temporary Risk Exception signed by the CISO, valid for a maximum of 30 days with compensating WAF or network isolation controls."),
        ],
    },
    {
        "source": "sc_data_classification_retention.docx",
        "title": "Data Classification & Retention Policy",
        "category": "security_compliance",
        "version": "2.0",
        "effective_date": "2025-12-15",
        "access_level": "employee",
        "status": "active",
        "format": "docx",
        "sections": [
            ("1. Four Data Classification Tiers", "Enterprise data is classified into four tiers: Public (marketing materials), Internal (SOPs, org charts), Confidential (customer PII, financial records, source code), and Restricted (encryption keys, SOC forensics, M&A data)."),
            ("2. Retention & Secure Deletion", "Security audit logs and SIEM telemetry are retained for 365 days in hot storage and 7 years in cold immutable archive. Temporary incident artifacts containing PII must be purged within 30 days of case closure."),
        ],
    },
    {
        "source": "sc_soc2_audit_evidence_guide.md",
        "title": "SOC 2 Type II Audit & Evidence Collection Guide",
        "category": "security_compliance",
        "version": "1.5",
        "effective_date": "2026-01-03",
        "access_level": "security_admin",
        "status": "active",
        "format": "md",
        "content": """# SOC 2 Type II Audit & Evidence Collection Guide (v1.5)

## Automated Evidence Collection
Vanta continuously monitors 85+ automated controls across AWS, Okta, GitHub, and CrowdStrike.

## Key Audit Controls
- **CC6.1 (Logical Access)**: Quarterly user access reviews (UAR) must achieve 100% completion within 14 days.
- **CC7.2 (Anomaly Monitoring)**: SIEM alerts must be triaged 24/7 with documented resolution notes in TheHive.
- **CC8.1 (Change Management)**: All production code changes require a peer-reviewed GitHub PR with branch protection enabled; direct pushes to `main` are blocked.
""",
    },
    {
        "source": "sc_byod_and_removable_media_policy.md",
        "title": "BYOD & Removable Media Security Policy",
        "category": "security_compliance",
        "version": "1.8",
        "effective_date": "2025-11-05",
        "access_level": "employee",
        "status": "active",
        "format": "md",
        "content": """# BYOD & Removable Media Security Policy (v1.8)

## Removable USB Storage
- Unencrypted USB flash drives and external hard drives are **blocked at the OS kernel level** by CrowdStrike Device Control.
- Approved encrypted hardware drives (IronKey) may be requested by Media/Hardware teams via `it-exceptions@sentinel-it.internal`.

## Bring Your Own Device (BYOD)
- Personal smartphones may access corporate Slack and Outlook only if enrolled in Microsoft Intune App Protection (MAM) with a 6-digit device PIN and biometric lock.
- Downloading Confidential or Restricted documents to personal laptops is strictly prohibited.
""",
    },
    {
        "source": "sc_siem_detection_rules_summary.csv",
        "title": "SOC SIEM High-Priority Detection Rules Catalog",
        "category": "security_compliance",
        "version": "2.1",
        "effective_date": "2026-02-05",
        "access_level": "security_admin",
        "status": "active",
        "format": "csv",
        "rows": [
            ["rule_id", "rule_name", "mitre_tactic", "severity", "auto_action", "playbook_ref"],
            ["SOC-101", "Impossible Travel Okta Login", "Initial Access (T1078)", "High", "Revoke Okta Session + MFA Challenge", "ac_mfa_and_passwordless_policy_v2.docx"],
            ["SOC-102", "Mass File Encryption Canary Tripwire", "Impact (T1486)", "Critical", "CrowdStrike Contain Host", "ir_ransomware_containment_playbook.docx"],
            ["SOC-103", "Break-Glass Account Authentication", "Privilege Escalation", "Critical", "Page CISO + P1 Alert", "ac_privileged_access_pam_sop.pdf"],
            ["SOC-104", "Public S3 Bucket Policy Modified", "Exfiltration", "High", "Auto-Revert via AWS Config", "nc_aws_azure_cloud_guardrails.docx"],
        ],
    },
]


def _pdf_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_pdf(path: Path, title: str, sections: list[tuple[str, str]]) -> None:
    """Write a valid PDF 1.4 document with wrapped Helvetica text readable by pypdf."""
    lines: list[tuple[int, str]] = [(14, title), (10, "")]
    for heading, body in sections:
        lines.append((12, heading))
        for wrapped in textwrap.wrap(body, width=82):
            lines.append((10, wrapped))
        lines.append((10, ""))

    content_cmds = ["BT"]
    y = 750
    for size, line in lines:
        if y < 60:
            break
        if line:
            content_cmds.append(f"/F1 {size} Tf")
            content_cmds.append(f"1 0 0 1 54 {y} Tm")
            content_cmds.append(f"({_pdf_escape(line)}) Tj")
        y -= (size + 5)
    content_cmds.append("ET")
    stream_bytes = "\n".join(content_cmds).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii") + stream_bytes + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    path.write_bytes(bytes(pdf))


def write_docx(path: Path, title: str, sections: list[tuple[str, str]]) -> None:
    """Write a valid OOXML .docx archive readable by python-docx, Word, and XML parsers."""
    paragraphs = [title]
    for heading, body in sections:
        paragraphs.append(heading)
        paragraphs.append(body)

    p_xml = "\n".join(
        f"<w:p><w:r><w:t>{html.escape(p)}</w:t></w:r></w:p>" for p in paragraphs
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{p_xml}</w:body></w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(str(path), "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document_xml)


def write_csv(path: Path, rows: list[list[str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    metadata_records = []

    for doc in DOCUMENTS:
        out_path = DOCS_DIR / doc["source"]
        fmt = doc["format"]

        if fmt == "pdf":
            write_pdf(out_path, doc["title"], doc["sections"])
        elif fmt == "docx":
            write_docx(out_path, doc["title"], doc["sections"])
        elif fmt == "md":
            out_path.write_text(doc["content"].strip() + "\n", encoding="utf-8")
        elif fmt == "csv":
            write_csv(out_path, doc["rows"])
        else:
            raise ValueError(f"Unsupported format: {fmt}")

        metadata_records.append(
            {
                "source": doc["source"],
                "title": doc["title"],
                "category": doc["category"],
                "version": doc["version"],
                "effective_date": doc["effective_date"],
                "access_level": doc["access_level"],
                "status": doc["status"],
                "format": fmt,
            }
        )

    METADATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    METADATA_PATH.write_text(json.dumps(metadata_records, indent=2), encoding="utf-8")
    print(f"Generated {len(metadata_records)} documents in {DOCS_DIR}")
    print(f"Saved metadata manifest to {METADATA_PATH}")


if __name__ == "__main__":
    main()
