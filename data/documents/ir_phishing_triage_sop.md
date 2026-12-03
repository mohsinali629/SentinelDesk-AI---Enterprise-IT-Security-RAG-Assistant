# Phishing & Suspicious Email Triage SOP (v1.8)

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
