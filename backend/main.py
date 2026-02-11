from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from datetime import datetime
import requests
import json
from icalendar import Calendar
from datetime import datetime
import requests

CALENDAR_URL = "https://p164-caldav.icloud.com/published/2/MTMwMzgyNTQ4MjEzMDM4MsG0kxvOw_XkYPiSHy4QwJjWoOm-otuNjaTW7WRa0S21YCcx6bAyticHrPGj6QZWbkjjN_rRiUTbpcr-3LmYRMo"


app = FastAPI()

# -----------------------------------
# CORS (nur EINMAL definieren!)
# -----------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Für lokale Entwicklung völlig ok
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------
# Basis Konfiguration
# -----------------------------------
CITY = "Berlin"

DATA = Path("data")
DATA.mkdir(exist_ok=True)

TODO_FILE = DATA / "todos.json"

if not TODO_FILE.exists():
    TODO_FILE.write_text("[]")


# -----------------------------------
# Helper Funktionen
# -----------------------------------
def load_todos():
    return json.loads(TODO_FILE.read_text())


def save_todos(todos):
    TODO_FILE.write_text(json.dumps(todos))


# -----------------------------------
# Status / Health
# -----------------------------------
@app.get("/api/status")
def get_status():
    return {"status": "Backend läuft 🚀"}


@app.get("/health")
def health():
    return {"status": "ok"}


# -----------------------------------
# Zeit
# -----------------------------------
@app.get("/api/time")
def get_time():
    now = datetime.now()
    return {
        "time": now.strftime("%H:%M"),
        "date": now.strftime("%A, %d.%m.%Y")
    }


# -----------------------------------
# Wetter
# -----------------------------------
@app.get("/api/weather")
def get_weather():
    try:
        data = requests.get(
            f"http://wttr.in/{CITY}?format=j1",
            timeout=5
        ).json()

        midday = data["weather"][0]["hourly"][4]

        return {
            "temp": midday["tempC"],
            "desc": midday["weatherDesc"][0]["value"]
        }

    except Exception as e:
        print("Weather Error:", e)
        return {"temp": "-", "desc": "n/a"}


# -----------------------------------
# Forecast
# -----------------------------------
@app.get("/api/forecast")
def get_forecast():
    try:
        data = requests.get(
            f"http://wttr.in/{CITY}?format=j1",
            timeout=5
        ).json()

        out = []

        for d in data["weather"][:3]:
            dt = datetime.strptime(d["date"], "%Y-%m-%d")
            desc = d["hourly"][4]["weatherDesc"][0]["value"]

            out.append({
                "day": dt.strftime("%a"),
                "max": d["maxtempC"],
                "min": d["mintempC"],
                "desc": desc
            })

        return out

    except Exception as e:
        print("Forecast Error:", e)
        return []


# -----------------------------------
# Todos
# -----------------------------------
@app.get("/api/todos")
def get_todos():
    return load_todos()


@app.post("/api/todos")
def add_todo(todo: str):
    todos = load_todos()
    todos.append(todo)
    save_todos(todos)
    return {"message": "Todo added"}


@app.delete("/api/todos/{index}")
def delete_todo(index: int):
    todos = load_todos()

    if 0 <= index < len(todos):
        todos.pop(index)
        save_todos(todos)
        return {"message": "Todo deleted"}

    return {"error": "Invalid index"}

@app.get("/api/calendar")
def get_calendar():
    try:
        r = requests.get(CALENDAR_URL, timeout=5)
        cal = Calendar.from_ical(r.text)

        events = []
        now = datetime.now().replace(tzinfo=None)

        for component in cal.walk():
            if component.name == "VEVENT":
                start = component.get("dtstart").dt

                # ⭐ WICHTIG: timezone entfernen
                if hasattr(start, "tzinfo"):
                    start = start.replace(tzinfo=None)

                title = str(component.get("summary"))

                if start >= now:
                    events.append({
                        "title": title,
                        "start": start.strftime("%H:%M")
                    })

        events.sort(key=lambda e: e["start"])

        return events[:5]

    except Exception as e:
        print("Calendar Error:", e)
        return []
