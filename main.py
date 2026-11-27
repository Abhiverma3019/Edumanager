import tkinter as tk
from core import CoreMethods
from student import StudentMethods
from teacher import TeacherMethods
from admin import AdminMethods

class LMSApp(CoreMethods, StudentMethods, TeacherMethods, AdminMethods, tk.Tk):
    pass

if __name__ == "__main__":
    LMSApp().mainloop()
