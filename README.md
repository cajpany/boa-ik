# Bank of Anthos - GKE Hackathon

This repository contains the implementation for the Bank of Anthos application deployed on Google Kubernetes Engine (GKE).

## Project Details

- **Google Cloud Project**: `<YOUR_PROJECT_ID>`
- **Account**: `<YOUR_GOOGLE_ACCOUNT>`
- **Region/Zone**: `us-central1-a`

> **⚠️ Security Note**: This repository contains only example code and documentation. All personal credentials, project IDs, and sensitive information have been replaced with placeholders. See `SETUP.md` for configuration instructions.

## Architecture

Bank of Anthos is a sample HTTP-based web app that simulates a bank's payment processing network, comprised of microservices including:

- **Frontend** - Serves the website users interact with
- **Ledger Writer** - Writes transaction data to the ledger
- **Balance Reader** - Provides efficient readable cache of user balances  
- **Transaction History** - Provides efficient readable cache of past transactions
- **Contact Service** - Stores and retrieves account contact information
- **User Service** - Manages customer accounts and authentication
- **Load Generator** - Continuously sends requests to the frontend

## Tech Stack

- **Container Orchestration**: Google Kubernetes Engine (GKE)
- **Language**: Go, Java, Python
- **Database**: PostgreSQL, Redis
- **Monitoring**: Google Cloud Operations Suite
- **Service Mesh**: Istio (optional)

## Setup

### Prerequisites
- Google Cloud SDK installed and configured
- kubectl installed
- Docker installed

### Deployment Steps
1. Clone the Bank of Anthos repository
2. Create GKE cluster
3. Deploy the application
4. Configure monitoring and observability

## Hackathon Goals

- [ ] Deploy Bank of Anthos on GKE
- [ ] Implement monitoring and observability
- [ ] Set up CI/CD pipeline
- [ ] Performance testing and optimization
- [ ] Security scanning and hardening

## Resources

- [Bank of Anthos GitHub](https://github.com/GoogleCloudPlatform/bank-of-anthos)
- [GKE Documentation](https://cloud.google.com/kubernetes-engine/docs)
- [Google Cloud Architecture Center](https://cloud.google.com/architecture)

---

**Hackathon Project by ik-labs**