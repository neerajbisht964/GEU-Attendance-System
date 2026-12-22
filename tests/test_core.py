import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(self.tmp.name)
        self.student = self.store.add_student('001', 'Test Student', 'BCA')

    def test_duplicate_and_invalid_roll(self):
        for roll in ['001', '../face', '']:
            with self.assertRaises(ValueError): self.store.add_student(roll, 'Name', 'BCA')

    def test_session_dedup_and_reopen(self):
        s = self.store.session('Python', 'BCA')
        self.assertTrue(self.store.mark(s, self.student['id']))
        self.assertFalse(self.store.mark(s, self.student['id']))
        self.assertEqual(len(Store(self.tmp.name).data['sessions'][0]['marks']), 1)
        self.store.end(s)
        with self.assertRaises(ValueError): self.store.mark(s, self.student['id'])
        s2 = self.store.session('Python', 'BCA')
        self.assertTrue(self.store.mark(s2, self.student['id']))

    def test_roster_scope_and_manual_reason(self):
        other = self.store.add_student('002', 'Other', 'Other class')
        s = self.store.session('Python', 'BCA')
        with self.assertRaises(ValueError): self.store.mark(s, other['id'])
        with self.assertRaises(ValueError): self.store.mark(s, self.student['id'], 'Manual')
        self.assertTrue(self.store.mark(s, self.student['id'], 'Manual', 'Camera unavailable'))

    def test_pending_absent_and_csv_safety(self):
        student = self.store.add_student('003', '=HYPERLINK("bad")', 'BCA')
        s = self.store.session('Python', 'BCA')
        self.assertEqual(self.store.rows(s)[0]['Status'], 'Pending')
        self.store.end(s)
        self.assertEqual(self.store.rows(s)[0]['Status'], 'Absent')
        path = Path(self.tmp.name)/'out.csv'; self.store.export(s, path)
        import pandas as pd
        df = pd.read_csv(path, dtype=str)
        self.assertEqual(df.iloc[0]['Roll'], '001')
        self.assertTrue(df.iloc[1]['Name'].startswith("'="))

    def test_demo_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            s = Store(d); s.seed_demo(); s.seed_demo()
            self.assertEqual(len(s.data['students']), 8)
            self.assertEqual(len(s.data['sessions']), 1)


class VisionTests(unittest.TestCase):
    def test_training_reload_and_stale_detection(self):
        import cv2
        import numpy as np
        from vision import Vision
        with tempfile.TemporaryDirectory() as d:
            v = Vision(d)
            with self.assertRaises(ValueError): v.train()
            rng = np.random.default_rng(7)
            sample = rng.integers(0, 255, (160,160), dtype=np.uint8)
            # Synthetic textures exercise the pipeline, not human recognition accuracy.
            for _ in range(15): self.assertTrue(v.capture(1, sample))
            self.assertEqual(v.train(), 15); self.assertTrue(v.ready())
            fresh = Vision(d); fresh.load()
            sid, distance = fresh.predict(sample)
            self.assertEqual(sid, 1); self.assertLess(distance, 60)
            fresh.capture(1, sample); self.assertFalse(fresh.ready())

if __name__ == '__main__': unittest.main()
