import json
import logging
import os
import boto3
import nmap
from datetime import datetime, timezone
from botocore.exceptions import ClientError

# Set up logging
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Initialize AWS clients
ssm = boto3.client('ssm')
ec2 = boto3.client('ec2')
sqs = boto3.client('sqs')
cloudwatch = boto3.client('cloudwatch')

def get_scan_targets(event=None):
    """Retrieve targets from Event payload, SSM Parameter Store, or resolve EC2 instances."""
    targets = []
    
    # 0. Override from Event (Manual Trigger)
    if event and 'targets' in event:
        logger.info(f"Using manual targets from event: {event['targets']}")
        return event['targets']
    
    # 1. Get manually defined targets from SSM
    try:
        param = ssm.get_parameter(Name='/galactus/config/scan-targets')
        manual_targets = param['Parameter']['Value'].split(',')
        targets.extend([t.strip() for t in manual_targets if t.strip()])
    except ClientError as e:
        logger.warning(f"Could not retrieve scan targets from SSM: {e}")

    # 2. auto-discover EC2 instances (if using dynamic discovery)
    # This is a basic implementation that scans all running instances in the current region
    try:
        response = ec2.describe_instances(Filters=[{'Name': 'instance-state-name', 'Values': ['running']}])
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                # Prefer private IP, fallback to public IP
                # Note: For PoC, use Public IP if outside VPC, or Private IP if inside.
                # Assuming Scanner is inside VPC peering or same VPC.
                ip = instance.get('PrivateIpAddress') or instance.get('PublicIpAddress')
                if ip:
                    targets.append(ip)
    except ClientError as e:
        logger.error(f"Failed to describe EC2 instances: {e}")
        
    return list(set(targets)) # Remove duplicates

def execute_nmap_scan(targets, ports, arguments):
    """Execute Nmap scan against targets."""
    try:
        nm = nmap.PortScanner()
    except nmap.PortScannerError:
        logger.warning("Nmap binary not found. Running in MOCK MODE.")
        return get_mock_results(targets)
    except Exception as e:
        logger.warning(f"Error initializing Nmap: {e}. Running in MOCK MODE.")
        return get_mock_results(targets)

    scan_results = []
    
    for target in targets:
        logger.info(f"Scanning target: {target}")
        try:
            # Note: nmap binary must be available in PATH (provided by Lambda Layer)
            nm.scan(hosts=target, ports=ports, arguments=arguments)
            
            # Simple conversion of nmap result to dict
            if target in nm.all_hosts():
                host_data = nm[target]
                # enrich with scan metadata
                host_data['scan_metadata'] = {
                    'scan_time': datetime.now(timezone.utc).isoformat(),
                    'scanner_args': arguments
                }
                scan_results.append({
                    'host': target,
                    'data': host_data
                })
        except Exception as e:
            logger.error(f"Scan failed for {target}: {e}")
            
    return scan_results

def get_mock_results(targets):
    """Generate mock findings for PoC testing without Nmap binary."""
    results = []
    for t in targets:
        results.append({
            'host': t,
            'data': {
                'scan_metadata': {'scan_time': datetime.now(timezone.utc).isoformat(), 'mock': True},
                'hostname': f'ip-{t.replace(".","-")}.ec2.internal',
                'tcp': {
                    80: {'state': 'open', 'reason': 'syn-ack', 'name': 'http', 'product': 'Apache', 'version': '2.4.41', 'cpe': 'cpe:/a:apache:http_server:2.4.41'},
                    22: {'state': 'open', 'reason': 'syn-ack', 'name': 'ssh', 'product': 'OpenSSH', 'version': '8.2p1', 'cpe': 'cpe:/a:openbsd:openssh:8.2p1'}
                }
            }
        })
    return results

def publish_to_sqs(results):
    """Send scan results to SQS queue."""
    queue_url = os.environ.get('SCAN_RESULTS_QUEUE_URL')
    if not queue_url:
        logger.error("SCAN_RESULTS_QUEUE_URL not defined")
        return

    for result in results:
        try:
            sqs.send_message(
                QueueUrl=queue_url,
                MessageBody=json.dumps(result)
            )
        except ClientError as e:
            logger.error(f"Failed to send message to SQS: {e}")

def lambda_handler(event, context):
    """Main Lambda entry point."""
    logger.info("Starting Galactus Vulnerability Scan")
    
    # Configuration
    # In a real scenario, these might come from SSM too
    PORTS = os.environ.get('SCAN_PORTS', '22,80,443') 
    ARGS = os.environ.get('SCAN_ARGS', '-sV -O') # -sV: Service Detection, -O: OS Detection

    targets = get_scan_targets(event)
    if not targets:
        logger.info("No targets to scan.")
        return {'statusCode': 200, 'body': 'No targets found'}

    logger.info(f"Targets identified: {len(targets)}")

    results = execute_nmap_scan(targets, PORTS, ARGS)
    
    publish_to_sqs(results)
    
    # Emit metrics
    try:
        cloudwatch.put_metric_data(
            Namespace='Galactus/Vulnerabilities',
            MetricData=[
                {
                    'MetricName': 'HostsScanned',
                    'Value': len(targets),
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'ScanSuccess',
                    'Value': len(results),
                    'Unit': 'Count'
                }
            ]
        )
    except Exception as e:
        logger.warning(f"Failed to put metrics: {e}")

    return {
        'statusCode': 200,
        'body': json.dumps(f"Scan completed. Processed {len(results)} hosts.")
    }
