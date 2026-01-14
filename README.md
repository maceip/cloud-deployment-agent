# Cloud Deployment Agent

An autonomous LangGraph agent for deploying and managing cloud infrastructure across AWS, GCP, and Azure.

## Features

- **Multi-Cloud Support**: Deploy to AWS, GCP, or Azure from natural language
- **Infrastructure as Code**: Generates and applies Terraform/Pulumi configs
- **Cost Optimization**: Analyzes and suggests cost-efficient resource configurations
- **Security Scanning**: Validates infrastructure against CIS benchmarks
- **Drift Detection**: Monitors deployed resources for configuration drift
- **Rollback Support**: Automatic rollback on deployment failures

## Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                     Cloud Deployment Agent                          │
├─────────────┬──────────────┬──────────────┬───────────────────────┤
│   Planner   │   Executor   │   Validator  │      Monitor          │
│   Node      │   Node       │   Node       │      Node             │
├─────────────┴──────────────┴──────────────┴───────────────────────┤
│                        Tool Layer                                   │
├──────────┬──────────┬───────────┬───────────┬────────────────────┤
│ Terraform│  AWS CLI │  GCloud   │  Azure CLI│   Cost Calculator  │
│   Tool   │   Tool   │   Tool    │    Tool   │       Tool         │
└──────────┴──────────┴───────────┴───────────┴────────────────────┘
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure cloud credentials
export AWS_PROFILE=your-profile
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
export AZURE_SUBSCRIPTION_ID=your-subscription

# Configure OTEL tracing (optional)
export OTEL_EXPORTER_OTLP_ENDPOINT=https://your-shadowmap-endpoint:4318

# Run the agent
python -m agent.main "Deploy a production-ready Kubernetes cluster on GCP"
```

## Example Prompts

```
"Deploy a 3-node Kubernetes cluster on AWS with autoscaling"
"Set up a serverless API backend on GCP with Cloud Run"
"Create a cost-optimized data pipeline on Azure"
"Migrate this Terraform config from AWS to GCP"
```

## OpenTelemetry Integration

The agent exports traces to any OTLP-compatible endpoint:

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=https://your-endpoint:4318
export OTEL_SERVICE_NAME=cloud-deployment-agent
```

## License

MIT
