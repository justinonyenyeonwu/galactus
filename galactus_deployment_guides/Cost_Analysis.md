# Cost Analysis: Project Galactus

## 1. Overview
This document provides a detailed cost estimation for running Project Galactus in AWS GovCloud (US-West-1). Estimates are based on "On-Demand" pricing and typical usage patterns for a daily vulnerability scan of a small-to-medium environment.

## 2. Monthly Cost Breakdown

| Service | SKUs / Details | Est. Quantity | Unit Price (Est.) | Monthly Cost |
| :--- | :--- | :--- | :--- | :--- |
| **AWS Lambda** | Compute (x86, 1GB RAM) | 54,000 GB-seconds | $0.0000166667 / GB-s | $0.90 |
| | Requests | ~1,000 requests | $0.20 / 1M req | < $0.01 |
| **Amazon S3** | Standard Storage | 1 GB | $0.023 / GB | $0.02 |
| | PUT/COPY/POST/LIST | ~1,000 req | $0.005 / 1k req | $0.01 |
| **Amazon SQS** | Standard Queue Requests | ~5,000 req | $0.40 / 1M req | < $0.01 |
| **Amazon SNS** | Email Notifications | ~100 emails | Free Tier | $0.00 |
| **CloudWatch** | Logs (Ingestion) | 2 GB | $0.50 / GB | $1.00 |
| | Metrics | 10 Custom Metrics | $0.30 / metric | $3.00 |
| | Dashboard | 1 Dashboard | $3.00 / dash | $3.00 |
| | Alarms | 4 Alarms | $0.10 / alarm | $0.40 |
| **Systems Manager** | Parameter Store (Standard) | 5 Parameters | Free | $0.00 |
| | Parameter Store (API Ops) | ~1,000 req | Free Tier | $0.00 |
| **EventBridge** | Scheduled Events | 30 invocations | Free Tier | $0.00 |
| **VPC (Networking)**| **NAT Gateway (Hourly)** | **730 hours** | **$0.045 / hour** | **$32.85** |
| | Data Processing | 1 GB | $0.045 / GB | $0.05 |
| **Total** | | | | **~ $41.25** |

> [!NOTE]
> **NAT Gateway is the largest cost component.** It is required for the Lambda functions in private subnets to reach the NVD API (internet) while remaining secure. If an existing NAT Gateway is already present in `vpc-xxxxxxxxx`, this cost is absorbed by shared infrastructure, reducing the incremental cost of Galactus to **< $10/month**.

## 3. Cost Optimization Recommendations
1.  **Shared NAT Gateway:** Ensure Galactus deploys into an existing VPC with a NAT Gateway to avoid incurring the dedicated hourly charge.
2.  **Lambda Power Tuning:** Test 512MB vs 1024MB for the Scanner Lambda. Lower memory might save costs if CPU is not the bottleneck (though Nmap is network/CPU bound).
3.  **S3 Lifecycle:** The Lifecycle Rule (transition to Glacier after 90 days) will significantly reduce long-term storage costs for compliance reports.
4.  **CloudWatch Logs Retention:** Set log retention to exactly 365 days (or minimum compliance period) to avoid paying for indefinite storage of debug logs.
