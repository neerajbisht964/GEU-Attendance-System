# Building the Windows application

This delivery contains Python source and a build script, not a prebuilt Windows EXE.
The source and demo were tested on Linux. Windows packaging and real webcam behavior
must be verified on the Windows computer used for the presentation.

## Build

1. Install 64-bit Python 3.11 or 3.12 from python.org, including Tcl/Tk and the Python launcher.
2. Extract the complete project ZIP to a writable folder. Do not run from inside the ZIP.
3. Double-click `build_windows.bat`. The first build needs internet access to download dependencies.
4. The script creates an isolated environment, installs requirements and PyInstaller,
   runs backend tests, and builds a windowed application with OpenCV's Haar cascade data.
5. On success, find `dist/AttendIQ/AttendIQ.exe`. Launch `Start_Demo.bat` in that folder
   for the fictional presentation workspace.
6. Keep the whole `dist/AttendIQ` folder together. The `_internal` folder is required.
   This is a folder-based build for easier testing, not a single-file executable.

## Verify before presenting

- Launch the demo, navigate all five pages, mark attendance, finish and export CSV.
- Close and reopen the application to verify saved data persists.
- Launch `AttendIQ.exe` without demo mode. Enrol consenting participants, train,
  and test known and unknown faces with the presentation webcam and lighting.
- Confirm camera permissions and that the exported CSV opens correctly.
- Test the built folder on the actual presentation computer. It should not require
  a separate Python installation; system compatibility still needs verification.

## Saved records

A packaged app stores data at `%LOCALAPPDATA%/AttendIQ/data` and fictional demo records
at `%LOCALAPPDATA%/AttendIQ/demo_data`. They remain after replacing the executable.
Running the source stores those folders beside `app.py` instead. To migrate source
records, close the app and copy the complete data folder into the packaged location.
The optional `--data-dir` argument overrides either default.

## What has not been verified

This build script has been prepared and reviewed, but has not been executed on Windows
in this environment. There is no measured recognition accuracy claim. A photo may
spoof the recognizer because this prototype has no liveness detection.
