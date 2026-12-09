# Sekisho (関所)

**Sekisho** is a Kubernetes-native platform installer that sets up a production-ready web hosting environment with Ingress, TLS certificate management, and AI-capable application deployment.

The name 関所 (*sekisho*) means "checkpoint" or "barrier gate" in Japanese — reflecting the project's role as the controlled entry point to your Kubernetes infrastructure.

## Features

- **Flexible Kubernetes support** — k3s (self-hosted, VPS, bare metal) or any CNCF-conformant cluster (EKS, GKE, AKS, kubeadm)
- **Ingress selection** — ingress-nginx or Traefik, chosen at install time
- **TLS management** — Let's Encrypt via cert-manager, or bring your own certificate
- **Firewall boundary** — security enforced at the Ingress layer with NetworkPolicy
- **Sample application: Honmaru** — a WordPress-to-AI-CMS migration demo using PostgreSQL + pgvector

## Repository layout

```
installer/          Go CLI — interactive installer that provisions the platform
charts/sekisho/     Helm chart for the Sekisho control plane
samples/honmaru/    Sample application (WordPress migration → AI-enhanced CMS)
  backend/          Python FastAPI service (PostgreSQL + pgvector)
  frontend/         Next.js TypeScript application
  migrate/          WordPress XML → Honmaru import scripts
docs/               Architecture and milestone documentation
```

## Quick start (development)

```bash
# Prerequisites: kubectl, helm ≥ 3.14, Go ≥ 1.22, Node.js ≥ 20, Python ≥ 3.12

# Build the installer
cd installer && go build -o sekisho .

# Run the interactive installer
./sekisho install
```

See [docs/DESIGN.md](docs/DESIGN.md) for architecture details and [docs/MILESTONES.md](docs/MILESTONES.md) for the roadmap.

## License

Apache-2.0 — see [LICENSE](LICENSE).
