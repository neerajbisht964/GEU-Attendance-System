"""AttendIQ: a Tkinter desktop attendance application. Run with --demo for review."""
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import time
from PIL import Image, ImageTk
import cv2
from core import Store
from vision import Vision

BG = '#F3F5F9'; WHITE = '#FFFFFF'; INK = '#17243B'; MUTED = '#728099'
NAVY = '#12233D'; BLUE = '#4169E1'; GREEN = '#087F71'; LINE = '#E5EAF2'
FONT = 'DejaVu Sans'


class App(tk.Tk):
    def __init__(self, demo=False, data_dir=None):
        super().__init__()
        self.title('AttendIQ | Campus attendance')
        self.geometry('1280x820'); self.minsize(1120, 760); self.configure(bg=BG)
        self.demo = demo
        # Frozen builds must never write into PyInstaller's temporary bundle.
        if getattr(sys, 'frozen', False):
            base = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'AttendIQ'
        else:
            base = Path(__file__).resolve().parent
        root = Path(data_dir) if data_dir else base / ('demo_data' if demo else 'data')
        self.store = Store(root); self.vision = Vision(root)
        if demo: self.store.seed_demo()
        self.cap = None; self.active = None; self.mode = None; self.job = None
        self.training = False; self.events = queue.Queue(); self.last_capture = 0; self.streak = (None, 0)
        self.status = tk.StringVar(value='Ready • All records stay on this computer')
        self.subject = tk.StringVar(value='Python Programming'); self.course = tk.StringVar()
        self.camera_index = tk.StringVar(value='0')
        self.configure_styles(); self.shell(); self.navigate('Overview')
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(100, self.poll)

    def configure_styles(self):
        st = ttk.Style(self); st.theme_use('clam')
        st.configure('Treeview', background=WHITE, fieldbackground=WHITE, foreground=INK,
                     rowheight=44, borderwidth=0, font=(FONT, 10))
        st.configure('Treeview.Heading', background='#F5F7FB', foreground=MUTED,
                     font=(FONT, 9, 'bold'), padding=(12, 12), borderwidth=0)
        st.map('Treeview', background=[('selected', '#E6EDFF')], foreground=[('selected', INK)])
        st.configure('TCombobox', padding=8, font=(FONT, 10))

    def label(self, parent, text, size=11, color=INK, bold=False, **kw):
        return tk.Label(parent, text=text, font=(FONT, size, 'bold' if bold else 'normal'),
                        bg=parent.cget('bg'), fg=color, **kw)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, bg=BLUE if primary else '#EDF1F8',
                         fg=WHITE if primary else INK, activebackground='#3155BE' if primary else LINE,
                         activeforeground=WHITE if primary else INK, relief='flat', bd=0, highlightthickness=0,
                         padx=18, pady=11, cursor='hand2', font=(FONT, 10, 'bold'))

    def shell(self):
        side = tk.Frame(self, bg=NAVY, width=216); side.pack(side='left', fill='y'); side.pack_propagate(False)
        brand = tk.Frame(side, bg=NAVY); brand.pack(fill='x', padx=22, pady=(27, 22))
        self.label(brand, 'a /', 24, '#85A6FF', True).pack(anchor='w')
        self.label(brand, 'AttendIQ', 22, WHITE, True).pack(anchor='w', pady=(3, 4))
        self.label(brand, 'Campus attendance', 9, '#94A4BD').pack(anchor='w')
        tk.Frame(side, bg='#2A3B55', height=1).pack(fill='x', padx=22, pady=(0, 10))
        self.nav = {}; self.nav_indicators = {}
        groups = [('WORKSPACE', [('Overview', 'Dashboard')]),
                  ('ATTENDANCE', [('Students', 'Student directory'), ('Live attendance', 'Take attendance'), ('Reports', 'Session reports')]),
                  ('RESOURCES', [('Project guide', 'Project guide')])]
        for group, pages in groups:
            self.label(side, group, 8, '#8194B0', True).pack(anchor='w', padx=26, pady=(19, 8))
            for name, title in pages:
                item = tk.Frame(side, bg=NAVY); item.pack(fill='x', padx=12, pady=2)
                indicator = tk.Frame(item, bg=NAVY, width=3); indicator.pack(side='left', fill='y')
                b = tk.Button(item, text=title, anchor='w', padx=16, pady=12,
                              bg=NAVY, fg='#AEBED5', bd=0, relief='flat', cursor='hand2',
                              highlightthickness=0, activebackground='#243C60', activeforeground=WHITE,
                              font=(FONT, 10), command=lambda n=name: self.navigate(n))
                b.pack(fill='x'); self.nav[name] = b; self.nav_indicators[name] = indicator
        foot = tk.Frame(side, bg='#1C3150'); foot.pack(side='bottom', fill='x', padx=18, pady=22)
        self.label(foot, 'PRESENTATION MODE' if self.demo else 'CAMPUS WORKSPACE', 8, '#AFC4E6', True).pack(anchor='w', padx=13, pady=(13, 7))
        self.label(foot, 'Fictional student records' if self.demo else 'Records stored locally', 9, WHITE).pack(anchor='w', padx=13)
        self.label(foot, 'AttendIQ  /  1.0', 8, '#94A4BD').pack(anchor='w', padx=13, pady=(7, 13))
        right = tk.Frame(self, bg=BG); right.pack(side='left', fill='both', expand=True)
        top = tk.Frame(right, bg=WHITE, height=78); top.pack(fill='x'); top.pack_propagate(False)
        context = tk.Frame(top, bg=WHITE); context.pack(side='left', padx=30, pady=16)
        self.label(context, 'BCA DEPARTMENT', 8, MUTED, True).pack(anchor='w')
        self.breadcrumb = tk.StringVar()
        tk.Label(context, textvariable=self.breadcrumb, bg=WHITE, fg=INK,
                 font=(FONT, 11, 'bold')).pack(anchor='w', pady=(5, 0))
        badge = tk.Label(top, text='DEMO WORKSPACE' if self.demo else 'LOCAL WORKSPACE',
                         bg='#EDF2FF' if self.demo else '#E7F5F0', fg=BLUE if self.demo else GREEN,
                         font=(FONT, 8, 'bold'), padx=12, pady=8)
        badge.pack(side='right', padx=(18, 30))
        self.header_date = tk.StringVar()
        tk.Label(top, textvariable=self.header_date, bg=WHITE, fg=MUTED, font=(FONT, 9)).pack(side='right')
        tk.Frame(right, bg=LINE, height=1).pack(fill='x')
        bottom = tk.Frame(right, bg=WHITE, height=52); bottom.pack(side='bottom', fill='x'); bottom.pack_propagate(False)
        tk.Frame(bottom, bg=LINE, height=1).pack(side='top', fill='x')
        self.device_status = tk.StringVar(value='Camera off')
        self.device_label = tk.Label(bottom, textvariable=self.device_status, bg=WHITE, fg=MUTED,
                                     font=(FONT, 9), padx=22)
        self.device_label.pack(side='right')
        self.label(bottom, '●', 10, GREEN).pack(side='left', padx=(28, 9))
        self.footer_message = tk.Label(bottom, textvariable=self.status, bg=WHITE, fg=MUTED,
                                      anchor='w', justify='left', font=(FONT, 9))
        self.footer_message.pack(side='left', fill='x', expand=True)
        self.footer_message.bind('<Configure>', lambda e: self.footer_message.configure(wraplength=max(150, e.width-12)))
        self.content = tk.Frame(right, bg=BG); self.content.pack(fill='both', expand=True, padx=30, pady=20)
        self.update_chrome()

    def update_chrome(self):
        self.header_date.set(datetime.now().strftime('%a, %d %b %Y'))
        text = 'Training model' if self.training else ('Camera on' if self.cap is not None else 'Camera off')
        if self.demo: text = 'Simulation only'
        self.device_status.set(text)
        self.device_label.configure(fg=GREEN if self.cap is not None else MUTED)

    def navigate(self, page):
        if self.training:
            messagebox.showinfo('Training', 'Please wait for model training to finish.'); return
        if self.cap is not None or self.active:
            if not messagebox.askyesno('Finish session?', 'Stop the camera and finish the current session before leaving?'):
                return
            self.stop()
        for child in self.content.winfo_children(): child.destroy()
        for name, b in self.nav.items(): b.configure(bg='#263F63' if name == page else NAVY, fg=WHITE if name == page else '#AEBED5')
        for name, marker in self.nav_indicators.items(): marker.configure(bg='#89A8FF' if name == page else NAVY)
        groups = {'Overview': 'Workspace', 'Students': 'Attendance', 'Live attendance': 'Attendance', 'Reports': 'Attendance', 'Project guide': 'Resources'}
        self.breadcrumb.set(f'{groups[page]}  /  {self.nav[page].cget("text")}')
        self.page = page
        {'Overview': self.overview, 'Students': self.students, 'Live attendance': self.live,
         'Reports': self.reports, 'Project guide': self.guide}[page]()

    def heading(self, eyebrow, title, description):
        self.label(self.content, eyebrow, 9, BLUE, True).pack(anchor='w')
        self.label(self.content, title, 26, INK, True).pack(anchor='w', pady=(7, 5))
        self.label(self.content, description, 10, MUTED).pack(anchor='w', pady=(0, 23))

    def card(self, parent):
        return tk.Frame(parent, bg=WHITE, highlightbackground=LINE, highlightthickness=1)

    def table(self, parent, columns, rows, height=6):
        wrap = tk.Frame(parent, bg=WHITE); wrap.pack(fill='both', expand=True, padx=18, pady=(8, 18))
        tree = ttk.Treeview(wrap, columns=columns, show='headings', height=height, selectmode='browse')
        for col in columns:
            tree.heading(col, text=col.upper()); tree.column(col, width=110, minwidth=65, anchor='w')
        if 'Name' in columns: tree.column('Name', width=190)
        scroll = ttk.Scrollbar(wrap, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scroll.set); scroll.pack(side='right', fill='y'); tree.pack(fill='both', expand=True)
        for row in rows: tree.insert('', 'end', values=row)
        return tree

    def overview(self):
        self.heading('YOUR CLASSROOM, AT A GLANCE', 'Good to see you.', 'A clear view of your roster, attendance sessions and recognition setup.')
        stats = tk.Frame(self.content, bg=BG); stats.pack(fill='x')
        sessions = self.store.data['sessions']; latest = sessions[-1] if sessions else None
        total = len(self.store.data['students']); present = len(latest['marks']) if latest else 0
        rate = f"{round(present / len(latest['roster']) * 100)}%" if latest else '—'
        for i, (title, value, sub) in enumerate([('REGISTERED STUDENTS', total, 'Across your class roster'),
                ('LATEST SESSION', present, 'Students marked present'), ('ATTENDANCE RATE', rate, 'Latest session coverage')]):
            stats.columnconfigure(i, weight=1)
            c = self.card(stats); c.grid(row=0, column=i, sticky='nsew', padx=(0 if i==0 else 14, 0))
            self.label(c, title, 9, MUTED, True).pack(anchor='w', padx=20, pady=(19, 9))
            self.label(c, str(value), 32, INK, True).pack(anchor='w', padx=20)
            self.label(c, sub, 9, MUTED).pack(anchor='w', padx=20, pady=(5, 19))
        banner = tk.Frame(self.content, bg=NAVY); banner.pack(fill='x', pady=20)
        left = tk.Frame(banner, bg=NAVY); left.pack(side='left', padx=24, pady=22)
        self.label(left, 'Less roll call. More classroom.', 18, WHITE, True).pack(anchor='w')
        self.label(left, 'Start a session and record attendance with your webcam.', 10, '#B3C3DB').pack(anchor='w', pady=(8, 0))
        self.button(banner, 'Start attendance  →', lambda: self.navigate('Live attendance'), True).pack(side='right', padx=24)
        c = self.card(self.content); c.pack(fill='both', expand=True)
        row = tk.Frame(c, bg=WHITE); row.pack(fill='x', padx=20, pady=(18, 6))
        self.label(row, 'Latest session', 14, INK, True).pack(side='left')
        self.label(row, latest['subject'] if latest else 'No sessions yet', 10, MUTED).pack(side='right')
        rows = [(r['Roll'], r['Name'], r['Status'], r['Time'] or '—', r['Method'] or '—') for r in self.store.rows(latest)] if latest else []
        self.table(c, ['Roll', 'Name', 'Status', 'Time', 'Method'], rows, 4)

    def field(self, parent, title, var):
        self.label(parent, title, 9, MUTED, True).pack(anchor='w', pady=(13, 6))
        e = tk.Entry(parent, textvariable=var, font=(FONT, 11), bg='#F5F7FB', fg=INK,
                     relief='flat', highlightbackground=LINE, highlightthickness=1)
        e.pack(fill='x', ipady=10); return e

    def students(self):
        self.heading('BUILD YOUR ROSTER', 'Students & enrolment', 'Register a student, capture clear face samples, then train the recognition model.')
        body = tk.Frame(self.content, bg=BG); body.pack(fill='both', expand=True)
        form = self.card(body); form.pack(side='left', fill='y', padx=(0, 18))
        inner = tk.Frame(form, bg=WHITE); inner.pack(fill='both', padx=20, pady=18)
        self.label(inner, 'New student', 15, INK, True).pack(anchor='w')
        self.roll = tk.StringVar(); self.name = tk.StringVar(); self.new_course = tk.StringVar(value='BCA • Semester 3')
        for label, var in [('ROLL NUMBER', self.roll), ('FULL NAME', self.name), ('CLASS / SEMESTER', self.new_course)]: self.field(inner, label, var)
        self.consent = tk.BooleanVar()
        tk.Checkbutton(inner, text='Student agrees to local\nface-sample storage', variable=self.consent, bg=WHITE,
                       fg=MUTED, font=(FONT, 9), justify='left', activebackground=WHITE).pack(anchor='w', pady=15)
        self.button(inner, 'Register student', self.register, True).pack(fill='x')
        self.label(inner, 'Next: select the student and\ncapture at least 15 face samples.\n30 samples are recommended.', 9, MUTED, justify='left').pack(anchor='w', pady=20)
        right = self.card(body); right.pack(side='left', fill='both', expand=True)
        self.label(right, 'Student directory', 14, INK, True).pack(anchor='w', padx=20, pady=(18, 6))
        self.student_tree = self.table(right, ['Roll', 'Name', 'Samples'], [], 6); self.refresh_students()
        actions = tk.Frame(right, bg=WHITE); actions.pack(fill='x', padx=18, pady=(0, 18))
        self.button(actions, 'Capture face', self.capture_student, True).pack(side='left')
        self.button(actions, 'Train model', self.train).pack(side='left', padx=10)

    def refresh_students(self):
        self.student_tree.delete(*self.student_tree.get_children())
        for s in self.store.data['students']:
            self.student_tree.insert('', 'end', iid=str(s['id']), values=(s['roll'], s['name'], self.vision.count(s['id'])))

    def register(self):
        if not self.consent.get():
            messagebox.showerror('Consent needed', 'Confirm the student agrees to local sample storage.'); return
        try:
            self.store.add_student(self.roll.get(), self.name.get(), self.new_course.get())
            self.roll.set(''); self.name.set(''); self.consent.set(False); self.refresh_students()
            self.status.set('Student registered. Select their row to capture face samples.')
        except ValueError as e: messagebox.showerror('Check details', str(e))

    def capture_student(self):
        if self.training or self.cap is not None:
            messagebox.showinfo('Please wait', 'Finish training or the current capture first.'); return
        selected = self.student_tree.selection()
        if not selected: messagebox.showinfo('Choose a student', 'Select a student in the directory first.'); return
        if self.demo: messagebox.showinfo('Demo workspace', 'Use normal mode to enrol real faces. Demo uses fictional records.'); return
        self.capture_id = int(selected[0]); self.mode = 'capture'
        self.camera_window = tk.Toplevel(self); self.camera_window.title('Capture face samples'); self.camera_window.geometry('720x620')
        self.camera_window.configure(bg=WHITE)
        self.label(self.camera_window, 'One face · Good light · Look slightly left and right', 12, INK, True).pack(pady=18)
        self.video = tk.Label(self.camera_window, bg=NAVY); self.video.pack(fill='both', expand=True, padx=20)
        self.camera_hint = tk.StringVar(value='Opening camera…')
        tk.Label(self.camera_window, textvariable=self.camera_hint, bg=WHITE, font=(FONT, 11)).pack(pady=12)
        self.button(self.camera_window, 'Finish capture', self.finish_capture).pack(pady=12)
        self.camera_window.protocol('WM_DELETE_WINDOW', self.finish_capture)
        if not self.open_camera(): self.finish_capture()

    def finish_capture(self):
        self.release_camera()
        if hasattr(self, 'camera_window') and self.camera_window.winfo_exists(): self.camera_window.destroy()
        self.mode = None
        if self.page == 'Students': self.refresh_students()

    def train(self):
        if self.cap is not None:
            messagebox.showinfo('Finish capture', 'Finish the current camera capture before training.'); return
        if self.demo: messagebox.showinfo('Demo workspace', 'Demo has no real face samples. Train in normal mode after enrolment.'); return
        if self.training: return
        self.training = True; self.status.set('Training LBPH model… Please wait.')
        def worker():
            try: self.events.put(('trained', self.vision.train()))
            except Exception as e: self.events.put(('error', str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        self.update_chrome()
        try:
            kind, result = self.events.get_nowait(); self.training = False
            if kind == 'trained': self.status.set(f'Model trained successfully on {result} samples. Ready for attendance.')
            else: self.status.set('Training could not finish.'); messagebox.showerror('Training', result)
        except queue.Empty: pass
        self.after(100, self.poll)

    def live(self):
        self.heading('RECOGNISE. RECORD. TEACH.', 'Live attendance', 'Choose a class and subject. Each student is recorded only once per session.')
        controls = self.card(self.content); controls.pack(fill='x', pady=(0, 18))
        self.session_controls = []
        for title, var, values in [('CLASS', self.course, sorted({s['course'] for s in self.store.data['students']})),
                                    ('SUBJECT', self.subject, None), ('CAMERA', self.camera_index, ['0', '1', '2'])]:
            f = tk.Frame(controls, bg=WHITE); f.pack(side='left', padx=14, pady=13)
            self.label(f, title, 8, MUTED, True).pack(anchor='w', pady=(0, 5))
            if values is not None:
                if values and var.get() not in values: var.set(values[0])
                w = ttk.Combobox(f, textvariable=var, values=values, state='readonly', width=23 if title=='CLASS' else 5)
            else: w = tk.Entry(f, textvariable=var, font=(FONT, 11), width=22, relief='flat', bg=BG)
            w.pack(ipady=6 if values is None else 0); self.session_controls.append(w)
        self.start_btn = self.button(controls, 'Start session', self.start, True); self.start_btn.pack(side='right', padx=16)
        body = tk.Frame(self.content, bg=BG); body.pack(fill='both', expand=True)
        cam = tk.Frame(body, bg=NAVY); cam.pack(side='left', fill='both', expand=True, padx=(0, 18))
        self.label(cam, 'CAMERA PREVIEW', 9, '#AFC0D9', True).pack(anchor='w', padx=20, pady=18)
        self.video = tk.Label(cam, bg=NAVY, fg='#AEC0DB', text='◎\n\nCamera is ready when you are', font=(FONT, 17)); self.video.pack(fill='both', expand=True)
        self.camera_hint = tk.StringVar(value='DEMO MODE • No real face recognition' if self.demo else 'Waiting for session • Camera off')
        tk.Label(cam, textvariable=self.camera_hint, bg=NAVY, fg='#9FB5D3', font=(FONT, 9), wraplength=480).pack(pady=22)
        panel = self.card(body); panel.pack(side='left', fill='both', expand=True)
        self.live_count = tk.StringVar(value='Session roster')
        tk.Label(panel, textvariable=self.live_count, bg=WHITE, fg=INK, font=(FONT, 14, 'bold')).pack(anchor='w', padx=20, pady=18)
        self.live_tree = self.table(panel, ['Name', 'Status'], [], 5)
        action = tk.Frame(panel, bg=WHITE); action.pack(fill='x', padx=18, pady=(0, 15))
        self.button(action, 'Demo mark' if self.demo else 'Manual entry', self.manual).pack(side='left')
        self.button(action, 'End session', self.stop).pack(side='right')

    def start(self):
        if self.active: return
        try:
            if not self.demo: self.vision.load()
            # Validate before opening camera or writing a session.
            if not self.subject.get().strip() or not any(s['course']==self.course.get() for s in self.store.data['students']):
                raise ValueError('Select a registered class and enter a subject.')
            if not self.demo:
                self.mode = 'attendance'
                if not self.open_camera(): return
            self.active = self.store.session(self.subject.get(), self.course.get())
            self.streak = (None, 0)
            self.start_btn.configure(state='disabled')
            for w in self.session_controls: w.configure(state='disabled')
            self.refresh_live()
            self.camera_hint.set('Demo session active • Select a student, then Demo mark' if self.demo else 'Session active • Position one face inside the camera')
        except (ValueError, cv2.error) as e: self.release_camera(); messagebox.showerror('Cannot start', str(e))

    def refresh_live(self):
        if not self.active: return
        selected = self.live_tree.selection()
        self.live_tree.delete(*self.live_tree.get_children())
        for s in self.active['roster']:
            self.live_tree.insert('', 'end', iid=str(s['id']), values=(s['name'], 'Present' if str(s['id']) in self.active['marks'] else 'Pending'))
        if selected and self.live_tree.exists(selected[0]): self.live_tree.selection_set(selected[0])
        self.live_count.set(f"{len(self.active['marks'])} / {len(self.active['roster'])} present")

    def manual(self):
        if not self.active: messagebox.showinfo('No active session', 'Start a session first.'); return
        selected = self.live_tree.selection()
        if not selected: messagebox.showinfo('Choose a student', 'Select a student in the session roster.'); return
        note = 'Simulated presentation entry' if self.demo else simpledialog.askstring('Manual attendance', 'Reason for the manual entry:', parent=self)
        if note:
            try:
                added = self.store.mark(self.active, int(selected[0]), 'Demo' if self.demo else 'Manual', note)
                self.refresh_live(); self.status.set('Attendance recorded.' if added else 'Already marked present in this session.')
            except ValueError as e: messagebox.showerror('Manual entry', str(e))

    def open_camera(self):
        self.cap = cv2.VideoCapture(int(self.camera_index.get()))
        if not self.cap.isOpened():
            self.release_camera(); messagebox.showerror('Camera unavailable', 'Connect a webcam and allow camera access. Try another camera index.'); return False
        self.job = self.after(80, self.tick); return True

    def tick(self):
        self.job = None
        if self.cap is None: return
        ok, frame = self.cap.read()
        if not ok:
            self.camera_hint.set('Camera disconnected. Finish the session and reconnect.'); self.release_camera(); return
        try:
            gray, boxes = self.vision.faces(frame)
            if len(boxes) != 1:
                self.streak = (None, 0); self.camera_hint.set('Show exactly one face in the frame.')
            for x,y,w,h in boxes:
                crop = gray[y:y+h, x:x+w]; caption = 'One person at a time'; color = (180,180,180)
                if len(boxes) == 1 and self.mode == 'capture':
                    count = self.vision.count(self.capture_id)
                    if count < 30 and time.monotonic()-self.last_capture > .3:
                        saved = self.vision.capture(self.capture_id, crop); self.last_capture = time.monotonic()
                        count = self.vision.count(self.capture_id)
                        self.camera_hint.set(f'{count}/30 samples saved' if saved else 'Hold still in good light: image too blurry.')
                    caption = f'Samples: {count}/30'; color = (170,220,80)
                    if count >= 30:
                        self.camera_hint.set('30 samples captured. Finish capture, then train the model.')
                elif len(boxes) == 1 and self.active:
                    sid, distance = self.vision.predict(crop)
                    student = next((s for s in self.active['roster'] if s['id']==sid), None)
                    if student:
                        self.streak = (sid, self.streak[1]+1 if self.streak[0]==sid else 1)
                        caption = student['name']; color = (160,220,70)
                        self.camera_hint.set(f'Match: {caption} • Distance {distance:.1f} • Hold steady')
                        if self.streak[1] >= 5 and self.store.mark(self.active, sid):
                            self.refresh_live(); self.status.set(f"Attendance recorded for {caption}.")
                    else:
                        self.streak = (None, 0); caption = 'Unknown / not in class'; color = (70,120,230)
                        self.camera_hint.set('No accepted match. Adjust lighting or use a reviewed manual entry.')
                cv2.rectangle(frame, (x,y), (x+w,y+h), color, 2)
                cv2.putText(frame, caption, (x,max(20,y-10)), cv2.FONT_HERSHEY_SIMPLEX, .55, color, 2)
            rgb = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            rgb.thumbnail((max(320, self.video.winfo_width()), max(240, self.video.winfo_height())))
            self.photo = ImageTk.PhotoImage(rgb); self.video.configure(image=self.photo, text='')
        except Exception as e:
            self.release_camera(); messagebox.showerror('Camera processing', str(e)); return
        self.job = self.after(70, self.tick)

    def release_camera(self):
        if self.job: self.after_cancel(self.job); self.job = None
        if self.cap is not None: self.cap.release(); self.cap = None

    def stop(self):
        self.release_camera(); self.mode = None
        if self.active:
            self.store.end(self.active); self.active = None; self.status.set('Session saved. Open Reports to review or export CSV.')
        if self.page == 'Live attendance':
            self.start_btn.configure(state='normal')
            for i,w in enumerate(self.session_controls): w.configure(state='normal' if i==1 else 'readonly')
            self.camera_hint.set('Session ended • Camera off'); self.video.configure(image='', text='◎\n\nSession complete')

    def reports(self):
        self.heading('FROM ATTENDANCE TO INSIGHT', 'Session reports', 'Review complete class records and export a spreadsheet-ready CSV.')
        card = self.card(self.content); card.pack(fill='both', expand=True)
        top = tk.Frame(card, bg=WHITE); top.pack(fill='x', padx=20, pady=18)
        self.report_sessions = list(reversed(self.store.data['sessions']))
        options = [f"{s['started'].replace('T','  ')}  |  {s['subject']}  |  {s['id'][-6:]}" for s in self.report_sessions]
        self.report_choice = ttk.Combobox(top, values=options, state='readonly', width=62); self.report_choice.pack(side='left')
        self.button(top, 'Export CSV  ↓', self.export_report, True).pack(side='right')
        self.report_summary = tk.StringVar(value='No sessions recorded yet.')
        tk.Label(card, textvariable=self.report_summary, bg=WHITE, fg=MUTED, font=(FONT, 10)).pack(anchor='w', padx=20, pady=10)
        self.report_tree = self.table(card, ['Roll', 'Name', 'Status', 'Time', 'Method'], [], 9)
        self.report_choice.bind('<<ComboboxSelected>>', lambda _: self.load_report())
        if options: self.report_choice.current(0); self.load_report()

    def load_report(self):
        s = self.report_sessions[self.report_choice.current()]
        self.report_tree.delete(*self.report_tree.get_children())
        for r in self.store.rows(s): self.report_tree.insert('', 'end', values=[r[k] or '—' for k in ['Roll','Name','Status','Time','Method']])
        state = 'Completed' if s['ended'] else 'Interrupted / incomplete'
        self.report_summary.set(f"{s['course']}   •   {len(s['marks'])} / {len(s['roster'])} present   •   {state}")

    def export_report(self):
        index = self.report_choice.current()
        if index < 0: return
        s = self.report_sessions[index]
        path = filedialog.asksaveasfilename(defaultextension='.csv', initialfile=f"attendance-{s['id']}.csv", filetypes=[('CSV spreadsheet', '*.csv')])
        if path:
            try: self.store.export(s, path); self.status.set(f'CSV exported: {Path(path).name}')
            except OSError as e: messagebox.showerror('Export failed', str(e))

    def guide(self):
        self.heading('BUILT TO BE EXPLAINED', 'Project guide', 'A familiar Python stack, a transparent workflow and a practical classroom demonstration.')
        c = self.card(self.content); c.pack(fill='both', expand=True)
        sections = [
            ('01  Enrol', 'Add roll number, name and class. Capture 30 clear samples with student consent.'),
            ('02  Train', 'Haar cascade detects the face. LBPH learns local texture patterns from greyscale samples.'),
            ('03  Recognise', 'Accept a match below the distance threshold over five consecutive frames.'),
            ('04  Record', 'Save one entry per student per session. Keep manual entries and demo entries labelled.'),
            ('05  Review', 'Review present / absent records and export CSV using pandas.'),
            ('Know the limits', 'Lighting and pose affect results. No liveness detection: photos may spoof this prototype.\nLBPH distance is not an accuracy percentage. Test with consenting students before use.'),
            ('Stack & reference', 'Python • Tkinter • OpenCV contrib • NumPy • Pillow • pandas\nIndependently written redesign inspired by Patelrahul4884’s attendance repository.')]
        for title, desc in sections:
            self.label(c, title, 12, BLUE, True).pack(anchor='w', padx=24, pady=(15, 4))
            self.label(c, desc, 10, MUTED, justify='left', wraplength=850).pack(anchor='w', padx=24)

    def close(self):
        if self.training:
            messagebox.showinfo('Training', 'Wait for training to finish before closing.'); return
        self.stop(); self.destroy()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='AttendIQ campus attendance')
    parser.add_argument('--demo', action='store_true', help='Use isolated fictional demonstration records')
    parser.add_argument('--data-dir', help='Override local data folder')
    args = parser.parse_args()
    App(args.demo, args.data_dir).mainloop()
