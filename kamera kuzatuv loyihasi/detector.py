from ultralytics import YOLO
import numpy as np


class Detector:
    def __init__(self, model_path: str = "yolov8n.pt"): # MANA SHU QATOR O'ZGARDI
        # Load exported ONNX model leveraging TensorRT/CUDA if available
        self.model = YOLO(model_path, task='detect')
        self.target_classes = [0, 2, 3, 5, 7] # person, car, motorcycle, bus, truck

    def process_frame(self, frame: np.ndarray):
        """
        Runs inference and returns bounding boxes.
        Returns: list of dicts [{'box': [x1, y1, x2, y2], 'conf': float, 'cls': int}]
        """
        results = self.model(frame, classes=self.target_classes, verbose=False)[0]
        detections = []

        for box in results.boxes:
            b = box.xyxy[0].cpu().numpy().astype(int).tolist()
            c = float(box.conf[0].cpu().numpy())
            cls = int(box.cls[0].cpu().numpy())
            detections.append({'box': b, 'conf': c, 'cls': cls})

        return detections