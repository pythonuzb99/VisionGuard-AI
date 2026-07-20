from shapely.geometry import Point, Polygon
import time
import redis
import json


class EventEngine:
    def __init__(self, redis_host='localhost', redis_port=6379):
        self.r = redis.Redis(host=redis_host, port=redis_port, db=0)
        self.zones = {
            "restricted_area_1": Polygon([(100, 100), (500, 100), (500, 400), (100, 400)])
        }
        self.track_history = {}  # track_id: {"entry_time": float, "alerted": bool}

    def evaluate(self, camera_id: str, tracked_objects: list, frame):
        for obj in tracked_objects:
            tid = obj['track_id']
            x1, y1, x2, y2 = obj['box']

            # Bottom-center point of the bounding box (represents feet/wheels)
            foot_x = (x1 + x2) // 2
            foot_y = y2
            pt = Point(foot_x, foot_y)

            for zone_name, polygon in self.zones.items():
                if polygon.contains(pt):
                    if tid not in self.track_history:
                        self.track_history[tid] = {"entry_time": time.time(), "alerted": False}

                    dwell_time = time.time() - self.track_history[tid]["entry_time"]

                    # Rule: Loitering > 10 seconds or immediate intrusion
                    if dwell_time > 10 and not self.track_history[tid]["alerted"]:
                        self._dispatch_event(camera_id, obj, zone_name, "loitering")
                        self.track_history[tid]["alerted"] = True
                else:
                    if tid in self.track_history:
                        del self.track_history[tid]

    def _dispatch_event(self, camera_id: str, obj: dict, zone_name: str, event_type: str):
        event_payload = {
            "camera_id": camera_id,
            "object_type": obj['cls'],
            "event_type": event_type,
            "zone": zone_name,
            "timestamp": time.time()
        }
        # Push to Redis queue for DB Writer and Alert Dispatcher
        self.r.lpush('system_events', json.dumps(event_payload))