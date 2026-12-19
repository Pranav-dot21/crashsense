"""AWS Lambda entry point (reference design; NOT deployed or load-tested in this submission).

Phone app POSTs a confirmed crash event (after the rider's cancel window) to API Gateway -> Lambda.
Lambda builds the alert and fans it out through SNS (SMS to contacts) and logs to DynamoDB/CloudWatch.
Env: CRASHSENSE_TOPIC_ARN
"""
import json
from crashsense.detector import CrashEvent
from crashsense.alert import SNSNotifier, build_alert


def lambda_handler(event, context):
    body = json.loads(event["body"]) if isinstance(event.get("body"), str) else event
    ev = CrashEvent(t_impact=body["t_impact"], peak_g=body["peak_g"], pre_speed_kmh=body.get("pre_speed_kmh"),
                    score=body.get("score", 0), confidence=body.get("confidence", 0),
                    severity=body.get("severity", "UNKNOWN"))
    payload = build_alert(ev, body["lat"], body["lon"], body.get("rider", "A rider"), body.get("urban", True))
    notifier = SNSNotifier()
    for contact in body.get("contacts", []):
        notifier.send(contact, payload["text"])
    return {"statusCode": 200, "body": json.dumps({"sent": len(body.get("contacts", [])), "hospitals": payload["hospitals"]})}
