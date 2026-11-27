from common import *

class TeacherMethods:
    def show_staff(self, tab=0):
        is_admin = self.me["role"] == "admin"
        if is_admin:
            pages = [("Dashboard", self.staff_home), ("Users", self.a_users), ("Courses", self.a_courses),
                     ("Enrolment", self.a_enrolment), ("Timetable", self.a_timetable),
                     ("Assignments", self.t_assignments),
                     ("Marks", self.t_marks), ("Attendance", self.t_attendance), ("Reports", self.t_report)]
        else:
            pages = [("Dashboard", self.staff_home), ("Time Table", self.t_timetable),
                     ("Assignments", self.t_assignments),
                     ("Marks", self.t_marks), ("Attendance", self.t_attendance), ("Reports", self.t_report)]
        self.build_shell("Staff Dashboard", pages, min(tab, len(pages)-1))


    def staff_courses(self):
        """Admin sees every course; a teacher sees only the courses assigned to them."""
        if self.me["role"] == "admin":
            return sorted(self.data["courses"])
        return sorted(c for c, v in self.data["courses"].items() if v.get("teacher") == self.username)


    def staff_home(self, parent):
        ttk.Label(parent, text=f"Welcome, {self.me['name']}! 👋", style="Title.TLabel").pack(anchor="w")
        ttk.Label(parent, text="Manage courses, assignments and student progress from one place.").pack(anchor="w", pady=(4, 16))
        cards = ttk.Frame(parent); cards.pack(fill="x", pady=8)
        values = [(len(self.staff_courses()), "Courses"), (len(self.data['assignments']), "Assignments"),
                  (len(self.data['users']), "Registered users"), (len(self.data['attendance']), "Attendance records")]
        for i, (v, label) in enumerate(values):
            card = ttk.LabelFrame(cards, text=label, padding=16); card.grid(row=0, column=i, padx=7, sticky="nsew")
            ttk.Label(card, text=str(v), style="Card.TLabel").pack()
            cards.columnconfigure(i, weight=1)
        ttk.Label(parent, text="Recent Activities", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(20, 8))
        for a in self.data.get("activities", [])[:8]:
            ttk.Label(parent, text=f"•  {a['message']}   —   {a['time']}").pack(anchor="w", pady=3)
        if not self.data.get("activities"):
            ttk.Label(parent, text="No recent activity yet.", foreground="#778397").pack(anchor="w")


    def t_assignments(self, nb):
        tab = ttk.Frame(nb, padding=10)
        scope = self.staff_courses()
        form = ttk.LabelFrame(tab, text="Assignment details", padding=8)
        form.pack(fill="x")
        course, title = tk.StringVar(), tk.StringVar()
        deadline, desc = tk.StringVar(), tk.StringVar()
        combo(form, "Course", course, scope, 0, 0, 14)
        entry(form, "Deadline (YYYY-MM-DD)", deadline, 0, 2, 14)
        entry(form, "Title", title, 1, 0, 40, span=3)
        entry(form, "Description", desc, 2, 0, 70, span=3)

        frame, tree = make_tree(tab, ("Course", "Title", "Deadline", "Status"), (80, 320, 110, 160), height=7)
        frame.pack(fill="both", expand=True, pady=8)
        rows = self.data["assignments"]
        for i, a in sorted(enumerate(rows), key=lambda x: x[1]["deadline"]):
            if a["course"] in scope:
                tree.insert("", "end", iid=str(i),
                            values=(a["course"], a["title"], a["deadline"], status_text(days_left(a["deadline"]))))

        def on_select(_=None):
            sel = tree.selection()
            if sel:
                a = rows[int(sel[0])]
                course.set(a["course"]); title.set(a["title"]); deadline.set(a["deadline"]); desc.set(a["description"])

        def read_form():
            if not course.get() or not title.get().strip():
                messagebox.showwarning("Missing data", "Choose a course and enter a title.")
                return None
            d = parse_date(deadline.get())
            if d is None:
                messagebox.showwarning("Invalid date", "Enter the deadline as YYYY-MM-DD, e.g. 2026-12-31.")
                return None
            return {"course": course.get(), "title": title.get().strip(), "deadline": d,
                    "description": desc.get().strip()}

        def add():
            item = read_form()
            if item:
                rows.append(item)
                self.commit()

        def update():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select an assignment", "Select an assignment from the table first.")
                return
            item = read_form()
            if item:
                rows[int(sel[0])] = item
                self.commit()

        def delete():
            sel = tree.selection()
            if sel and messagebox.askyesno("Delete", "Delete the selected assignment?"):
                rows.pop(int(sel[0]))
                self.commit()

        tree.bind("<<TreeviewSelect>>", on_select)
        button_row(tab, ("Add new", add), ("Update selected", update), ("Delete selected", delete))
        ttk.Label(tab, text="Student Submissions", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 4))
        sf, st = make_tree(tab, ("Student", "Course", "Assignment", "Submitted at", "Status"),
                           (110, 80, 260, 160, 120), height=4)
        sf.pack(fill="x")
        visible = [x for x in self.data.get("submissions", []) if x.get("course") in scope]
        for i, sub in enumerate(visible):
            st.insert("", "end", iid=str(i), values=(sub.get("student", ""), sub.get("course", ""),
                      sub.get("title", ""), sub.get("submitted_at", ""), sub.get("status", "Submitted")))
        return tab


    def t_attendance(self, nb):
        """Take (or correct) attendance for one class."""
        tab = ttk.Frame(nb, padding=10)
        top = ttk.LabelFrame(tab, text="Take attendance", padding=8)
        top.pack(fill="x")
        course = tk.StringVar()
        day = tk.StringVar(value=date.today().strftime(DATE_FORMAT))
        combo(top, "Course", course, self.staff_courses(), 0, 0, 14)
        entry(top, "Date (YYYY-MM-DD)", day, 0, 2, 14)

        frame, tree = make_tree(tab, ("Username", "Name", "Status"), (140, 300, 120), height=11)
        frame.pack(fill="both", expand=True, pady=8)
        tree.tag_configure("A", foreground=RED)
        info = ttk.Label(tab, text="Choose a course and date, then press 'Load class list'.")
        info.pack(anchor="w")

        status = {}                      # username -> "P" or "A"
        loaded = {"course": None, "date": None}

        def counts():
            p = sum(1 for s in status.values() if s == "P")
            a = sum(1 for s in status.values() if s == "A")
            info.config(text=f"{loaded['course']} on {loaded['date']}   |   Present: {p}   Absent: {a}   Unmarked: {len(status)-p-a} (double-click to cycle)")

        def draw():
            tree.delete(*tree.get_children())
            for u, st in status.items():
                tree.insert("", "end", iid=u, tags=(st,),
                            values=(u, self.data["users"][u]["name"], "Present" if st == "P" else "Absent" if st == "A" else "Not marked"))
            counts()

        def load():
            c, d = course.get(), parse_date(day.get())
            if not c:
                messagebox.showwarning("Missing data", "Choose a course first.")
                return
            if d is None:
                messagebox.showwarning("Invalid date", "Enter the date as YYYY-MM-DD.")
                return
            if d > date.today().strftime(DATE_FORMAT):
                messagebox.showwarning("Invalid date", "You cannot take attendance for a future date.")
                return
            existing = {r["student"]: r["status"] for r in self.data["attendance"]
                        if r["course"] == c and r["date"] == d}
            status.clear()
            for u in self.student_ids():
                if c in self.data["enrollments"].get(u, []):
                    status[u] = existing.get(u, "-")        # unmarked until teacher selects a status
            loaded.update(course=c, date=d)
            if not status:
                messagebox.showinfo("No students", f"No students are enrolled in {c}.")
            draw()

        def toggle(u):
            status[u] = {"-": "P", "P": "A", "A": "-"}[status[u]]
            tree.item(u, tags=(status[u],),
                      values=(u, self.data["users"][u]["name"], "Present" if status[u] == "P" else "Absent" if status[u] == "A" else "Not marked"))
            counts()

        def toggle_selected():
            sel = tree.selection()
            if sel:
                toggle(sel[0])
            else:
                messagebox.showinfo("Select a student", "Select a student from the list first.")

        def on_double_click(event):
            row = tree.identify_row(event.y)
            if row:
                toggle(row)

        def mark_all(value):
            for u in status:
                status[u] = value
            draw()

        def save():
            if not status or loaded["course"] is None:
                messagebox.showwarning("Nothing to save", "Load the class list first.")
                return
            if any(v == "-" for v in status.values()):
                messagebox.showwarning("Incomplete attendance", "Mark every student Present or Absent before saving."); return
            c, d = loaded["course"], loaded["date"]
            self.data["attendance"] = [r for r in self.data["attendance"]
                                       if not (r["course"] == c and r["date"] == d)]
            for u, st in status.items():
                self.data["attendance"].append({"date": d, "course": c, "student": u, "status": st})
            save_data(self.data)
            messagebox.showinfo("Saved", f"Attendance for {c} on {d} has been saved.")

        tree.bind("<Double-1>", on_double_click)
        ttk.Button(top, text="Load class list", command=load).grid(row=0, column=4, padx=10)
        button_row(tab, ("Toggle selected", toggle_selected), ("Mark all present", lambda: mark_all("P")),
                   ("Mark all absent", lambda: mark_all("A")), ("Save attendance", save))
        return tab


    def t_marks(self, nb):
        tab = ttk.Frame(nb, padding=10)
        scope = self.staff_courses()
        form = ttk.LabelFrame(tab, text="Marks entry", padding=8)
        form.pack(fill="x")
        student, course, item = tk.StringVar(), tk.StringVar(), tk.StringVar()
        score, maximum = tk.StringVar(), tk.StringVar(value="20")
        combo(form, "Student", student, self.student_ids(), 0, 0, 16)
        combo(form, "Course", course, scope, 0, 2, 14)
        entry(form, "Assessment", item, 1, 0, 24)
        entry(form, "Score", score, 1, 2, 8)
        entry(form, "Out of", maximum, 1, 4, 8)

        frame, tree = make_tree(tab, ("Student", "Course", "Assessment", "Score", "Out of"),
                                (140, 90, 240, 80, 80), height=8)
        frame.pack(fill="both", expand=True, pady=8)
        rows = self.data["marks"]
        for i, m in sorted(enumerate(rows), key=lambda x: (x[1]["student"], x[1]["course"])):
            if m["course"] in scope:
                tree.insert("", "end", iid=str(i), values=(m["student"], m["course"], m["item"], m["score"], m["max"]))

        def on_select(_=None):
            sel = tree.selection()
            if sel:
                m = rows[int(sel[0])]
                student.set(m["student"]); course.set(m["course"]); item.set(m["item"])
                score.set(m["score"]); maximum.set(m["max"])

        def read_form():
            if not student.get() or not course.get() or not item.get().strip():
                messagebox.showwarning("Missing data", "Choose a student, a course and enter the assessment name.")
                return None
            try:
                s, mx = float(score.get()), float(maximum.get())
            except ValueError:
                messagebox.showwarning("Invalid data", "Score and 'Out of' must be numbers.")
                return None
            if mx <= 0 or s < 0 or s > mx:
                messagebox.showwarning("Invalid data", "Score must be between 0 and the maximum marks.")
                return None
            if course.get() not in self.data["enrollments"].get(student.get(), []):
                messagebox.showwarning("Not enrolled", f"{student.get()} is not enrolled in {course.get()}.")
                return None
            return {"student": student.get(), "course": course.get(), "item": item.get().strip(),
                    "score": s, "max": mx}

        def add():
            m = read_form()
            if m:
                rows.append(m)
                self.commit()

        def update():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select a row", "Select a row from the table first.")
                return
            m = read_form()
            if m:
                rows[int(sel[0])] = m
                self.commit()

        def delete():
            sel = tree.selection()
            if sel and messagebox.askyesno("Delete", "Delete the selected marks entry?"):
                rows.pop(int(sel[0]))
                self.commit()

        tree.bind("<<TreeviewSelect>>", on_select)
        button_row(tab, ("Add new", add), ("Update selected", update), ("Delete selected", delete))
        return tab


    def t_report(self, nb):
        """Attendance percentage of every student in a course."""
        tab = ttk.Frame(nb, padding=10)
        top = ttk.Frame(tab)
        top.pack(fill="x")
        course = tk.StringVar()
        ttk.Label(top, text="Course:").pack(side="left")
        cb = ttk.Combobox(top, textvariable=course, values=self.staff_courses(), state="readonly", width=14)
        cb.pack(side="left", padx=6)
        held = ttk.Label(top, text="")
        held.pack(side="left", padx=12)

        frame, tree = make_tree(tab, ("Username", "Name", "Classes", "Present", "Absent", "Attendance %", "Status"),
                                (110, 210, 80, 80, 80, 120, 130), height=14)
        frame.pack(fill="both", expand=True, pady=8)
        tree.tag_configure("low", foreground=RED)
        ttk.Label(tab, text=f"Students below {MIN_ATTENDANCE}% are shown in red.", foreground="#666").pack(anchor="w")

        def fill(_=None):
            tree.delete(*tree.get_children())
            c = course.get()
            if not c:
                held.config(text="")
                return
            records = [r for r in self.data["attendance"] if r["course"] == c]
            held.config(text=f"Classes held so far: {len({r['date'] for r in records})}")
            for u in self.student_ids():
                if c not in self.data["enrollments"].get(u, []):
                    continue
                total, present, pct = att_stats([r for r in records if r["student"] == u])
                low = total > 0 and pct < MIN_ATTENDANCE
                tree.insert("", "end", tags=("low" if low else "",),
                            values=(u, self.data["users"][u]["name"], total, present, total - present,
                                    f"{pct}%", f"Below {MIN_ATTENDANCE}%" if low else "OK"))

        cb.bind("<<ComboboxSelected>>", fill)
        tab.refresh = fill        # runs whenever this tab is opened, so new attendance shows up
        return tab


    def t_timetable(self, nb):
        tab = ttk.Frame(nb, padding=10)
        ttk.Label(tab, text="Your weekly teaching timetable", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 8))
        self.timetable_grid(tab, self.slots_for(self.staff_courses())).pack(fill="both", expand=True)
        ttk.Label(tab, text="Only an admin can change the timetable.", foreground="#666").pack(anchor="w", pady=6)
        return tab


