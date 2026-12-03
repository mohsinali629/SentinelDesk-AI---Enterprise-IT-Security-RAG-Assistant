# Firewall Rule & Security Group Change SOP (v1.6)

## Prohibited Rules
- Inbound `0.0.0.0/0` on SSH (TCP 22), RDP (TCP 3389), PostgreSQL (TCP 5432), or Redis (TCP 6379) is **strictly forbidden**.
- All administrative access must traverse the Teleport Bastion (`bastion.internal:443`).

## Change Workflow
1. Submit a Terraform PR in `infra-network-rules` referencing a Jira `NETCHG` ticket.
2. Automated `tfsec` and OPA policy checks must pass with zero critical findings.
3. Production firewall changes require approval from both a Network Engineer and a Security Engineer.
4. Changes are applied during the Tuesday/Thursday 02:00–04:00 UTC maintenance window unless marked Emergency P1.
