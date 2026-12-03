# Internal DNS & TLS Certificate Lifecycle SOP (v1.3)

## Certificate Authority & Validity
- Public-facing TLS certificates are managed automatically via Let's Encrypt / AWS ACM with 90-day validity.
- Internal `*.internal` services use our private Vault PKI CA with 30-day short-lived certificates renewed automatically by `cert-manager`.

## Expiry Alerts
- Monitoring fires a Warning alert at **14 days** before expiration and a P2 Critical alert at **3 days** before expiration.
- Minimum supported TLS version is **TLS 1.2** (TLS 1.3 preferred). TLS 1.0 and 1.1 are disabled across all load balancers.
