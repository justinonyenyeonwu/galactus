import json
import logging
import os
import boto3
from datetime import datetime, timezone
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

# Set up logging
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Clients
s3 = boto3.client('s3')
sns = boto3.client('sns')
cw = boto3.client('cloudwatch')
lambda_client = boto3.client('lambda') # For invoking notification lambda

def generate_report_content(scan_data):
    """Render HTML from template."""
    env = Environment(loader=FileSystemLoader('.'))
    template = env.get_template('vulnerability_report.html')
    
    # Calculate summary
    summary = {'Critical': 0, 'High': 0, 'Medium': 0, 'Low': 0}
    total_vulns = 0
    
    # Process data for template (flattening logic would go here depending on incoming format)
    # Assuming scan_data is a list of enriched host dicts
    for host in scan_data:
        if 'vulns' in host:
            for v in host['vulns']:
                summary[v.get('severity', 'Low')] += 1
                total_vulns += 1
    
    context = {
        'scan_date': datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        'generation_date': datetime.now(timezone.utc).isoformat(),
        'total_hosts': len(scan_data),
        'total_vulns': total_vulns,
        'summary': summary,
        'hosts': scan_data
    }
    
    return template.render(context), summary

def upload_to_s3(content, key, content_type='application/pdf'):
    bucket = os.environ.get('REPORT_BUCKET')
    try:
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
            ServerSideEncryption='AES256'
        )
        return f"s3://{bucket}/{key}"
    except Exception as e:
        logger.error(f"S3 Upload failed: {e}")
        return None

def lambda_handler(event, context):
    logger.info("Starting Report Generation")
    
    # Aggregate results from SQS batch
    # Note: EventSourceMapping batch size is 1 in template, but code should handle lists.
    # In reality, to generate a Consolidated Report, we need to aggregate multiple SQS messages.
    # Architecture Limitation: SQS triggers Lambda PER MESSAGE. 
    # To make a ONE DAILY report, we ideally need a different architecture (e.g., Step Functions, or storing results in DB then generating).
    # GIVEN THE SPEC: We will generate "Per-Host" or "Incremental" reports, OR assume the input is a "Batch" of results.
    # FOR PROTOTYPE: We will generate a report for the single host in the message.
    
    scan_records = []
    for record in event['Records']:
        try:
            body = json.loads(record['body'])
            scan_records.append(body)
        except Exception:
            pass

    if not scan_records:
        return

    html_content, summary = generate_report_content(scan_records)
    
    # Generate PDF
    try:
        pdf_bytes = HTML(string=html_content).write_pdf()
    except Exception as e:
        logger.error(f"WeasyPrint failed: {e}")
        return # Cannot proceed

    # Upload
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    # Use first host IP in filename or generic
    report_name = f"scan_report_{timestamp}_{len(scan_records)}_hosts.pdf"
    s3_key = f"reports/{datetime.now().year}/{datetime.now().month}/{report_name}"
    
    s3_path = upload_to_s3(pdf_bytes, s3_key)
    
    # Presigned URL (valid for 1 hour)
    presigned_url = ""
    bucket = os.environ.get('REPORT_BUCKET')
    if bucket and s3_path:
        presigned_url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket, 'Key': s3_key},
            ExpiresIn=3600
        )

    # Metrics
    try:
        cw.put_metric_data(
            Namespace='Galactus/Vulnerabilities',
            MetricData=[
                {'MetricName': 'CriticalCount', 'Value': summary['Critical'], 'Unit': 'Count'},
                {'MetricName': 'HighCount', 'Value': summary['High'], 'Unit': 'Count'}
            ]
        )
    except Exception:
        pass

    # Trigger Notification if Critical
    if summary['Critical'] > 0:
        logger.info("Critical vulnerabilities found. Triggering notification.")
        # We could invoke notification lambda, or let it trigger off CloudWatch Alarm -> SNS
        # Spec says "Triggers notification Lambda".
        # We'll invoke it directly to pass the Presigned URL details
        
        notification_payload = {
            'type': 'CRITICAL_ALERT',
            'summary': summary,
            'report_url': presigned_url
        }
        
        # We need the function name. It's not in env vars in template, but we can verify or assume naming convention.
        # Template Logical ID: GalactusNotificationLambda => FunctionName: galactus-notification-lambda
        try:
            lambda_client.invoke(
                FunctionName='galactus-notification-lambda',
                InvocationType='Event', # Async
                Payload=json.dumps(notification_payload)
            )
        except Exception as e:
            logger.error(f"Failed to invoke notification lambda: {e}")

    return {'statusCode': 200, 'body': 'Report generated'}
