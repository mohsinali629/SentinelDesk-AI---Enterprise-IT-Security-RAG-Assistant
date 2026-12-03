# DDoS Detection & Traffic Scrubbing Guide (v1.4)

## Trigger Thresholds
Automated Cloudflare Magic Transit and AWS Shield Advanced alerts fire when:
- Volumetric SYN/UDP flood exceeds **50 Gbps** or **15 million packets per second (Mpps)**.
- Layer 7 HTTP(S) request rate exceeds **100,000 requests/minute** from anomalous ASNs or JA3 fingerprints.

## Mitigation Steps
1. Verify traffic anomaly in Grafana `Network Edge > DDoS Telemetry`.
2. Enable **Under Attack Mode** on Cloudflare for the targeted public hostname.
3. Apply rate-limiting WAF rule `RL-STRICT-100` (100 req/min per IP) for API endpoints `/api/v1/auth/*` and `/api/v1/search`.
4. Never null-route primary BGP prefixes without approval from the Principal Network Architect.
