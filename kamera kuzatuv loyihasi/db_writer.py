import psycopg2
import redis
import json
import time
import logging


class DBWriter:
    def __init__(self, db_url="dbname=analytics user=admin password=localpass host=localhost"):
        self.db_url = db_url
        self.r = redis.Redis(host='localhost', port=6379, db=0)
        self.running = True

    def start(self):
        logging.info("Starting TimescaleDB async writer...")
        while self.running:
            event_data = self.r.rpop('system_events')
            if event_data:
                self._insert_to_db(json.loads(event_data))
            else:
                time.sleep(0.5)  # Prevent CPU spinning

    def _insert_to_db(self, data: dict):
        try:
            conn = psycopg2.connect(self.db_url)
            cursor = conn.cursor()

            query = """
                    INSERT INTO events (time, camera_id, object_type, event_type, zone_name)
                    VALUES (to_timestamp(%s), %s, %s, %s, %s) \
                    """
            cursor.execute(query, (
                data['timestamp'],
                data['camera_id'],
                str(data['object_type']),
                data['event_type'],
                data['zone']
            ))

            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            logging.error(f"DB Write failed: {e}")
            # Put back in queue if DB fails
            self.r.lpush('system_events', json.dumps(data))