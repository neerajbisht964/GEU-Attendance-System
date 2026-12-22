# GEU Web

A browser-based HTML/CSS/JavaScript frontend with a Flask/Python backend. The original `core.py` and `vision.py` logic are retained for roster persistence, session tracking, CSV reports, face sample capture, and LBPH face recognition.

## Run on macOS

1. Unzip this folder and open Terminal in the `GEU` directory.
2. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install packages:

   ```bash
   pip install -r requirements.txt
   ```
4. Start the website:

   ```bash
   python3 webapp.py
   ```
5. Open **http://127.0.0.1:5000** in your browser and allow camera access when asked.

## Features

- Overview dashboard and roster statistics
- Student registration with unique roll-number validation
- Class-based attendance sessions
- Manual attendance marking and CSV reports
- Browser camera via `getUserMedia`
- Face sample capture, model training and recognition with the existing OpenCV LBPH implementation
- Local JSON/model/sample persistence in `data/`

## Important compatibility notes

- The original desktop UI (`app.py`) is still included; run `python3 app.py` to use it.
- The web UI uses `webapp.py`; the browser frontend is in `templates/` and `static/`.
- Browser camera access is supported on `localhost`/`127.0.0.1` or HTTPS and requires permission.
- Face recognition needs at least 15 samples per student, captured with adequate lighting. Model training uses OpenCV's `opencv-contrib-python` package.
- Existing attendance logic and the data schema in `core.py` are reused, but the browser UI is a new frontend. The desktop Tkinter window and browser UI cannot be the same interface; both use the same Python persistence code when pointed at the same data directory.
- Local storage is not a production multi-user deployment. Do not expose this development server publicly without authentication, HTTPS, access controls, and a privacy review. Obtain consent before collecting face samples.


## GPT-powered Intelligent Assistant

The browser UI includes a floating GEU AI assistant. It can answer questions using a small live summary calculated by the existing Flask backend. It does not access or send face images or face samples to the AI provider, and it cannot mark attendance. The API key stays on the server.

1. Install the updated dependencies: `pip install -r requirements.txt`
2. Create an API key in your OpenAI platform account and ensure your account can access the selected model.
3. In the same Terminal window, set the key: `export OPENAI_API_KEY="your_api_key_here"`
4. Optional: choose the model name supported by your API account: `export OPENAI_MODEL="gpt-6-astra"`
5. Start/restart the app: `python3 webapp.py`, then open `http://127.0.0.1:5000`.

If your API account does not provide access to `gpt-6-astra`, set `OPENAI_MODEL` to a model available to your account. API usage may incur charges. Never put the API key in HTML, JavaScript, or a public repository. The existing OpenCV face recognition, local JSON storage, and CSV reports remain in the project.
