import requests
import os
import time

SLACK_WEBHOOK = os.getenv("SLACK_WEBHOOK")


def send_slack_alert(incident_id, root_cause, duration, confidence, severity="CRITICAL"):
    """
    Send an enterprise-grade structured Slack alert with colored attachment.
    Returns True on success, False on failure.
    """
    if not SLACK_WEBHOOK:
        print("⚠ Slack webhook not configured.")
        return False

    color = "#ff0000" if severity == "CRITICAL" else "#ff9900"

    payload = {
        "text": f"🚨 *{severity} INCIDENT DETECTED*",
        "attachments": [
            {
                "color": color,
                "fields": [
                    {"title": "Incident ID",  "value": incident_id,          "short": True},
                    {"title": "Root Cause",   "value": root_cause,           "short": True},
                    {"title": "Severity",     "value": severity,             "short": True},
                    {"title": "Duration",     "value": f"{duration}s",       "short": True},
                    {"title": "Confidence",   "value": str(round(confidence, 2)), "short": True},
                ],
                "footer": "AI-RCA Incident Engine",
                "ts": time.time()
            }
        ]
    }

    try:
        response = requests.post(SLACK_WEBHOOK, json=payload, timeout=5)

        if response.status_code == 200:
            print("✅ Slack alert delivered successfully")
            return True
        else:
            print(f"❌ Slack failed with status {response.status_code}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Slack request error: {e}")
        return False
