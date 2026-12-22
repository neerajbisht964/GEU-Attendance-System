# GEU

A clean Python desktop application for a college face-attendance demonstration.

## Start here

Use Python 3.11 or 3.12 (64-bit). Open a terminal in this folder.

```bash
python -m venv .venv
```

Windows:

```bat
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py --demo
```

macOS / Linux:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py --demo
```

For real enrolment, run `python app.py` without `--demo`. Windows batch launchers
also work once Python and the dependencies are available in your active environment.
Tkinter is included with standard python.org Windows installers. Some Linux
installations require the operating system's `python3-tk` package. Use a desktop
session, not a headless terminal, for the interface.

## Presentation workflow (3–5 minutes)

1. Launch demo mode. Explain the overview: 8 fictional students, 6 present in the sample session.
2. Open Student directory to show the registration form and sample-count column.
3. Open Take attendance. Start a new session, select a student and click Demo mark.
4. Mark the same student again to demonstrate duplicate prevention.
5. End the session. Open Session reports and export CSV. Demo records retain the `Demo` label.
6. Open Project guide to explain detection, training, recognition and limitations.

Demo mode uses `demo_data/`. Real mode uses `data/`. Demo marking is simulated;
it does not run face recognition or generate a fake recognition accuracy score.

## Real camera workflow

1. Get the participating student's agreement to store face samples locally.
2. Register roll number, name and class in Student directory.
3. Select the student and click Capture face. Keep one face visible in good lighting.
4. Capture 30 samples while making small pose changes. At least 15 per enrolled
   face are required for training. Blurry crops are skipped. Finish capture.
5. Repeat for other students, then click Train model. Training runs off the UI thread.
6. Open Take attendance, select the matching class and subject, and Start session.
7. An eligible match below distance 60 over five consecutive frames records one entry.
8. End session, review the report and export CSV. Manual overrides require a reason.

Changing samples invalidates the saved model until training runs again. A failed or
interrupted session retains pending records; only a completed session marks unrecorded
students absent. Sessions snapshot their roster so later registrations do not change
historical attendance. All writes happen locally; CSV export includes the session ID,
subject, class, time, method and any manual reason.

## Libraries

| Component | Library | Purpose |
|---|---|---|
| Desktop UI | Tkinter / ttk | Native Python widgets, tables and dialogs |
| Camera and recognition | opencv-contrib-python | Haar detection and LBPH recognition |
| Numeric arrays | NumPy | Training image labels and array handling |
| Image display | Pillow | Camera frames in Tkinter |
| Export | pandas | CSV attendance reports |
| Persistence | Python json / pathlib | Local records, portable paths |

These are the reference desktop project's core libraries. Only the contrib OpenCV
package is installed because it includes `cv2.face`; installing both OpenCV packages
can cause conflicts. Unused original dependencies such as speech synthesis and Excel
engines are not required for this implementation.

## Project structure

- `app.py`: Tkinter views, camera lifecycle, session controls and background training.
- `core.py`: validation, roster, session persistence and CSV export.
- `vision.py`: face detection, sample storage, training and LBPH prediction.
- `tests/test_core.py`: persistence, deduplication, reporting and model pipeline checks.
- `previews/`: actual application screenshots for design approval.
- `REVIEW.md`: verification notes and next approval step.
- `ATTRIBUTION.md`: source reference and implementation provenance.

## Explain it in your viva

Haar cascade detection locates a face region. We convert the image to greyscale,
resize it to 160×160 and equalise its histogram. Local Binary Patterns Histograms
(LBPH) describe texture patterns and compare the current face with enrolled samples.
The returned distance is lower for closer matches; it is not a confidence percentage.
The application adds a five-frame stability gate and a class-roster check before
saving attendance. The backend enforces one entry per student per session.

The threshold of 60 and blur cutoff of 45 are prototype defaults, not validated
universal values. Measure false accepts and false rejects with held-out images of
consenting participants before tuning them. Include people who are not enrolled.
There is no measured recognition accuracy claim in this submission.

## Limits and troubleshooting

- This is a single-operator academic prototype, without authentication or encrypted storage.
- It has no liveness detection. A photograph may spoof it; do not use it as a security system.
- Recognition varies with lighting, camera quality, pose, occlusion and sample quality.
- If the camera is unavailable, close other camera apps, allow camera access and try index 1 or 2.
- If `cv2.face` is missing, remove `opencv-python` and headless OpenCV packages, then reinstall `opencv-contrib-python` in a fresh virtual environment.
- Run only one instance per data folder. Concurrent writers are not supported.
- Camera reads and inference run on Tkinter ticks; very slow camera drivers may reduce responsiveness.
- Close the app before removing local data. For a complete reset, delete the appropriate
  `data/` or `demo_data/` folder. Remove exported CSV files separately if no longer needed.
- Real face samples and trained models should never be committed or submitted publicly.

## Tests

```bash
python -m unittest discover -s tests -v
```

Synthetic-image pipeline checks do not measure real-world face recognition accuracy.

## Approved delivery and executable build

The approved source package includes `build_windows.bat` and `WINDOWS_BUILD.md`.
No Windows EXE is prebuilt in this ZIP. Run the build on Windows and test it before
presentation. Packaged builds save records under the user’s local application data
folder; see WINDOWS_BUILD.md for the exact paths.


## GPT-powered Intelligent Assistant

The browser UI includes a floating GEU AI assistant. It can answer questions using a small live summary calculated by the existing Flask backend. It does not access or send face images or face samples to the AI provider, and it cannot mark attendance. The API key stays on the server.

1. Install the updated dependencies: `pip install -r requirements.txt`
2. Create an API key in your OpenAI platform account and ensure your account can access the selected model.
3. In the same Terminal window, set the key: `export OPENAI_API_KEY="your_api_key_here"`
4. Optional: choose the model name supported by your API account: `export OPENAI_MODEL="gpt-6-astra"`
5. Start/restart the app: `python3 webapp.py`, then open `http://127.0.0.1:5000`.

If your API account does not provide access to `gpt-6-astra`, set `OPENAI_MODEL` to a model available to your account. API usage may incur charges. Never put the API key in HTML, JavaScript, or a public repository. The existing OpenCV face recognition, local JSON storage, and CSV reports remain in the project.
