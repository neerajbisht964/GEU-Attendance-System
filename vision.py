"""Haar face detection + OpenCV LBPH, matching the reference project's approach."""
from pathlib import Path
import json
import os
import cv2
import numpy as np

SIZE = (160, 160)
THRESHOLD = 60.0  # LBPH distance, NOT a probability. Lower means closer.


def normalize(gray):
    return cv2.equalizeHist(cv2.resize(gray, SIZE))


class Vision:
    def __init__(self, root):
        self.root = Path(root)
        self.samples = self.root / 'samples'
        self.samples.mkdir(exist_ok=True, parents=True)
        self.model_path = self.root / 'model.yml'
        self.meta_path = self.root / 'model.json'
        self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        if self.detector.empty():
            raise RuntimeError('OpenCV face detector could not be loaded.')
        if not hasattr(cv2, 'face'):
            raise RuntimeError('Install opencv-contrib-python. Remove conflicting opencv-python packages first.')
        self.model = None

    def count(self, sid):
        return len(list((self.samples / str(sid)).glob('*.png')))

    def signature(self):
        return [(str(p.relative_to(self.samples)), p.stat().st_mtime_ns, p.stat().st_size)
                for p in sorted(self.samples.glob('*/*.png'))]

    def ready(self):
        if not self.model_path.exists() or not self.meta_path.exists():
            return False
        return json.loads(self.meta_path.read_text())['signature'] == [list(x) for x in self.signature()]

    def faces(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        boxes = self.detector.detectMultiScale(gray, 1.15, 5, minSize=(85, 85))
        return gray, boxes

    def capture(self, sid, gray):
        if cv2.Laplacian(gray, cv2.CV_64F).var() < 45:
            return False
        folder = self.samples / str(sid)
        folder.mkdir(exist_ok=True)
        path = folder / f'{self.count(sid)+1:04}.png'
        if not cv2.imwrite(str(path), normalize(gray)):
            raise OSError('Could not save the face sample.')
        return True

    def train(self):
        images, labels = [], []
        for p in sorted(self.samples.glob('*/*.png')):
            img = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                images.append(normalize(img)); labels.append(int(p.parent.name))
        if not images:
            raise ValueError('Capture student face samples before training.')
        for sid in set(labels):
            if labels.count(sid) < 15:
                raise ValueError(f'Student ID {sid} needs at least 15 samples. Continue capture first.')
        model = cv2.face.LBPHFaceRecognizer_create()
        model.train(images, np.array(labels, dtype=np.int32))
        tmp = self.root / 'model-next.yml'
        model.write(str(tmp))
        os.replace(tmp, self.model_path)
        self.meta_path.write_text(json.dumps({'signature': self.signature(), 'samples': len(images)}))
        self.model = model
        return len(images)

    def load(self):
        if not self.ready():
            raise ValueError('Train the model after capturing or changing face samples.')
        self.model = cv2.face.LBPHFaceRecognizer_create()
        self.model.read(str(self.model_path))

    def predict(self, gray):
        sid, distance = self.model.predict(normalize(gray))
        return (int(sid) if distance < THRESHOLD else None), float(distance)
