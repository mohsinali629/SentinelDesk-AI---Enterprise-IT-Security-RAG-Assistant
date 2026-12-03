# SOC 2 Type II Audit & Evidence Collection Guide (v1.5)

## Automated Evidence Collection
Vanta continuously monitors 85+ automated controls across AWS, Okta, GitHub, and CrowdStrike.

## Key Audit Controls
- **CC6.1 (Logical Access)**: Quarterly user access reviews (UAR) must achieve 100% completion within 14 days.
- **CC7.2 (Anomaly Monitoring)**: SIEM alerts must be triaged 24/7 with documented resolution notes in TheHive.
- **CC8.1 (Change Management)**: All production code changes require a peer-reviewed GitHub PR with branch protection enabled; direct pushes to `main` are blocked.
