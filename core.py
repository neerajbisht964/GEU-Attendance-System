"""Local roster, session and CSV persistence. No GUI or camera dependency."""
from pathlib import Path
from datetime import datetime
import csv
import json
import os
import re


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / 'records.json'
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {'students': [], 'sessions': []}

    def save(self):
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=2), encoding='utf-8')
        os.replace(tmp, self.path)

    def add_student(self, roll, name, course):
        roll, name, course = roll.strip(), name.strip(), course.strip()
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,24}', roll):
            raise ValueError('Roll number: use 1–24 letters, numbers, hyphens or underscores.')
        if not name or not course or len(name) > 80 or len(course) > 60:
            raise ValueError('Enter a name (up to 80 characters) and class (up to 60).')
        if any(s['roll'].casefold() == roll.casefold() for s in self.data['students']):
            raise ValueError('This roll number is already registered.')
        s = {'id': max([s['id'] for s in self.data['students']], default=0)+1,
             'roll': roll, 'name': name, 'course': course}
        self.data['students'].append(s)
        self.save()
        return s

    def session(self, subject, course):
        if not subject.strip() or not course.strip():
            raise ValueError('Enter a subject and class before starting.')
        roster = [s.copy() for s in self.data['students'] if s['course'] == course]
        if not roster:
            raise ValueError('Register students in this class first.')
        session = {'id': datetime.now().strftime('%Y%m%d-%H%M%S-%f'), 'subject': subject.strip(),
                   'course': course, 'started': datetime.now().isoformat(timespec='seconds'),
                   'ended': None, 'roster': roster, 'marks': {}}
        self.data['sessions'].append(session)
        self.save()
        return session

    def mark(self, session, student_id, method='Face', note=''):
        if session['ended']:
            raise ValueError('This session has ended.')
        if student_id not in [s['id'] for s in session['roster']]:
            raise ValueError('Student is not in this session’s class.')
        key = str(student_id)
        if key in session['marks']:
            return False
        if method not in ('Face', 'Manual', 'Demo'):
            raise ValueError('Unknown attendance method.')
        if method == 'Manual' and not note.strip():
            raise ValueError('A reason is required for a manual entry.')
        session['marks'][key] = {'time': datetime.now().strftime('%H:%M:%S'), 'method': method, 'note': note.strip()}
        self.save()
        return True

    def end(self, session):
        session['ended'] = datetime.now().isoformat(timespec='seconds')
        self.save()

    def rows(self, session):
        rows = []
        for s in session['roster']:
            m = session['marks'].get(str(s['id']), {})
            rows.append({'Roll': s['roll'], 'Name': s['name'], 'Class': s['course'],
                         'Subject': session['subject'], 'Session': session['id'],
                         'Status': 'Present' if m else ('Absent' if session['ended'] else 'Pending'),
                         'Time': m.get('time', ''), 'Method': m.get('method', ''), 'Note': m.get('note', '')})
        return rows

    def export(self, session, path):
        import pandas as pd
        rows = self.rows(session)
        # Prevent spreadsheet formula evaluation when opening a CSV.
        safe = [{k: ("'"+v if isinstance(v, str) and v.lstrip().startswith(('=', '+', '-', '@')) else v)
                 for k, v in row.items()} for row in rows]
        pd.DataFrame(safe).to_csv(path, index=False, encoding='utf-8-sig', quoting=csv.QUOTE_ALL)

    def seed_demo(self):
        if self.data['students']:
            return
        for i, name in enumerate(['Aarav Sharma', 'Diya Mehta', 'Kabir Verma', 'Isha Patel',
                                  'Rohan Singh', 'Ananya Rao', 'Vihaan Gupta', 'Meera Joshi'], 1):
            self.add_student(f'BCA{i:03}', name, 'BCA • Semester 3')
        s = self.session('Python Programming', 'BCA • Semester 3')
        for student in self.data['students'][:6]:
            self.mark(s, student['id'], 'Demo')
        self.end(s)
