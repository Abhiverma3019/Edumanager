from common import *

class StudentMethods:
    def s_activities(self, parent):
        ttk.Label(parent, text="Recent Activities", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        mine = [a for a in self.data.get("activities", []) if a.get("user") == self.username]
        for a in mine[:20]:
            ttk.Label(parent, text=f"•  {a['message']}  —  {a['time']}").pack(anchor="w", pady=5)
        if not mine:
            ttk.Label(parent, text="Your course activity will appear here.").pack(anchor="w")


    def s_assignments(self, nb):
        tab = ttk.Frame(nb, padding=10)
        ttk.Label(tab, text="Your assignments — select one and mark it submitted.").pack(anchor="w", pady=(0, 6))
        frame, tree = make_tree(tab, ("Course", "Title", "Deadline", "Status"), (90, 330, 130, 150), height=12)
        frame.pack(fill="both", expand=True)
        rows = self.my_assignments()
        submissions = self.data.setdefault("submissions", [])
        for i, a in enumerate(rows):
            sub = next((x for x in submissions if x.get("student") == self.username and x.get("course") == a["course"] and x.get("title") == a["title"]), None)
            tree.insert("", "end", iid=str(i), values=(a["course"], a["title"], a["deadline"], "Submitted" if sub else "Pending"))
        def mark_submitted():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select assignment", "Please select an assignment first."); return
            a = rows[int(sel[0])]
            old = next((x for x in submissions if x.get("student") == self.username and x.get("course") == a["course"] and x.get("title") == a["title"]), None)
            record = {"student": self.username, "course": a["course"], "title": a["title"], "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "Submitted"}
            if old: old.update(record)
            else: submissions.append(record)
            self.log_activity(f"Marked {a['title']} as submitted")
            save_data(self.data); self.render_page(self.s_assignments, self.active_tab)
        button_row(tab, ("Mark as Submitted", mark_submitted))
        return tab


    def s_attendance(self, nb):
        tab = ttk.Frame(nb, padding=10)
        mine = self.my_attendance()
        total, present, pct = att_stats(mine)
        ttk.Label(tab, text=f"Overall attendance: {pct}%   ({present} of {total} classes attended)",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(tab, text=f"Minimum required attendance is {MIN_ATTENDANCE}%. Courses below it are shown in red.",
                  foreground="#666").pack(anchor="w", pady=(0, 6))

        frame, tree = make_tree(tab, ("Course", "Classes held", "Present", "Absent", "Attendance %", "Status"),
                                (90, 110, 90, 90, 120, 140), height=5)
        frame.pack(fill="x")
        tree.tag_configure("low", foreground=RED)
        for code in self.my_courses():
            t, p, c = att_stats([r for r in mine if r["course"] == code])
            low = t > 0 and c < MIN_ATTENDANCE
            tree.insert("", "end", iid=code, tags=("low" if low else "",),
                        values=(code, t, p, t - p, f"{c}%", f"Below {MIN_ATTENDANCE}%" if low else "OK"))

        ttk.Label(tab, text="Class-by-class record (select a course above to filter)",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 4))
        lframe, log = make_tree(tab, ("Date", "Course", "Status"), (130, 100, 120), height=8)
        lframe.pack(fill="both", expand=True)
        log.tag_configure("A", foreground=RED)

        def fill_log(_=None):
            sel = tree.selection()
            code = sel[0] if sel else None
            log.delete(*log.get_children())
            for r in sorted(mine, key=lambda r: r["date"], reverse=True):
                if code is None or r["course"] == code:
                    log.insert("", "end", tags=(r["status"],),
                               values=(r["date"], r["course"], "Present" if r["status"] == "P" else "Absent"))

        tree.bind("<<TreeviewSelect>>", fill_log)
        fill_log()
        return tab


    def s_courses(self, nb):
        tab = ttk.Frame(nb, padding=10)
        frame, tree = make_tree(tab, ("Code", "Course Name", "Instructor", "Credits"), (80, 330, 200, 70))
        frame.pack(fill="both", expand=True)
        for code in self.my_courses():
            c = self.data["courses"][code]
            tree.insert("", "end", iid=code, values=(code, c["name"], self.teacher_name(code), c["credits"]))
        info = ttk.Label(tab, text="Select a course to see its description.", wraplength=800)
        info.pack(anchor="w", pady=10)

        def show(_=None):
            sel = tree.selection()
            if sel:
                info.config(text=self.data["courses"][sel[0]]["description"] or "No description.")
        tree.bind("<<TreeviewSelect>>", show)
        return tab


    def s_home(self, nb):
        tab = ttk.Frame(nb, padding=20)
        ttk.Label(tab, text=f"Welcome, {self.me['name']}!", style="Title.TLabel").pack(anchor="w")

        upcoming = [a for a in self.my_assignments() if days_left(a["deadline"]) is not None and days_left(a["deadline"]) >= 0]
        overall = percent(self.my_marks())
        att = att_stats(self.my_attendance())[2]
        cards = ttk.Frame(tab)
        cards.pack(fill="x", pady=18)
        for i, (value, label) in enumerate([(len(self.my_courses()), "Enrolled courses"),
                                            (len(upcoming), "Pending assignments"),
                                            (f"{overall}%", "Overall score"),
                                            (f"{att}%", "Attendance")]):
            card = ttk.LabelFrame(cards, padding=15)
            card.grid(row=0, column=i, padx=8, sticky="nsew")
            cards.columnconfigure(i, weight=1)
            ttk.Label(card, text=str(value), style="Card.TLabel").pack()
            ttk.Label(card, text=label).pack()

        ttk.Label(tab, text="Today's classes", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        todays = sorted((s for s in self.slots_for(self.my_courses()) if s["day"] == today_name()),
                        key=lambda s: s["start"])
        if not todays:
            ttk.Label(tab, text="No classes today.").pack(anchor="w", pady=4)
        for s in todays:
            ttk.Label(tab, text=f"•  {s['start']} - {s['end']}   {s['course']}  (Room {s['room']})"
                      ).pack(anchor="w", pady=1)

        ttk.Label(tab, text="Next deadlines", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(14, 0))
        if not upcoming:
            ttk.Label(tab, text="No upcoming deadlines. Great job!").pack(anchor="w", pady=4)
        for a in upcoming[:4]:
            ttk.Label(tab, text=f"•  {a['course']} - {a['title']}  ({a['deadline']}, "
                                f"{status_text(days_left(a['deadline']))})").pack(anchor="w", pady=1)
        ttk.Label(tab, text="Recent activities", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(14, 3))
        mine = [x for x in self.data.get("activities", []) if x.get("user") == self.username]
        for item in mine[:3]:
            ttk.Label(tab, text=f"•  {item['message']}  —  {item['time']}").pack(anchor="w", pady=1)
        if not mine:
            ttk.Label(tab, text="Your recent course activity will appear here.", foreground="#778397").pack(anchor="w")
        return tab


    def s_marks(self, nb):
        tab = ttk.Frame(nb, padding=10)
        frame, tree = make_tree(tab, ("Course", "Assessment", "Score", "Out of", "Percentage"),
                                (90, 260, 80, 80, 110), height=8)
        frame.pack(fill="both", expand=True)
        for m in sorted(self.my_marks(), key=lambda m: (m["course"], m["item"])):
            p = round(m["score"] / m["max"] * 100, 1) if m["max"] else 0
            tree.insert("", "end", values=(m["course"], m["item"], m["score"], m["max"], f"{p}%"))

        summary = ttk.LabelFrame(tab, text="Progress by course", padding=10)
        summary.pack(fill="x", pady=10)
        rows = self.my_marks()
        for code in self.my_courses():
            p = percent([m for m in rows if m["course"] == code])
            ttk.Label(summary, text=f"{code}: {p}%  (Grade {grade(p)})").pack(anchor="w")
        overall = percent(rows)
        ttk.Label(summary, text=f"Overall: {overall}%  (Grade {grade(overall)})",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 2))
        ttk.Progressbar(summary, maximum=100, value=overall).pack(fill="x")
        return tab


    def s_profile(self, parent):
        ttk.Label(parent, text="Student Profile", style="Title.TLabel").pack(anchor="w", pady=(0, 15))
        card = ttk.LabelFrame(parent, text="Personal & Academic Details", padding=18)
        card.pack(anchor="nw", fill="x")
        info = [("Full name", self.me.get("name", "")), ("Username", self.username),
                ("Role", self.me.get("role", "").title()),
                ("Enrolled courses", ", ".join(self.my_courses()) or "None"),
                ("Attendance", f"{att_stats(self.my_attendance())[2]}%"),
                ("Overall marks", f"{percent(self.my_marks())}%"),
                ("Current grade", grade(percent(self.my_marks()))) ]
        for i, (k, v) in enumerate(info):
            ttk.Label(card, text=k, font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="w", padx=8, pady=7)
            ttk.Label(card, text=v).grid(row=i, column=1, sticky="w", padx=18, pady=7)


    def s_timetable(self, nb):
        tab = ttk.Frame(nb, padding=10)
        ttk.Label(tab, text="Your weekly timetable", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 8))
        self.timetable_grid(tab, self.slots_for(self.my_courses())).pack(fill="both", expand=True)
        return tab


    def show_student(self, tab=0):
        pages = [("Dashboard", self.s_home), ("Time Table", self.s_timetable), ("Tasks", self.s_assignments),
                 ("Activities", self.s_activities), ("Attendance", self.s_attendance),
                 ("Grades / Reports", self.s_marks), ("Student Profile", self.s_profile)]
        self.build_shell("Student Dashboard", pages, min(tab, len(pages)-1))


