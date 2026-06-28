import os
import json
import smtplib
import urllib.request
import logging
from email.mime.text import MIMEText

logger = logging.getLogger("platform.notifications")

class NotificationHub:
    """
    Coordinates dispatching of event messages to Desktop, Slack,
    Teams, Discord, Telegram, Email, and generic Webhooks.
    """
    def __init__(self, config=None):
        # Default config sets channels to False
        self.config = config or {
            "desktop": {"enabled": True},
            "email": {"enabled": False, "smtp_server": "", "smtp_port": 587, "sender": "", "password": "", "recipient": ""},
            "slack": {"enabled": False, "webhook_url": ""},
            "teams": {"enabled": False, "webhook_url": ""},
            "discord": {"enabled": False, "webhook_url": ""},
            "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
            "webhook": {"enabled": False, "url": ""}
        }

    def send_notification(self, title, message):
        """Dispatches notification payloads to all enabled communication channels."""
        dispatched = []
        
        # 1. Desktop Notification
        if self.config.get("desktop", {}).get("enabled"):
            self._send_desktop(title, message)
            dispatched.append("desktop")

        # 2. Slack Webhook
        if self.config.get("slack", {}).get("enabled"):
            url = self.config["slack"].get("webhook_url")
            if url:
                self._send_slack(url, title, message)
                dispatched.append("slack")

        # 3. Teams Webhook
        if self.config.get("teams", {}).get("enabled"):
            url = self.config["teams"].get("webhook_url")
            if url:
                self._send_teams(url, title, message)
                dispatched.append("teams")

        # 4. Discord Webhook
        if self.config.get("discord", {}).get("enabled"):
            url = self.config["discord"].get("webhook_url")
            if url:
                self._send_discord(url, title, message)
                dispatched.append("discord")

        # 5. Telegram Message
        if self.config.get("telegram", {}).get("enabled"):
            token = self.config["telegram"].get("bot_token")
            chat_id = self.config["telegram"].get("chat_id")
            if token and chat_id:
                self._send_telegram(token, chat_id, message)
                dispatched.append("telegram")

        # 6. Email alert
        if self.config.get("email", {}).get("enabled"):
            c = self.config["email"]
            self._send_email(c, title, message)
            dispatched.append("email")

        # 7. Generic Webhook
        if self.config.get("webhook", {}).get("enabled"):
            url = self.config["webhook"].get("url")
            if url:
                self._send_webhook(url, title, message)
                dispatched.append("webhook")

        logger.info(f"Dispatched notification '{title}' to channels: {', '.join(dispatched)}")
        return dispatched

    def _send_desktop(self, title, message):
        """Triggers local OS desktop balloon notifications or logs fallbacks."""
        # Non-blocking OS notification popup using PowerShell toast fallbacks on Windows
        try:
            import subprocess
            powershell_cmd = f"""
            [void] [System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms')
            $notification = New-Object System.Windows.Forms.NotifyIcon
            $notification.Icon = [System.Drawing.SystemIcons]::Information
            $notification.BalloonTipTitle = '{title}'
            $notification.BalloonTipText = '{message}'
            $notification.Visible = $true
            $notification.ShowBalloonTip(5000)
            """
            subprocess.Popen(["powershell", "-Command", powershell_cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            logger.debug("Triggered Windows desktop balloon toast successfully.")
        except Exception as e:
            logger.warning(f"Failed to show PowerShell toast: {e}. Falling back to standard print.")
            print(f"\n*** NOTIFICATION: {title} ***\n{message}\n")

    def _send_slack(self, url, title, message):
        payload = {"text": f"*{title}*\n{message}"}
        self._post_json_payload(url, payload)

    def _send_teams(self, url, title, message):
        payload = {
            "type": "message",
            "attachments": [{
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "type": "AdaptiveCard",
                    "body": [
                        {"type": "TextBlock", "size": "Medium", "weight": "Bolder", "text": title},
                        {"type": "TextBlock", "text": message}
                    ],
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "version": "1.2"
                }
            }]
        }
        self._post_json_payload(url, payload)

    def _send_discord(self, url, title, message):
        payload = {
            "embeds": [{
                "title": title,
                "description": message,
                "color": 5198940 # Indigo theme hex representation
            }]
        }
        self._post_json_payload(url, payload)

    def _send_telegram(self, token, chat_id, message):
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {"chat_id": chat_id, "text": message}
        self._post_json_payload(url, payload)

    def _send_email(self, config_email, title, message):
        try:
            msg = MIMEText(message)
            msg["Subject"] = title
            msg["From"] = config_email["sender"]
            msg["To"] = config_email["recipient"]

            with smtplib.SMTP(config_email["smtp_server"], int(config_email["smtp_port"])) as server:
                server.starttls()
                server.login(config_email["sender"], config_email["password"])
                server.send_message(msg)
            logger.debug("Dispatched SMTP email notification successfully.")
        except Exception as e:
            logger.error(f"Failed to dispatch email alert: {e}")

    def _send_webhook(self, url, title, message):
        payload = {"event_title": title, "event_message": message, "timestamp": time.time()}
        self._post_json_payload(url, payload)

    def _post_json_payload(self, url, payload_dict):
        headers = {"Content-Type": "application/json"}
        data = json.dumps(payload_dict).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as res:
                res.read()
        except Exception as e:
            logger.error(f"Failed to post webhook event to {url}: {e}")
