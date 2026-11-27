import hashlib, json, os, sys, tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime, timedelta

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lms_data.json")

DATE_FORMAT = "%Y-%m-%d"

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

MIN_ATTENDANCE = 75  # minimum attendance percentage

NAVY = "#1f3a5f"

RED = "#c0392b"

ORANGE = "#d68910"

def hash_pw(password):
    """Store passwords as a hash instead of plain text."""
    return hashlib.sha256(password.encode()).hexdigest()

def default_data():
    """Sample data used the first time the program runs."""
    today = date.today()

    def due(days):
        return (today + timedelta(days=days)).strftime(DATE_FORMAT)

    students = [
        ("abhishek", "Abhishek Verma"),
        ("anshuman", "Anshuman Choudhary"),
        ("hitesh", "Hitesh Aggarwal"),
        ("dhruvika", "Dhruvika Tomar"),
        ("pragya", "Pragya Joshi"),
    ]
    users = {u: {"name": n, "password": hash_pw("1234"), "role": "student"} for u, n in students}
    users["teacher1"] = {"name": "Teacher 1", "password": hash_pw("teacher123"), "role": "teacher"}
    users["teacher2"] = {"name": "Teacher 2", "password": hash_pw("teacher123"), "role": "teacher"}
    users["teacher3"] = {"name": "Teacher 3", "password": hash_pw("teacher123"), "role": "teacher"}
        
    
    users["admin"] = {"name": "Administrator", "password": hash_pw("admin123"), "role": "admin"}

    courses = {
        "CS101": {"name": "Computational Thinking and Programming", "teacher": "teacher1",
                  "credits": 4, "description": "Problem solving, algorithms and Python programming."},
        "MA101": {"name": "Calculus", "teacher": "teacher2",
                  "credits": 4, "description": "Calculus, matrices and differential equations."},
        "PH101": {"name": "Electromagnetism and Mechanics", "teacher": "teacher3",
                  "credits": 3, "description": "Electromagnetics, magnetic field, center of mass, rotation."},
    }
    enrollments = {u: ["CS101", "MA101", "PH101"] for u, _ in students}

    assignments = [
        {"course": "CS101", "title": "Python Lab 1 - Loops", "deadline": due(3),
         "description": "Solve the 5 loop problems given in class."},
        {"course": "CS101", "title": "Mini Project Proposal", "deadline": due(10),
         "description": "Submit the synopsis of your collaborative project."},
        {"course": "MA101", "title": "Matrices Worksheet", "deadline": due(6),
         "description": "Complete Worksheet 2 (all questions)."},
        {"course": "PH101", "title": "Optics Numericals", "deadline": due(-2),
         "description": "Unit 2 numerical problems."},
    ]
    notes = [
        {"course": "CS101", "lecture": 1, "title": "Introduction to Computational Thinking",
         "content": "Four pillars: decomposition, pattern recognition, abstraction, algorithms.\n"
                    "An algorithm is a finite, step-by-step set of instructions to solve a problem."},
        {"course": "CS101", "lecture": 2, "title": "Variables and Data Types",
         "content": "Common types: int, float, str, bool.\nUse type() to check a type and input() to read data."},
        {"course": "CS101", "lecture": 3, "title": "Conditions and Loops",
         "content": "if / elif / else make decisions.\nfor loops repeat over a sequence; while loops repeat on a condition."},
        {"course": "MA101", "lecture": 1, "title": "Introduction to Matrices",
         "content": "A matrix is a rectangular array of numbers.\nOrder = rows x columns."},
        {"course": "PH101", "lecture": 1, "title": "Wave Motion",
         "content": "Wave speed v = frequency x wavelength."},
    ]
    sample_scores = [(18, 20), (16, 20), (19, 20), (14, 20), (17, 20)]
    marks = []
    for i, (u, _) in enumerate(students):
        score, mx = sample_scores[i]
        marks.append({"student": u, "course": "CS101", "item": "Quiz 1", "score": score, "max": mx})
        marks.append({"student": u, "course": "MA101", "item": "Quiz 1", "score": score - 2, "max": mx})

    timetable = [
        {"course": "CS101", "day": "Mon", "start": "09:00", "end": "10:00", "room": "101"},
        {"course": "CS101", "day": "Wed", "start": "09:00", "end": "10:00", "room": "101"},
        {"course": "CS101", "day": "Fri", "start": "11:00", "end": "13:00", "room": "Lab 2"},
        {"course": "MA101", "day": "Mon", "start": "10:00", "end": "11:00", "room": "102"},
        {"course": "MA101", "day": "Tue", "start": "09:00", "end": "10:00", "room": "102"},
        {"course": "MA101", "day": "Thu", "start": "09:00", "end": "10:00", "room": "102"},
        {"course": "PH101", "day": "Tue", "start": "11:00", "end": "12:00", "room": "103"},
        {"course": "PH101", "day": "Thu", "start": "11:00", "end": "12:00", "room": "103"},
    ]

    # Past 3 weeks of sample attendance (follows the timetable)
    attendance = []
    for back in range(1, 22):
        d = today - timedelta(days=back)
        if d.weekday() >= len(DAYS):
            continue
        for slot in timetable:
            if slot["day"] == DAYS[d.weekday()]:
                for i, (u, _) in enumerate(students):
                    absent = (i + back + ord(slot["course"][0])) % 6 == 0
                    attendance.append({"date": d.strftime(DATE_FORMAT), "course": slot["course"],
                                       "student": u, "status": "A" if absent else "P"})

    return {"users": users, "courses": courses, "enrollments": enrollments,
            "assignments": assignments, "marks": marks,
            "timetable": timetable, "attendance": attendance, "submissions": [], "activities": []}

def migrate(data):
    """Upgrade a data file made by an older version of the program."""
    data.setdefault("timetable", [])
    data.setdefault("attendance", [])
    data.setdefault("submissions", [])
    data.setdefault("activities", [])
    teacher_by_name = {r["name"]: u for u, r in data["users"].items() if r["role"] == "teacher"}
    for course in data["courses"].values():
        if "teacher" not in course:
            course["teacher"] = teacher_by_name.get(course.get("instructor", ""), "")
        course.pop("instructor", None)
    return data

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def load_data():
    """Read the data file; create it with sample data if missing or damaged."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = migrate(json.load(f))
                data.pop("notes", None)
                return data
        except (json.JSONDecodeError, OSError, KeyError):
            pass
    data = default_data()
    save_data(data)
    return data

def parse_date(text):
    """Return the date as YYYY-MM-DD, or None if it is not a valid date."""
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).strftime(DATE_FORMAT)
    except ValueError:
        return None

def parse_time(text):
    """Return the time as HH:MM, or None if it is not valid."""
    try:
        return datetime.strptime(text.strip(), "%H:%M").strftime("%H:%M")
    except ValueError:
        return None

def days_left(deadline):
    """Days from today to the deadline (negative = overdue), None if date is invalid."""
    try:
        return (datetime.strptime(deadline, DATE_FORMAT).date() - date.today()).days
    except ValueError:
        return None

def status_text(n):
    if n is None:
        return "Invalid date"
    if n < 0:
        return f"Overdue by {-n} day(s)"
    if n == 0:
        return "Due today"
    return f"{n} day(s) left"

def percent(rows):
    total_max = sum(r["max"] for r in rows)
    return round(sum(r["score"] for r in rows) / total_max * 100, 1) if total_max else 0.0

def grade(p):
    if p >= 90: return "A+"
    if p >= 80: return "A"
    if p >= 70: return "B"
    if p >= 60: return "C"
    if p >= 50: return "D"
    return "F"

def att_stats(records):
    """Return (classes held, present, percentage) for a list of attendance records."""
    total = len(records)
    present = sum(1 for r in records if r["status"] == "P")
    return total, present, round(present / total * 100, 1) if total else 0.0

def overlaps(start1, end1, start2, end2):
    return start1 < end2 and start2 < end1

def today_name():
    wd = date.today().weekday()
    return DAYS[wd] if wd < len(DAYS) else None

def make_tree(parent, columns, widths, height=9):
    """Create a Treeview with a scrollbar. Returns (frame, tree)."""
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
    for col, w in zip(columns, widths):
        tree.heading(col, text=col)
        tree.column(col, width=w, anchor="w")
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return frame, tree

def entry(parent, label, var, row, col, width=20, span=1, show=None):
    ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=4, pady=3)
    e = ttk.Entry(parent, textvariable=var, width=width, show=show)
    e.grid(row=row, column=col + 1, columnspan=span, sticky="w", padx=4, pady=3)
    return e

def combo(parent, label, var, values, row, col, width=22):
    ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=4, pady=3)
    c = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=width)
    c.grid(row=row, column=col + 1, sticky="w", padx=4, pady=3)
    return c

def button_row(parent, *buttons):
    row = ttk.Frame(parent)
    row.pack(anchor="w", pady=2)
    for text, command in buttons:
        ttk.Button(row, text=text, command=command).pack(side="left", padx=4)
    return row

def set_text(widget, content):
    widget.config(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", content)
    widget.config(state="disabled")


