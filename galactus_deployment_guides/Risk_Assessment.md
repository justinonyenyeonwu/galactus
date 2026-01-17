# Risk Assessment: Project Galactus

## 1. Risk Matrix

| Risk ID | Risk Category | Description | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R-01** | Technical | **Nmap Binary Failure:** Static binary incompatible with Lambda runtime updates. | Low | High | Use container image for Lambda OR maintain a dedicated Lambda Layer with statically linked binaries. Test with each runtime upgrade. |
| **R-02** | Security | **Data Leakage:** Reports accessible publicly via S3. | Very Low | Critical | Enabling S3 Block Public Access (Account & Bucket level). Using Bucket Policies to enforce `aws-us-gov` transport. |
| **R-03** | Operational | **Scan Timeout:** Daily scan exceeds 15-minute Lambda limit. | Medium | Medium | Break large CIDR blocks into smaller subnets. Distribute scan jobs across multiple concurrent Lambda invocations via SQS. |
| **R-04** | Compliance | **Unauthorized API Access:** NVD API key compromise. | Low | Medium | Store API Key in SSM Parameter Store (SecureString) with KMS encryption. Restrict IAM access to Decrypt permissions. |
| **R-05** | Availability | **NVD API Downtime:** CVE lookup fails. | Medium | Low | Implement retry logic with exponential backoff. Design system to allow "partial" reports (findings without CVE details) if enrichment fails. |

## 2. GovCloud Specific Considerations
*   **Data Sovereignty:** All data (logs, reports, potential findings) must remain within the `us-gov-west-1` region. Cross-region replication to commercial regions is strictly prohibited.
*   **FIPS Endpoints:** While not strictly required for all internal traffic, preference should be given to FIPS-validated endpoints where available (e.g., S3, IAM).
*   **IAM Policies:** "Wildcard" permissions (`*`) in `Resource` fields are generally flagged by FedRAMP auditors. We have scoped down policies to specific ARNs (e.g., specific SQS Queues and Buckets) where possible.
