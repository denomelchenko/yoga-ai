# YogaAI

**A real-time yoga coach that runs on your own computer.** It watches you through the webcam, reads your body position, scores the pose and talks you into the right one.

[![tests](https://github.com/denomelchenko/yoga-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/denomelchenko/yoga-ai/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![mediapipe](https://img.shields.io/badge/pose%20tracking-MediaPipe-orange)

## Highlights

- **Live pose tracking.** 33 body landmarks, a skeleton drawn over the video and the angle shown right on each joint.
- **Instant scoring.** Every frame gets a 0-100 score, with green and red joints showing exactly what is off.
- **A coach that speaks.** Short corrections in Polish, so you can keep your eyes off the screen and stay in the pose.
- **Fully local.** No cloud, no account, no GPU. Video never leaves your machine.
- **Progress you can see.** Session history, per-pose statistics and a score chart.
- **Webcam or recording.** Train live or analyse a video afterwards.

Includes Tadasana, Warrior I, Warrior II and Tree pose.

## Tech stack

Python, MediaPipe, OpenCV, NumPy, Tkinter, SQLite, Matplotlib, pyttsx3, pytest, GitHub Actions

## Architecture

```
camera / video -> OpenCV -> MediaPipe Pose (33 landmarks)
                                   |
                           joint angle geometry
                                   |
                      pose rules: [min, max] per joint
                            |              |
                     score + overlay   voice coach (own thread)
                            |
                     SQLite history -> statistics and charts
```

## Engineering details

- **Non-blocking speech.** Text-to-speech runs on a dedicated thread fed by a queue, with a cooldown so the coach never repeats itself every frame.
- **Fast startup.** The pose model is loaded lazily, on first use.
- **Data-driven poses.** A new pose is one dictionary entry; the UI and the scoring engine pick it up on their own.
- **Versioned database.** Schema migrations run automatically, so old training history survives updates.
- **Defensive input handling.** Video files are validated before OpenCV touches them, and a failing frame never stops the camera loop.
- **Tested.** Over 100 tests covering geometry, scoring, storage, threading and UI behaviour, run on three Python versions in CI.

## Quick start

Requires Python 3.10 to 3.12.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

On Linux, also install Tk and a speech engine:

```bash
sudo apt install python3-tk espeak-ng
```

## Project layout

```
src/yogaai/
    main.py             main window and camera loop
    history_window.py   history, statistics and chart
    pose_engine.py      landmarks, angles, scoring
    yoga_poses.py       pose definitions
    camera.py           webcam / video file wrapper
    voice.py            threaded text-to-speech
    database.py         SQLite storage and migrations
    theme.py            colours and fonts
tests/                  one test file per area
```

## Adding a pose

Add an entry to `YOGA_POSES` in `src/yogaai/yoga_poses.py`:

```python
"Krzesło (Utkatasana)": {
    "description": "Ugnij kolana jak przy siadaniu, ręce nad głową.",
    "camera_note": "Stań bokiem do kamery.",
    "hold_seconds": 30,
    "difficulty": "Średni",
    "joints": {
        "Lewe kolano": {
            "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
            "min": 90, "max": 130,
            "tip_low": "Nie siadaj tak nisko",
            "tip_high": "Ugnij bardziej kolana",
        },
    },
},
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```
