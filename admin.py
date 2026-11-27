from common import *

class AdminMethods:
    def a_courses(self, nb):
        tab = ttk.Frame(nb, padding=10)
        form = ttk.LabelFrame(tab, text="Course details (saving an existing code updates it)", padding=8)
        form.pack(fill="x")
        v = {k: tk.StringVar() for k in ("code", "name", "teacher", "credits", "description")}
        entry(form, "Code", v["code"], 0, 0, 12)
        entry(form, "Name", v["name"], 0, 2, 38)
        combo(form, "Teacher", v["teacher"], [""] + self.teacher_ids(), 1, 0, 16)
        entry(form, "Credits", v["credits"], 1, 2, 8)
        entry(form, "Description", v["description"], 2, 0, 80, span=3)

        frame, tree = make_tree(tab, ("Code", "Course Name", "Teacher", "Credits"), (80, 330, 200, 70), height=8)
        frame.pack(fill="both", expand=True, pady=8)
        for code, c in self.data["courses"].items():
            tree.insert("", "end", iid=code, values=(code, c["name"], self.teacher_name(code), c["credits"]))

        def on_select(_=None):
            sel = tree.selection()
            if sel:
                c = self.data["courses"][sel[0]]
                v["code"].set(sel[0]); v["name"].set(c["name"]); v["teacher"].set(c.get("teacher", ""))
                v["credits"].set(c["credits"]); v["description"].set(c["description"])

        def save():
            code, name = v["code"].get().strip().upper(), v["name"].get().strip()
            if not code or not name:
                messagebox.showwarning("Missing data", "Course code and name are required.")
                return
            try:
                credits = int(v["credits"].get() or 0)
            except ValueError:
                messagebox.showwarning("Invalid data", "Credits must be a whole number.")
                return
            self.data["courses"][code] = {"name": name, "teacher": v["teacher"].get(),
                                          "credits": credits, "description": v["description"].get().strip()}
            self.commit()

        def delete():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select a course", "Select a course from the table first.")
                return
            code = sel[0]
            if not messagebox.askyesno("Delete course", f"Delete {code} and all its timetable, assignments, "
                                                        "notes, marks and attendance?"):
                return
            del self.data["courses"][code]
            for key in ("assignments", "notes", "marks", "timetable", "attendance"):
                self.data[key] = [x for x in self.data[key] if x["course"] != code]
            for u in self.data["enrollments"]:
                self.data["enrollments"][u] = [c for c in self.data["enrollments"][u] if c != code]
            self.commit()

        tree.bind("<<TreeviewSelect>>", on_select)
        button_row(tab, ("Save (Add / Update)", save), ("Delete selected", delete))
        return tab


    def a_enrolment(self, nb):
        tab = ttk.Frame(nb, padding=10)
        box = ttk.LabelFrame(tab, text="Enrol / remove a student from a course", padding=8)
        box.pack(fill="x")
        student, course = tk.StringVar(), tk.StringVar()
        combo(box, "Student", student, self.student_ids(), 0, 0, 16)
        combo(box, "Course", course, sorted(self.data["courses"]), 0, 2, 14)

        def change(enrol):
            s, c = student.get(), course.get()
            if not s or not c:
                messagebox.showwarning("Missing data", "Choose a student and a course.")
                return
            lst = self.data["enrollments"].setdefault(s, [])
            if enrol and c not in lst:
                lst.append(c)
            elif not enrol and c in lst:
                lst.remove(c)
            self.commit()

        ttk.Button(box, text="Enrol", command=lambda: change(True)).grid(row=0, column=4, padx=6)
        ttk.Button(box, text="Remove", command=lambda: change(False)).grid(row=0, column=5, padx=6)

        frame, tree = make_tree(tab, ("Username", "Name", "Enrolled courses", "Overall marks %", "Attendance %"),
                                (120, 220, 240, 120, 110), height=12)
        frame.pack(fill="both", expand=True, pady=8)
        for u in self.student_ids():
            r = self.data["users"][u]
            marks = percent([m for m in self.data["marks"] if m["student"] == u])
            att = att_stats([a for a in self.data["attendance"] if a["student"] == u])[2]
            tree.insert("", "end", values=(u, r["name"], ", ".join(self.data["enrollments"].get(u, [])),
                                           f"{marks}%", f"{att}%"))
        return tab


    def a_timetable(self, nb):
        tab = ttk.Frame(nb, padding=10)
        form = ttk.LabelFrame(tab, text="Class slot (select a row to edit it)", padding=8)
        form.pack(fill="x")
        course, day, start, end, room = (tk.StringVar() for _ in range(5))
        combo(form, "Course", course, sorted(self.data["courses"]), 0, 0, 14)
        combo(form, "Day", day, DAYS, 0, 2, 8)
        entry(form, "Room", room, 0, 4, 12)
        entry(form, "Start (HH:MM)", start, 1, 0, 10)
        entry(form, "End (HH:MM)", end, 1, 2, 10)

        frame, tree = make_tree(tab, ("Day", "Start", "End", "Course", "Room", "Teacher"),
                                (70, 80, 80, 90, 110, 220), height=11)
        frame.pack(fill="both", expand=True, pady=8)
        rows = self.data["timetable"]
        order = sorted(enumerate(rows), key=lambda x: (DAYS.index(x[1]["day"]), x[1]["start"]))
        for i, s in order:
            tree.insert("", "end", iid=str(i), values=(s["day"], s["start"], s["end"], s["course"], s["room"],
                                                       self.teacher_name(s["course"])))

        def on_select(_=None):
            sel = tree.selection()
            if sel:
                s = rows[int(sel[0])]
                course.set(s["course"]); day.set(s["day"]); start.set(s["start"])
                end.set(s["end"]); room.set(s["room"])

        def read_form(skip=None):
            if not course.get() or not day.get() or not room.get().strip():
                messagebox.showwarning("Missing data", "Choose a course and a day, and enter the room.")
                return None
            t1, t2 = parse_time(start.get()), parse_time(end.get())
            if t1 is None or t2 is None:
                messagebox.showwarning("Invalid time", "Enter times as HH:MM, e.g. 09:00 or 14:30.")
                return None
            if t1 >= t2:
                messagebox.showwarning("Invalid time", "The end time must be after the start time.")
                return None
            teacher = self.data["courses"][course.get()].get("teacher", "")
            for i, s in enumerate(rows):
                if i == skip or s["day"] != day.get() or not overlaps(t1, t2, s["start"], s["end"]):
                    continue
                if s["room"].lower() == room.get().strip().lower():
                    messagebox.showwarning("Clash", f"Room {s['room']} is already used by {s['course']} "
                                                    f"({s['start']} - {s['end']}) on {s['day']}.")
                    return None
                if teacher and self.data["courses"][s["course"]].get("teacher") == teacher:
                    messagebox.showwarning("Clash", "That teacher already has a class at this time "
                                                    f"({s['course']}, {s['start']} - {s['end']}).")
                    return None
            return {"course": course.get(), "day": day.get(), "start": t1, "end": t2, "room": room.get().strip()}

        def add():
            slot = read_form()
            if slot:
                rows.append(slot)
                self.commit()

        def update():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select a slot", "Select a class slot from the table first.")
                return
            slot = read_form(skip=int(sel[0]))
            if slot:
                rows[int(sel[0])] = slot
                self.commit()

        def delete():
            sel = tree.selection()
            if sel and messagebox.askyesno("Delete", "Delete the selected class slot?"):
                rows.pop(int(sel[0]))
                self.commit()

        tree.bind("<<TreeviewSelect>>", on_select)
        button_row(tab, ("Add slot", add), ("Update selected", update), ("Delete selected", delete))
        return tab


    def a_users(self, nb):
        tab = ttk.Frame(nb, padding=10)
        form = ttk.LabelFrame(tab, text="User details  (select a row to edit it; leave password blank to keep it)",
                              padding=8)
        form.pack(fill="x")
        uname, fullname, role, pw = tk.StringVar(), tk.StringVar(), tk.StringVar(value="student"), tk.StringVar()
        entry(form, "Username", uname, 0, 0, 18)
        entry(form, "Full name", fullname, 0, 2, 28)
        combo(form, "Role", role, ["student", "teacher", "admin"], 1, 0, 16)
        entry(form, "Password", pw, 1, 2, 20, show="*")

        frame, tree = make_tree(tab, ("Username", "Name", "Role", "Courses / Details"), (130, 230, 90, 330), height=10)
        frame.pack(fill="both", expand=True, pady=8)
        for u, r in sorted(self.data["users"].items(), key=lambda x: (x[1]["role"], x[0])):
            tree.insert("", "end", iid=u, values=(u, r["name"], r["role"], self.user_details(u)))

        def on_select(_=None):
            sel = tree.selection()
            if sel:
                r = self.data["users"][sel[0]]
                uname.set(sel[0]); fullname.set(r["name"]); role.set(r["role"]); pw.set("")

        def add():
            u, n, p = uname.get().strip().lower(), fullname.get().strip(), pw.get()
            if not u or not n or not p or not role.get():
                messagebox.showwarning("Missing data", "Fill in username, full name, role and password.")
                return
            if " " in u:
                messagebox.showwarning("Invalid username", "Username cannot contain spaces.")
                return
            if u in self.data["users"]:
                messagebox.showwarning("Already exists", "That username is already taken.")
                return
            self.data["users"][u] = {"name": n, "password": hash_pw(p), "role": role.get()}
            if role.get() == "student":
                self.data["enrollments"][u] = []
            self.commit()

        def update():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select a user", "Select a user from the table first.")
                return
            u = sel[0]
            record = self.data["users"][u]
            if uname.get().strip().lower() != u:
                messagebox.showwarning("Not allowed", "A username cannot be changed. Delete and re-add the user instead.")
                return
            if role.get() != record["role"]:
                messagebox.showwarning("Not allowed", "A role cannot be changed. Delete and re-add the user instead.")
                return
            if not fullname.get().strip():
                messagebox.showwarning("Missing data", "Full name cannot be empty.")
                return
            record["name"] = fullname.get().strip()
            if pw.get():
                record["password"] = hash_pw(pw.get())
            self.commit()

        def delete():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Select a user", "Select a user from the table first.")
                return
            u = sel[0]
            if u == self.username:
                messagebox.showwarning("Not allowed", "You cannot delete the account you are logged in with.")
                return
            admins = [x for x, r in self.data["users"].items() if r["role"] == "admin"]
            if self.data["users"][u]["role"] == "admin" and len(admins) <= 1:
                messagebox.showwarning("Not allowed", "At least one admin must remain.")
                return
            if messagebox.askyesno("Delete user", f"Delete '{u}' and all their enrolment, marks and attendance?"):
                self.remove_user(u)
                self.commit()

        tree.bind("<<TreeviewSelect>>", on_select)
        button_row(tab, ("Add user", add), ("Update selected", update), ("Delete selected", delete))
        return tab


    def remove_user(self, u):
        """Delete a user and everything that belongs to them."""
        del self.data["users"][u]
        self.data["enrollments"].pop(u, None)
        self.data["marks"] = [m for m in self.data["marks"] if m["student"] != u]
        self.data["attendance"] = [a for a in self.data["attendance"] if a["student"] != u]
        for course in self.data["courses"].values():
            if course.get("teacher") == u:
                course["teacher"] = ""


    def user_details(self, u):
        r = self.data["users"][u]
        if r["role"] == "student":
            return ", ".join(self.data["enrollments"].get(u, [])) or "-"
        if r["role"] == "teacher":
            return ", ".join(c for c, v in self.data["courses"].items() if v.get("teacher") == u) or "-"
        return "Full access"


