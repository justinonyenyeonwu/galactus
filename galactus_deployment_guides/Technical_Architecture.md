# Technical Architecture: Project Galactus

## 1. Architecture Diagram
```mermaid
graph TD
    Trigger[EventBridge Schedule] -->|Triggers| ScannerLambda[Galactus-Vuln-Scanner-Lambda]
    Admin[Admin User] -->|Manual Trigger| ScannerLambda
    
    subgraph VPC [AWS GovCloud VPC]
        ScannerLambda -->|Scans| EC2[EC2 Targets]
    end
    
    ScannerLambda -->|Raw Results| ResultsQueue[SQS: Galactus-Scan-Results-Queue]
    
    ResultsQueue -->|Trigger| CVELambda[Galactus-CVE-Lookup-Lambda]
    CVELambda -->|Query| NVD[NVD NIST API]
    CVELambda -->|Enriched Results| EnrichedQueue[SQS: Galactus-Enriched-Results-Queue]
    
    EnrichedQueue -->|Trigger| ReportLambda[Galactus-Report-Generator-Lambda]
    
    ReportLambda -->|Store Report| S3[S3: Reports Bucket]
    ReportLambda -->|Metrics| CW[CloudWatch Metrics]
    ReportLambda -->|Critical Alert| SNS[SNS: Critical & Admin Topics]
    
    SNS -->|Email| Admins[Admin Emails]
```

### 1.1 Detailed Workflow Sequence
```mermaid
sequenceDiagram
    autonumber
    participant EB as EventBridge
    participant VS as Scanner Lambda
    participant SSM as SSM Param Store
    participant EC2 as EC2 API
    participant SQS1 as Scan Results Queue
    participant CVE as CVE Lookup Lambda
    participant NVD as NVD NIST API
    participant SQS2 as Enriched Queue
    participant REP as Report Gen Lambda
    participant S3 as S3 Bucket
    participant SNS as SNS Topic
    participant ADMIN as Admin Email

    Note over EB, VS: 1. Scheduled Trigger (02:00 UTC)
    EB->>VS: Trigger Scan Event
    
    activate VS
    VS->>SSM: Get Config (Ports, Targets)
    VS->>EC2: DescribeInstances (filter by tag/subnet)
    loop For Each Target
        VS->>VS: Run Nmap (Port Scan + Service Detect)
    end
    VS->>SQS1: Send Raw Scan Results (JSON)
    deactivate VS

    Note over SQS1, CVE: 2. Enrichment Phase
    SQS1->>CVE: Trigger Lambda (New Message)
    activate CVE
    CVE->>NVD: Query CVEs (using CPE)
    NVD-->>CVE: Return CVE Data
    CVE->>SQS2: Send Enriched Results
    deactivate CVE

    Note over SQS2, REP: 3. Reporting Phase
    SQS2->>REP: Trigger Lambda (New Message)
    activate REP
    REP->>REP: Generate HTML & PDF Report
    REP->>S3: Upload Reports
    
    rect rgb(240, 240, 240)
    Note over REP, SNS: 4. Alerting
    alt Critical Vulnerabilities Found
        REP->>SNS: Publish Critical Alert
        SNS-->>ADMIN: Send Email Notification
    else Standard Report
        REP->>SNS: Publish Scan Summary
    end
    end
    deactivate REP
```

## 2. Data Flow
1.  **Trigger:** EventBridge initiates the `galactus-vuln-scanner-lambda` daily at 02:00 UTC.
2.  **Scan:** The Scanner Lambda retrieves targets from SSM Parameter Store, identifies EC2 instances, and executes Nmap.
3.  **Queue:** Raw scan results are converted to JSON and pushed to the `galactus-scan-results-queue`.
4.  **Enrichment:** `galactus-cve-lookup-lambda` processes messages, queries the NVD API, and pushes enriched data to the `galactus-enriched-results-queue`.
5.  **Reporting:** `galactus-report-generator-lambda` takes enriched data, renders HTML/PDF reports, and uploads them to S3.
6.  **Notification:** If Critical vulnerabilities are found, SNS alerts are sent immediately.

## 3. Component Descriptions
*   **Galactus-Vuln-Scanner-Lambda:** The workhorse function. Requires VPC access to reach private EC2 instances. Uses `python-nmap` and a static Nmap binary.
*   **Galactus-CVE-Lookup-Lambda:** External-facing function. Connects to `services.nvd.nist.gov` to fetch latest CVE data.
*   **Galactus-Report-Generator-Lambda:** Formatting engine. Uses Jinja2 for templating and WeasyPrint/ReportLab for PDF generation.
*   **SQS Queues:** Decouples the long-running scan process from the quick enrichment and reporting steps.
*   **S3 Buckets:** Secure storage for generated reports. Enforces encryption and lifecycle policies.

## 4. Security Architecture
*   **IAM:** Granular roles for each Lambda function (e.g., `GalactusRole-Lambda-VulnScanner` can only DescribeInstances and Put SQSMessages).
*   **Encryption:** all S3 buckets use SSE-S3; SQS/SNS use SSE-KMS.
*   **Network:** Scanner Lambda runs in private subnets; Outbound traffic strictly controlled via Security Groups.
