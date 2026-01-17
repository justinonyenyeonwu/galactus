import json
import logging
import os
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

sns = boto3.client('sns')

def handler(event, context):
    """
    Handle notification events.
    Expected Payload:
    {
        'type': 'CRITICAL_ALERT' | 'SCAN_COMPLETE',
        'summary': {'Critical': 1, ...},
        'report_url': 'https://...'
    }
    """
    logger.info("Received notification request")
    
    msg_type = event.get('type', 'INFO')
    summary = event.get('summary', {})
    report_url = event.get('report_url', 'Not available')
    
    # Select Topic
    topic_arn = os.environ.get('ADMIN_TOPIC_ARN')
    subject = "Galactus Scan Notification"
    
    if msg_type == 'CRITICAL_ALERT':
        critical_topic = os.environ.get('CRITICAL_TOPIC_ARN')
        if critical_topic:
            topic_arn = critical_topic
        subject = "[CRITICAL] Galactus Vulnerability Alert"
        market = "🚨"
    else:
        marker = "ℹ️"

    # Format Message
    message = f"""
{marker} Project Galactus Notification

Scan Status: {msg_type}
Critical Vulnerabilities: {summary.get('Critical', 0)}
High Vulnerabilities: {summary.get('High', 0)}

Report Link (Expires in 1 hour):
{report_url}

Please review the attached report immediately if critical vulnerabilities are present.

--
Project Galactus Automation
"""

    # Publish
    if topic_arn:
        try:
            sns.publish(
                TopicArn=topic_arn,
                Message=message,
                Subject=subject
            )
            logger.info(f"Notification sent to {topic_arn}")
        except ClientError as e:
            logger.error(f"Failed to publish SNS message: {e}")
            return {'statusCode': 500, 'body': 'SNS Publish Failed'}
    else:
        logger.warning("No Topic ARN configured for this message type")
        
    return {'statusCode': 200, 'body': 'Notification Processed'}

# Standard Lambda Wrapper
def lambda_handler(event, context):
    return handler(event, context)
