# SatyaScan v2: Privacy-First Explainable Deepfake Detection & DevSecOps Pipeline

[![DevSecOps CI Pipeline](https://github.com/Vidit2406/SatyaScan-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/Vidit2406/SatyaScan-v2/actions/workflows/ci.yml)

**SatyaScan v2** is a forensic-grade deepfake detection platform combining an **EfficientNet-B0** inference backend, **Grad-CAM** visual explainability (XAI), a **Manifest V3 Chrome Extension**, and a hardened **Shift-Left DevSecOps pipeline** targeting AWS ECS Fargate.

---

## System & DevSecOps Architecture

```mermaid
flowchart LR
    subgraph Client["Chrome Extension (Manifest V3)"]
        UI["Media Upload & 5-Frame Temporal Sampler"]
    end

    subgraph Container["Hardened Docker Runtime (Non-Root)"]
        API["FastAPI (/predict_v2, /health)"]
        Model["EfficientNet-B0 + Grad-CAM XAI"]
        API --> Model
    end

    subgraph CI["GitHub Actions DevSecOps CI"]
        Gates["Gitleaks • Ruff • Bandit • Pytest • Checkov • Trivy"]
    end

    subgraph CD["Keyless OIDC CD"]
        Deploy["Short-Lived OIDC Token (No Static Keys)"]
    end

    subgraph AWS["AWS Cloud (Terraform IaC)"]
        ECR["Immutable KMS-Encrypted ECR"]
        ECS["Private ECS Fargate (Read-Only Root FS)"]
        ECR --> ECS
    end

    UI -->|"Localhost / Private API"| API
    Gates --> Deploy
    Deploy -->|"Push SHA Tag + Rollout"| ECR
```

---

## Core Capabilities & Model Performance

| Metric / Feature | Details |
| :--- | :--- |
| **Backbone & XAI** | EfficientNet-B0 classifier with Grad-CAM heatmaps highlighting manipulated facial regions |
| **Validation Accuracy** | **88.74%** |
| **ROC-AUC Score** | **0.93** |
| **Fake Recall** | **97.9%** |
| **CPU Video Latency** | **~1.04s** via 5-frame temporal voting on standard laptop CPUs (no GPU required) |
| **Privacy Model** | Localhost / private-VPC inference with zero third-party media transmission |

---

## DevSecOps Security Controls

| Stage | Tool / Control | Enforcement |
| :--- | :--- | :--- |
| **Secret Scanning** | Gitleaks | Scans full Git commit history on every push/PR |
| **Lint & SAST** | Ruff + Bandit | Static code quality and Python security analysis (`weights_only=True`, safe CORS, structured logging) |
| **Automated Testing** | Pytest + Git LFS | Verifies `/health`, valid inference, Grad-CAM generation, and HTTP 400 error handling against real weights |
| **Container Hardening** | Multi-stage Dockerfile | CPU-only PyTorch (`python:3.11-slim`), OS patches, stripped build tools (`pip`/`setuptools`/`wheel`), non-root `appuser`, zero-dependency Python `HEALTHCHECK` |
| **Image Vulnerability Gate** | Trivy | Blocks builds on any fixed `HIGH` or `CRITICAL` OS/library CVE (remediated 63 CVEs down to **0**) |
| **IaC Security Gate** | Terraform + Checkov | Validates KMS key rotation, immutable ECR tags, least-privilege IAM/SGs, private subnets, and read-only ECS root filesystem |
| **Keyless Cloud CD** | GitHub OIDC (`cd.yml`) | Deploys to AWS ECR & ECS Fargate using short-lived OIDC tokens—zero static AWS keys stored in GitHub |

---

## Quick Start

### 1. Run Backend via Docker (Recommended)
```bash
git clone https://github.com/Vidit2406/SatyaScan-v2.git
cd SatyaScan-v2
git lfs pull

docker build -t satyascan-api:local .
docker run -d --name satyascan-api -p 8000:8000 satyascan-api:local

# Verify container health
curl http://127.0.0.1:8000/health
```

### 2. Load the Chrome Extension (Manifest V3)
1. Open `chrome://extensions/` in Chrome and enable **Developer mode**.
2. Click **Load unpacked** and select the cloned `SatyaScan-v2` root directory.
3. Open the SatyaScan popup, upload an image or video, and click **Start Analysis**.

### 3. Provision AWS Infrastructure (Terraform)
```bash
cd terraform
terraform init
terraform plan \
  -var="vpc_id=vpc-xxxxxxxx" \
  -var='private_subnet_ids=["subnet-xxxx","subnet-yyyy"]'
terraform apply
```
Add the resulting `github_oidc_role_arn` output as a GitHub Repository Secret named `AWS_OIDC_ROLE_ARN` to trigger manual keyless deployments via `.github/workflows/cd.yml`.