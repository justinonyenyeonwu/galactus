# Deployment Runbook: Project Galactus (Manual Console Edition)
> **Proof of Concept Mode:** This runbook is designed for a "Deploy, Test, Teardown" cycle using the AWS Management Console.

## 1. Prerequisites
*   **AWS Account Access:** Management Console access to your target account.
*   **S3 Bucket:** Use your existing bucket: `galactus-bucket-2026`.

## 2. Phase 1: Prepare Lambda Code
1.  **Package Functions:**
    (Do this locally on your machine)
    *   **Vuln Scanner:**
        1.  Go to `galactus_python_code/vuln_scanner`.
        2.  `pip install -r requirements.txt -t .` (or into a `package` folder and zip).
        3.  Zip the contents into `galactus-vuln-scanner-lambda.zip`.
    *   **Report Generator:**
        1.  Go to `galactus_python_code/report_generator`.
        2.  `pip install -r requirements.txt -t .`
        3.  Zip into `galactus-report-generator-lambda.zip`.
    *   **CVE Lookup:**
        1.  Go to `galactus_python_code/cve_lookup`.
        2.  `pip install -r requirements.txt -t .`
        3.  Zip into `galactus-cve-lookup-lambda.zip`.
    *   **Notification:**
        1.  Go to `galactus_python_code/notification`.
        2.  `pip install -r requirements.txt -t .`
        3.  Zip into `galactus-notification-lambda.zip`.

2.  **Upload to S3:**
    1.  Log into AWS Console > **S3**.
    2.  Open your bucket: `galactus-bucket-2026`.
    3.  Upload the **4 zip files** to the **root** of the bucket (do not put them in a folder).

## 3. Phase 2: Deploy Infrastructure
1.  **CloudFormation Console:**
    1.  Go to **CloudFormation** > **Create stack** > **With new resources (standard)**.
    2.  **Template source:** Choose "Upload a template file".
    3.  Upload `galactus_infrastructure/galactus-infrastructure.yaml`.
    4.  Click **Next**.

2.  **Specify Stack Details:**
    *   **Stack name:** `galactus-poc-stack`
    *   **LambdaCodeBucket:** Enter: `galactus-bucket-2026`.
    *   **VpcId:** Select your default or lab VPC.
    *   **SubnetIds:** Select 1 or 2 private subnets (or public if this is a simple test without NAT). *Note: If you choose private subnets, ensure there is a NAT Gateway, otherwise Lambda cannot reach NVD API.*
    *   **Other Parameters:** Leave defaults or adjust emails.
    *   Click **Next**.

3.  **Configure Stack Options:**
    *   Leave defaults. Click **Next**.

4.  **Review:**
    *   Check "I acknowledge that AWS CloudFormation might create IAM resources".
    *   Click **Submit**.

5.  **Wait:**
    *   Wait for the stack status to reach `CREATE_COMPLETE`.

## 4. Phase 3: Configuration & Testing
1.  **NVD API Key (Parameter Store):**
    *   Go to **Systems Manager** > **Parameter Store**.
    *   Find `/galactus/api/nvd-api-key`.
    *   Click **Edit**.
    *   Enter your NVD API Key (or a dummy value for testing, though lookup will fail).
    *   Save.

2.  **Trigger Scan:**
    *   Go to **Lambda** > **Functions**.
    *   Click `galactus-vuln-scanner-lambda`.
    *   **Test** tab > **Test** button.
    *   Wait for execution to finish.

3.  **Verify Results:**
    *   **SQS:** Check `galactus-scan-results-queue` for messages Popping in/out.
    *   **S3:** Go to the *newly created* `galactus-vuln-report-bucket`. Check for a PDF in `reports/YYYY/MM/...`.
    *   **Email:** Check inbox for "Galactus Notification".

## 5. Phase 4: CLEANUP / TEARDOWN (Critical)
To ensure zero ongoing costs:

1.  **Empty S3 Buckets:**
    *   Go to **S3**.
    *   Select `galactus-vuln-report-bucket`.
    *   Select all objects -> **Delete**.
    *   *CloudFormation cannot delete a non-empty bucket.*

2.  **Delete Stack:**
    *   Go to **CloudFormation**.
    *   Select `galactus-poc-stack`.
    *   Click **Delete**.
    *   Confirm.

3.  **Verify Deletion:**
    *   Ensure the stack status goes to `DELETE_COMPLETE`.
    *   Check **CloudWatch Log Groups** (`/aws/lambda/galactus-*`) and delete them if you want to be thorough (CloudFormation often leaves logs).
