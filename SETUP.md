# Setup Guide

This guide helps you configure the project with your own Google Cloud credentials.

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **$300 free credits** (available for new accounts)
3. **Docker Desktop** installed
4. **kubectl** installed

## Configuration Steps

### 1. Google Cloud Setup

```bash
# Set your own project ID (replace with your actual project)
export PROJECT_ID="your-gke-hackathon-project"
export REGION="us-central1"
export ZONE="us-central1-a"

# Authenticate with your Google account
gcloud auth login

# Create or select your project
gcloud projects create $PROJECT_ID  # Or use existing project
gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE
```

### 2. Enable Required APIs

```bash
# Enable all necessary APIs
gcloud services enable container.googleapis.com
gcloud services enable artifactregistry.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable aiplatform.googleapis.com
gcloud services enable compute.googleapis.com
```

### 3. Git Configuration

```bash
# Configure git with your details
git config user.name "your-username"
git config user.email "your-email@domain.com"
```

### 4. Environment Variables

Create a `.env` file (this is gitignored) with your configuration:

```bash
# .env file
PROJECT_ID=your-gke-hackathon-project
REGION=us-central1
ZONE=us-central1-a
CLUSTER_NAME=gke-hackathon-cluster
```

## Security Notes

- Never commit personal credentials to the repository
- Use environment variables for sensitive configuration
- The `.env` file is automatically ignored by git
- Replace all `<YOUR_*>` placeholders with your actual values

## Verification

```bash
# Verify your setup
gcloud config list
gcloud services list --enabled
kubectl version --client
docker --version
```

You should see your project ID, enabled APIs, and tool versions.