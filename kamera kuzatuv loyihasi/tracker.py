from ultralytics.trackers.byte_tracker import BYTETracker


class TrackerArgs:
    def __init__(self):
        self.track_thresh = 0.5
        self.track_buffer = 30
        self.match_thresh = 0.8
        self.mot20 = False


class Tracker:
    def __init__(self):
        self.tracker = BYTETracker(TrackerArgs())

    def update(self, detections: list, frame_shape: tuple):
        """
        Updates ByteTrack with new detections.
        Detections format expected: [x1, y1, x2, y2, conf, cls]
        """
        if not detections:
            return []

        # Convert to tracker required format
        det_arrays = []
        for d in detections:
            det_arrays.append([*d['box'], d['conf'], d['cls']])

        # update() returns tracking boxes with IDs
        tracks = self.tracker.update(det_arrays, frame_shape, frame_shape)

        tracked_objects = []
        for t in tracks:
            tracked_objects.append({
                'track_id': t.track_id,
                'box': t.tlbr.astype(int).tolist(),
                'cls': t.class_id
            })

        return tracked_objects