from common import *

class CoreMethods:
    def __init__(self):
        super().__init__()
        self.title("EduManager | Learning Management System")
        self.geometry("1280x790")
        self.minsize(1050, 680)
        self.configure(bg="#f4f6fb")
        self.data = load_data()
        self.username = None
        self.nb = None
        self.active_builder = None
        self.active_tab = 0
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Treeview", rowheight=29, font=("Segoe UI", 10), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#edf2f8")
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Title.TLabel", font=("Segoe UI", 21, "bold"), foreground="#172b4d")
        style.configure("Card.TLabel", font=("Segoe UI", 22, "bold"), foreground="#172b4d")
        self.container = tk.Frame(self, bg="#f4f6fb")
        self.container.pack(fill="both", expand=True)
        self.show_login()


    def build_shell(self, title, pages, tab=0):
        self.clear()
        self.header()
        body = tk.Frame(self.container, bg="#f4f6fb")
        body.pack(fill="both", expand=True)
        side = tk.Frame(body, bg="#102d46", width=235)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="🎓  EduManager", bg="#102d46", fg="white",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=18, pady=(22, 2))
        tk.Label(side, text="Student Learning Portal", bg="#102d46", fg="#a8bfd2",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=19, pady=(0, 25))
        self.content = tk.Frame(body, bg="#f4f6fb")
        self.content.pack(side="left", fill="both", expand=True, padx=25, pady=22)
        self.page_buttons = []
        for i, (label, builder) in enumerate(pages):
            b = tk.Button(side, text="   " + label, anchor="w", relief="flat", bd=0,
                          bg="#24445f" if i == tab else "#102d46", fg="white" if i == tab else "#d2dfeb",
                          activebackground="#24445f", activeforeground="white",
                          font=("Segoe UI", 10, "bold"), padx=8, pady=11,
                          command=lambda ix=i, fn=builder: self.render_page(fn, ix))
            b.pack(fill="x", padx=10, pady=2)
            self.page_buttons.append(b)
        self.pages = pages
        self.render_page(pages[tab][1], tab)


    def clear(self):
        for w in self.container.winfo_children():
            w.destroy()


    def commit(self):
        self.log_activity("Updated LMS records")
        save_data(self.data)
        if self.active_builder:
            self.render_page(self.active_builder, self.active_tab)


    def header(self):
        bar = tk.Frame(self.container, bg="white", height=58, highlightbackground="#e5eaf2", highlightthickness=1)
        bar.pack(fill="x", side="top")
        tk.Label(bar, text="⌕   Search courses, tasks...", bg="#f7f9fc", fg="#8792a2",
                 font=("Segoe UI", 10), padx=14, pady=9).pack(side="left", padx=22, pady=8)
        tk.Label(bar, text=f"●  {self.me['name']}  ▾", bg="white", fg="#26364d",
                 font=("Segoe UI", 10, "bold")).pack(side="right", padx=22)
        tk.Button(bar, text="Logout", command=self.logout, bg="#eef3fa", fg="#26364d", relief="flat",
                  font=("Segoe UI", 9, "bold"), padx=12).pack(side="right", pady=10)


    def log_activity(self, message):
        self.data.setdefault("activities", []).insert(0, {"user": self.username, "message": message,
                                                            "time": datetime.now().strftime("%d %b, %I:%M %p")})
        self.data["activities"] = self.data["activities"][:80]


    def login(self):
        name = self.user_var.get().strip().lower()
        password = self.pass_var.get()
        record = self.data["users"].get(name)
        if record and record["password"] == hash_pw(password):
            self.username = name
            if record["role"] == "student":
                self.show_student()
            else:
                self.show_staff()
        else:
            messagebox.showerror("Login failed", "Incorrect username or password. Please try again.")
            self.pass_var.set("")


    def logout(self):
        self.username = None
        self.nb = None
        self.show_login()


    @property
    def me(self):
        return self.data["users"][self.username]


    def my_assignments(self):
        codes = self.my_courses()
        rows = [a for a in self.data["assignments"] if a["course"] in codes]
        return sorted(rows, key=lambda a: a["deadline"])


    def my_attendance(self):
        return [r for r in self.data["attendance"] if r["student"] == self.username]


    def my_courses(self):
        return [c for c in self.data["enrollments"].get(self.username, []) if c in self.data["courses"]]


    def my_marks(self):
        return [m for m in self.data["marks"] if m["student"] == self.username]


    def on_tab_change(self, event):
        """Some tabs (reports) have a refresh() function that runs when the tab is opened."""
        nb = event.widget
        try:
            tab = nb.nametowidget(nb.select())
        except KeyError:
            return
        refresh = getattr(tab, "refresh", None)
        if refresh:
            refresh()


    def render_page(self, builder, index):
        self.active_builder, self.active_tab = builder, index
        for child in self.content.winfo_children():
            child.destroy()
        for i, b in enumerate(self.page_buttons):
            b.configure(bg="#24445f" if i == index else "#102d46",
                        fg="white" if i == index else "#d2dfeb")
        # Most page builders create and return a frame. Pack that frame so it
        # becomes visible inside the main content area. A few builders (such
        # as the profile page) add widgets directly to self.content and return
        # None, so those are already visible and must not be packed again.
        page = builder(self.content)
        if page is not None:
            page.pack(fill="both", expand=True)


    def show_login(self):
        self.clear()
        outer = ttk.Frame(self.container)
        outer.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(outer, text="Student LMS", style="Title.TLabel").pack(pady=(0, 4))
        ttk.Label(outer, text="Please log in to continue").pack(pady=(0, 14))

        form = ttk.Frame(outer)
        form.pack()
        self.user_var, self.pass_var = tk.StringVar(), tk.StringVar()
        u = entry(form, "Username", self.user_var, 0, 0, width=26)
        entry(form, "Password", self.pass_var, 1, 0, width=26, show="*")
        ttk.Button(outer, text="Login", command=self.login).pack(pady=14, ipadx=20)
        ttk.Label(outer, text="Demo:  abhishek / 1234     teacher1 / teacher123     admin / admin123",
                  foreground="#666").pack()
        self.bind("<Return>", lambda e: self.login() if self.username is None else None)
        u.focus()


    def slots_for(self, codes):
        return [s for s in self.data["timetable"] if s["course"] in codes]


    def student_ids(self):
        return [u for u, r in self.data["users"].items() if r["role"] == "student"]


    def teacher_ids(self):
        return [u for u, r in self.data["users"].items() if r["role"] == "teacher"]


    def teacher_name(self, code):
        teacher = self.data["courses"][code].get("teacher", "")
        return self.data["users"].get(teacher, {}).get("name", "Unassigned")


    def timetable_grid(self, parent, slots):
        """Weekly timetable: one column per day, today's column highlighted."""
        grid = ttk.Frame(parent)
        today = today_name()
        for col, day in enumerate(DAYS):
            bg = "#dbe9ff" if day == today else "#f2f2f2"
            tk.Label(grid, text=day + ("  (today)" if day == today else ""), bg=NAVY, fg="white",
                     font=("Segoe UI", 10, "bold"), pady=5).grid(row=0, column=col, sticky="nsew", padx=1, pady=1)
            cell = tk.Frame(grid, bg=bg, bd=1, relief="solid")
            cell.grid(row=1, column=col, sticky="nsew", padx=1, pady=1)
            day_slots = sorted((s for s in slots if s["day"] == day), key=lambda s: s["start"])
            if not day_slots:
                tk.Label(cell, text="-", bg=bg, fg="#888").pack(pady=10)
            for s in day_slots:
                tk.Label(cell, bg=bg, justify="left", anchor="w", font=("Segoe UI", 9),
                         text=f"{s['start']} - {s['end']}\n{s['course']}\nRoom {s['room']}"
                         ).pack(fill="x", padx=5, pady=4)
            grid.columnconfigure(col, weight=1, uniform="day")
        grid.rowconfigure(1, weight=1)
        return grid


