# Corporate Wi-Fi & Secure Print Guide (v1.4)

## Wi-Fi Networks
- **CorpNet-8021X**: Primary corporate Wi-Fi using EAP-TLS machine certificates pushed via Jamf/Intune. Never enter your Okta password for Wi-Fi.
- **CorpGuest**: Isolated guest network requiring sponsor approval via the captive portal; guest passes expire every 24 hours.

## Secure Print (Follow-Me Printing)
- Print jobs are held in the encrypted PaperCut queue for **12 hours** and automatically purged if unclaimed.
- Tap your employee NFC badge at any Ricoh multifunction printer to release your queued documents.
