# Role-Based Access Control (RBAC) & JML Guide (v1.9)

## Joiner (New Hire Onboarding)
- HR Workday triggers automatic Okta provisioning 24 hours before the employee's start date.
- Baseline `employee` role grants access to Email, Slack, Jira, Confluence, and standard SaaS apps.

## Mover (Role Transfer)
- Department transfers require manager sign-off in SailPoint IdentityNow.
- Previous department entitlements are automatically revoked after a 5-day transition window unless explicitly renewed.

## Leaver (Offboarding)
- **Voluntary termination**: Access is revoked at 17:00 local time on the final working day.
- **Involuntary termination**: Immediate kill-switch execution in Okta and Active Directory within **15 minutes** of HR notification.
