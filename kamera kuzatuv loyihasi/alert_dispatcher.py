import requests
import redis
import json
import time
import logging


class AlertDispatcher:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.r = redis.Redis(host='localhost', port=6379, db=0)
        self.running = True

    def start(self):
        logging.info("Starting Alert Dispatcher...")
        while self.running:
            # Note: In production, duplicate the queue event in event_engine
            # (e.g., 'alert_events' queue) to avoid consuming the DB's event
            event_data = self.r.rpop('alert_events')
            if event_data:
                self._send_telegram(json.loads(event_data))
            else:
                time.sleep(1)

    def _send_telegram(self, data: dict):
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        msg = f"🚨 *SECURITY ALERT*\nEvent: {data['event_type']}\nZone: {data['zone']}\nCamera: {data['camera_id']}"

        payload = {"chat_id": self.chat_id, "text": msg, "parse_mode": "Markdown"}

        try:
            response = requests.post(url, json=payload, timeout=5)
            response.raise_for_status()
        except Exception as e:
            logging.error(f"Failed to send alert: {e}")