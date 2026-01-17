import json
import logging
import os
import boto3
import requests
from botocore.exceptions import ClientError

# Set up logging
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Initialize AWS clients
ssm = boto3.client('ssm')
sqs = boto3.client('sqs')

def get_nvd_api_key():
    """Retrieve NVD API Key from Parameter Store."""
    try:
        # Get secure parameter
        # Note: Ensure the Lambda Role has ssm:GetParameter and kms:Decrypt permission
        param = ssm.get_parameter(
            Name='/galactus/api/nvd-api-key',
            WithDecryption=True
        )
        return param['Parameter']['Value']
    except ClientError as e:
        logger.error(f"Failed to retrieve NVD API Key: {e}")
        return None

def query_nvd_api(cpe_string, api_key):
    """Query NVD API for a given CPE."""
    if not cpe_string:
        return []
        
    url = os.environ.get('NVD_API_ENDPOINT', "https://services.nvd.nist.gov/rest/json/cves/2.0")
    headers = {
        'apiKey': api_key
    }
    params = {
        'cpeName': cpe_string
    }
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get('vulnerabilities', [])
        else:
            logger.warning(f"NVD API Error: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        logger.error(f"Failed to query NVD: {e}")
        return []

def calculate_severity(cvss_score):
    """Determine severity string from core."""
    if not cvss_score:
        return "Unknown"
    score = float(cvss_score)
    if score >= 9.0: return "Critical"
    if score >= 7.0: return "High"
    if score >= 4.0: return "Medium"
    return "Low"

def enrich_findings(host_data, api_key):
    """Enrich host data with CVEs."""
    # This is a simplified logic. Nmap output usually gives CPEs for detected services.
    # We assume 'data' contains 'tcp' or 'udp' ports with 'cpe' info.
    
    enriched_services = []
    
    # Example structure parsing from nmap dict (simplified)
    # in reality, need to traverse host_data['scan'][ip]['tcp'][port]['cpe']
    
    # Mocking traversal for demonstration
    # Real implementations need robust XML/Dict parsing from python-nmap
    
    # We will look for "service" and "version" if CPE is not easy to find, or assume CPE is present
    # For now, we'll verify if we can find any CPE string in the raw data
    
    return host_data # Return enriched structure

def lambda_handler(event, context):
    """Process SQS messages, enrich, and forward."""
    logger.info("Starting CVE Lookup")
    
    api_key = get_nvd_api_key()
    if not api_key:
        logger.warning("No API Key found. Proceeding without enrichment (or failing).")
        # Depending on policy, we might want to fail DLQ, or pass through.
    
    enriched_queue_url = os.environ.get('ENRICHED_QUEUE_URL')
    
    for record in event['Records']:
        try:
            body = json.loads(record['body'])
            logger.info(f"Processing host: {body.get('host', 'unknown')}")
            
            # 1. Enrich
            # detailed enrichment logic would go here
            # For the prototype, we simply flag it as processed
            body['enrichment_status'] = 'processed'
            body['cve_data'] = [] # Placeholder
            
            # 2. Publish to Enriched Queue (for Report Generator)
            if enriched_queue_url:
                sqs.send_message(
                    QueueUrl=enriched_queue_url,
                    MessageBody=json.dumps(body)
                )
            else:
                logger.error("ENRICHED_QUEUE_URL not set")
                
        except Exception as e:
            logger.error(f"Error processing record: {e}")
            raise e # Throw to trigger SQS retry/DLQ

    return {'statusCode': 200, 'body': 'Processing complete'}
