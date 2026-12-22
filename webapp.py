from flask import Flask, jsonify, request, render_template, send_file
from pathlib import Path
from datetime import datetime
import os, base64, io, csv
import cv2
import numpy as np
from core import Store
from vision import Vision

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ATTENDIQ_DATA", BASE / "data"))
app = Flask(__name__, static_folder="static", template_folder="templates")
store = Store(DATA)
vision = Vision(DATA)
active_session_id = next((s["id"] for s in reversed(store.data["sessions"]) if not s.get("ended")), None)
demo_mode = False

def get_session(sid=None):
    target = sid or active_session_id
    return next((s for s in store.data["sessions"] if s["id"] == target), None)

def decode_frame():
    payload = request.json.get("image", "") if request.is_json else ""
    if "," in payload: payload = payload.split(",", 1)[1]
    raw = base64.b64decode(payload)
    arr = np.frombuffer(raw, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None: raise ValueError("Could not read the camera frame.")
    return frame

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/state")
def state():
    latest = store.data["sessions"][-1] if store.data["sessions"] else None
    total = len(store.data["students"])
    present = len(latest["marks"]) if latest else 0
    rate = round(present / len(latest["roster"]) * 100) if latest and latest["roster"] else None
    return jsonify({"students":store.data["students"], "sessions":store.data["sessions"],
        "latest":latest, "stats":{"total":total,"present":present,"rate":rate},
        "active":get_session(), "model_ready":vision.ready()})

@app.post("/api/students")
def add_student():
    d=request.get_json(force=True)
    try:
        s=store.add_student(d.get("roll",""),d.get("name",""),d.get("course",""))
        return jsonify(s),201
    except Exception as e: return jsonify(error=str(e)),400

@app.delete("/api/students/<int:sid>")
def delete_student(sid):
    student=next((s for s in store.data["students"] if s["id"]==sid),None)
    if not student: return jsonify(error="Student not found."),404
    if any(any(r["id"]==sid for r in ss["roster"]) for ss in store.data["sessions"]):
        return jsonify(error="This student is already included in saved sessions; deletion is blocked to preserve report history."),400
    store.data["students"].remove(student); store.save()
    return jsonify(ok=True)

@app.post("/api/session/start")
def start_session():
    global active_session_id
    d=request.get_json(force=True)
    try:
        s=store.session(d.get("subject",""),d.get("course",""))
        active_session_id=s["id"]
        return jsonify(s),201
    except Exception as e: return jsonify(error=str(e)),400

@app.post("/api/session/mark")
def mark():
    d=request.get_json(force=True); s=get_session(d.get("session_id"))
    if not s: return jsonify(error="No session found. Start a session first."),400
    try:
        changed=store.mark(s,int(d.get("student_id")),d.get("method","Manual"),d.get("note",""))
        return jsonify(ok=changed,session=s)
    except Exception as e: return jsonify(error=str(e)),400

@app.post("/api/session/end")
def end_session():
    global active_session_id
    s=get_session()
    if not s: return jsonify(error="There is no active session."),400
    store.end(s); active_session_id=None
    return jsonify(session=s)

@app.post("/api/vision/detect")
def detect():
    try:
        frame=decode_frame()
        gray, boxes=vision.faces(frame)
        faces=[{"x":int(x),"y":int(y),"w":int(w),"h":int(h)} for x,y,w,h in boxes]
        return jsonify(faces=faces)
    except Exception as e: return jsonify(error=str(e)),400

@app.post("/api/vision/capture/<int:sid>")
def capture(sid):
    try:
        frame=decode_frame(); gray, boxes=vision.faces(frame)
        if len(boxes)!=1: return jsonify(error="Keep exactly one face in view."),400
        x,y,w,h=boxes[0]
        if not vision.capture(sid,gray[y:y+h,x:x+w]): return jsonify(error="Image is blurry. Hold still and try again."),400
        return jsonify(ok=True,count=vision.count(sid))
    except Exception as e: return jsonify(error=str(e)),400

@app.get("/api/vision/counts")
def sample_counts():
    return jsonify(counts={str(s["id"]): vision.count(s["id"]) for s in store.data["students"]})

@app.post("/api/vision/train")
def train():
    try: return jsonify(samples=vision.train(),model_ready=True)
    except Exception as e: return jsonify(error=str(e)),400

@app.post("/api/vision/recognize")
def recognize():
    s=get_session()
    if not s: return jsonify(error="Start an attendance session first."),400
    try:
        if vision.model is None: vision.load()
        frame=decode_frame(); gray, boxes=vision.faces(frame)
        found=[]
        for x,y,w,h in boxes:
            sid, distance=vision.predict(gray[y:y+h,x:x+w])
            if sid is not None:
                student=next((x for x in s["roster"] if x["id"]==sid),None)
                if student:
                    try: changed=store.mark(s,sid,"Face")
                    except Exception: changed=False
                    found.append({"id":sid,"name":student["name"],"roll":student["roll"],"distance":round(distance,2),"marked":changed})
        return jsonify(found=found,faces=len(boxes))
    except Exception as e: return jsonify(error=str(e)),400

@app.get("/api/reports/<sid>")
def report(sid):
    s=get_session(sid)
    if not s: return jsonify(error="Session not found."),404
    return jsonify(session=s,rows=store.rows(s))

@app.get("/api/reports/<sid>/csv")
def export(sid):
    s=get_session(sid)
    if not s: return jsonify(error="Session not found."),404
    import pandas as pd
    rows=store.rows(s)
    safe=[{k:("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v) for k,v in r.items()} for r in rows]
    output=io.StringIO()
    pd.DataFrame(safe).to_csv(output,index=False,encoding="utf-8-sig",quoting=csv.QUOTE_ALL)
    from flask import Response
    return Response("\ufeff"+output.getvalue(),mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition":f'attachment; filename="attendiq-{sid}.csv"'})

@app.post("/api/demo")
def demo():
    global demo_mode
    demo_mode=True
    store.seed_demo()
    return jsonify(ok=True)


@app.get("/api/assistant/status")
def assistant_status():
    """Report configuration without exposing credentials."""
    return jsonify(available=bool(os.environ.get("OPENAI_API_KEY")), model=os.environ.get("OPENAI_MODEL", "gpt-6-astra"))


@app.post("/api/assistant")
def ai_assistant():
    """Answer attendance questions using a minimal live summary from the local store."""
    message = (request.get_json(silent=True) or {}).get("message", "")
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Enter a question first."), 400
    message = message.strip()[:1500]
    if not os.environ.get("OPENAI_API_KEY"):
        return jsonify(error="The AI assistant is not configured yet. Set OPENAI_API_KEY in your Terminal, then restart GEU."), 503

    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        students = store.data.get("students", [])
        sessions = store.data.get("sessions", [])
        latest = sessions[-1] if sessions else None
        latest_roster = latest.get("roster", []) if latest else []
        latest_marks = latest.get("marks", {}) if latest else {}
        present = len(latest_marks)
        absent = max(0, len(latest_roster) - present) if latest and latest.get("ended") else None
        summary = {
            "registered_students": len(students),
            "saved_sessions": len(sessions),
            "latest_session": ({
                "subject": latest.get("subject"),
                "course": latest.get("course"),
                "ended": bool(latest.get("ended")),
                "roster_count": len(latest_roster),
                "present_count": present,
                "absent_count": absent,
                "attendance_percent": round(present / len(latest_roster) * 100, 1) if latest_roster else None,
            } if latest else None),
            "classes": sorted({s.get("course", "") for s in students if s.get("course")}),
        }
        response = client.responses.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-6-astra"),
            instructions=(
                "You are GEU Attendance Assistant inside a college attendance system. "
                "Answer in clear, professional English. Use the supplied live summary for factual attendance answers. "
                "Never invent student records or attendance numbers. If the summary does not contain enough detail, "
                "say so and guide the teacher to Session Reports. Do not claim to change records or mark attendance. "
                "Do not request or expose face images, face samples, API keys, or unnecessary personal information. "
                "Keep answers concise and use bullets when useful."
            ),
            input="Live attendance summary (JSON):\n" + __import__("json").dumps(summary, ensure_ascii=False) + "\n\nTeacher question: " + message,
            max_output_tokens=450,
        )
        answer = (response.output_text or "I couldn't produce an answer. Please try again.").strip()
        return jsonify(answer=answer, model=os.environ.get("OPENAI_MODEL", "gpt-6-astra"))
    except Exception as e:
        # Return a safe, actionable error; do not expose request headers or credentials.
        return jsonify(error="The AI request failed. Check your API key, model access, internet connection, and server terminal for details."), 502

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=int(os.environ.get("PORT","5000")),debug=False)
