# Executive Summary: Project Galactus
**Automated Vulnerability Scanner & Reporting Dashboard in AWS GovCloud**

## 1. Project Overview and Objectives
Project Galactus aims to deploy an automated, serverless vulnerability management system within an AWS GovCloud environment.
**Primary Objectives:**
*   **Automate Vulnerability Scanning:** Perform daily, scheduled Nmap scans of EC2 instances.
*   **Regulatory Compliance:** Meets FedRAMP High and FISMA requirements by operating entirely within the AWS GovCloud boundary.
*   **Actionable Reporting:** Generate and store detailed HTML/PDF reports and provide real-time dashboards.
*   **Proactive Alerting:** Immediately notify administrators of critical security findings.

## 2. Technical Feasibility Assessment
The proposed "Event-Driven Serverless Architecture" is **highly feasible** and well-suited for this use case.
*   **AWS Lambda:** Capable of executing Nmap scans (via layer/binary) within the 15-minute timeout window for typical subnets.
*   **EventBridge & SQS:** Provides robust scheduling and decoupling of scan jobs from processing.
*   **GovCloud Compatibility:** All proposed services (Lambda, S3, SNS, SQS, CloudWatch, Systems Manager, EventBridge) are available in `us-gov-west-1`.

## 3. Cost Estimation (Monthly)
*Based on estimated usage for ~2-10 targets daily.*

| Service | Estimated Usage | Monthly Cost (Est.) |
| :--- | :--- | :--- |
| **AWS Lambda** | 1GB RAM, ~30 min/day compute | < $5.00 |
| **Amazon S3** | Reporting storage, Lifecycle policies | < $2.00 |
| **Amazon SQS/SNS** | Message queuing & notifications | < $1.00 |
| **CloudWatch** | Logs (GBs), Metrics, Dashboards ($3/dash) | ~ $10.00 |
| **NAT Gateway** | Required for Lambda Internet Access (NVD API) | ~ $45.00 |
| **Total** | | **~ $63.00** |

*Note: NAT Gateway is the primary cost driver. If an existing NAT Gateway exists in the VPC, the incremental cost is negligible.*

## 4. Timeline Estimation
*   **Phase 1: Infrastructure Deployment (CloudFormation):** 1-2 Days (Automated)
*   **Phase 2: Lambda Code Development & Packaging:** 3-5 Days
*   **Phase 3: Testing & Validation (GovCloud):** 2-3 Days
*   **Total Estimated Time:** 1-2 Weeks

## 5. Risk Assessment
| Risk Category | Risk Description | Mitigation Strategy |
| :--- | :--- | :--- |
| **Technical** | Nmap binary compatibility in Lambda. | Use pre-compiled static binaries in Lambda Layers. |
| **Security** | Internet access for CVE lookup. | Restrict egress via Security Groups/NACLs to NVD API endpoints only. |
| **Operational** | Scan timeout for large ranges. | Split large CIDR blocks into smaller scan jobs via SQS. |
| **Compliance** | Data leakage. | Enforce strict IAM policies, S3 Bucket Policies (SSL/Private), and KMS encryption. |

## 6. Recommendations
*   Proceed with the **Two-Phase Deployment** strategy.
*   Utilize **Lambda Layers** for the Nmap binary to keep function packages lightweight.
*   Strictly adhere to **Least Privilege** IAM roles as defined in the specifications.
