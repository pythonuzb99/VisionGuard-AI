import cv2
import time
import logging
import threading
from queue import Queue


class StreamManager:
    def __init__(self, camera_id: str, rtsp_url: str, frame_queue: Queue, frame_skip: int = 3):
        self.camera_id = camera_id
        self.rtsp_url = rtsp_url
        self.frame_queue = frame_queue
        self.frame_skip = frame_skip
        self.running = True

    def _connect(self):
        backoff = 2
        while self.running:
            cap = cv2.VideoCapture(self.rtsp_url)
            if cap.isOpened():
                logging.info(f"[{self.camera_id}] Connected to stream.")
                return cap
            logging.warning(f"[{self.camera_id}] Connection failed. Retrying in {backoff}s...")
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)

    def start(self):
        thread = threading.Thread(target=self._capture_loop, daemon=True)
        thread.start()

    def _capture_loop(self):
        cap = self._connect()
        frame_count = 0

        while self.running:
            ret, frame = cap.read()
            if not ret:
                logging.error(f"[{self.camera_id}] Stream dropped. Reconnecting...")
                cap.release()
                cap = self._connect()
                continue

            frame_count += 1
            if frame_count % self.frame_skip == 0:
                # Resize to max 720p for processing limit
                frame = cv2.resize(frame, (1280, 720))

                if not self.frame_queue.full():
                    self.frame_queue.put({"camera_id": self.camera_id, "frame": frame, "ts": time.time()})
                else:
                    logging.debug(f"[{self.camera_id}] Queue full, dropping frame.")

    def stop(self):
        self.running = False
