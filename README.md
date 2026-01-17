# Galactus: Serverless Vulnerability Scanner for AWS GovCloud

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![AWS](https://img.shields.io/badge/AWS-GovCloud-orange)

**Galactus** is an automated, event-driven vulnerability management system designed for **AWS GovCloud** environments. It leverages a fully serverless architecture to perform scheduled port scans, identifying security risks in EC2 fleets without the need for permanent scanner infrastructure.

---

## 🚀 Key Features

*   **Serverless Nmap Scanning:** Runs ephemeral Nmap scans via AWS Lambda to minimize cost and management overhead.
*   **Event-Driven Architecture:** Uses Amazon EventBridge and SQS to decouple scanning, analysis, and reporting for high scalability.
*   **Automated CVE Enrichment:** Integrates with the **NIST NVD API** to automatically correlate open ports with known vulnerabilities (CVEs).
*   **Compliance-Ready Reports:** Generates detailed **HTML and PDF reports** stored securely in S3 with lifecycle management.
*   **Real-Time Alerting:** Critical findings trigger immediate alerts via Amazon SNS to administrators.
*   **GovCloud Compatible:** All components are verified for deployment in `us-gov-west-1`.

---

## 🏗️ Architecture

![Architecture Diagram](./galactus_deployment_guides/galactus-arch-diagram.png)

The system operates in three main phases:
1.  **Scan Phase:** Scheduled EventBridge events trigger the **Scanner Lambda**, which pulls targets from SSM and scans them.
2.  **Enrichment Phase:** Raw results are queued in SQS and picked up by the **CVE Lookup Lambda**, which queries the NIST NVD database.
3.  **Reporting Phase:** Enriched data is processed by the **Report Generator Lambda** to create visual dashboards and alert on critical issues.

---

## 🛠️ Technology Stack

*   **Compute:** AWS Lambda (Python 3.11)
*   **Queuing:** Amazon SQS
*   **Storage:** Amazon S3 (Server-Side Encrypted)
*   **Orchestration:** Amazon EventBridge
*   **Monitoring:** CloudWatch Metrics & Dashboards
*   **Infrastructure as Code:** AWS CloudFormation

---

## 📂 Project Structure

```bash
galactus/
├── galactus_deployment_guides/  # Detailed architecture and runbooks
├── galactus_infrastructure/     # CloudFormation templates
├── galactus_python_code/        # Lambda function source code
│   ├── vuln_scanner/            # Nmap scanner logic
│   ├── cve_lookup/              # NIST API integration
│   ├── report_generator/        # PDF/HTML generation
│   └── notification/            # SNS alerting logic
└── galactus_lambda_packages/    # Pre-built deployment packages
```

## 🔧 Deployment

See the [Deployment Runbook](./galactus_deployment_guides/Deployment_Runbook.md) for full instructions.

### Quick Start (CloudFormation)

1.  **Package Lambdas:** Zip the contents of each folder in `galactus_python_code`.
2.  **Upload Artifacts:** Upload the zips to your Lambda Code S3 bucket.
3.  **Deploy Stack:**
    ```bash
    aws cloudformation deploy \
      --template-file galactus_infrastructure/galactus-infrastructure.yaml \
      --stack-name galactus-stack \
      --parameter-overrides AdminEmail1=your-email@example.com
    ```

---

## 🛡️ Security & Compliance

*   **Least Privilege:** Custom IAM roles restrict Lambda permissions to only necessary actions.
*   **Encryption:** All data at rest (S3, SQS) and in transit is encrypted.
*   **Network Isolation:** Lambda functions run in private subnets with strict Security Groups.

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
