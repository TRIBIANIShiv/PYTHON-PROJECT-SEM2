import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta

# setting up our database tables
def initialize_database():
    # this will make a new file if it doesn't exist
    db_conn = sqlite3.connect("attendance_system.db")
    db_cursor = db_conn.cursor()
    
    # user logins (student or teacher)
    db_cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # timetable of batches
    db_cursor.execute('''
        CREATE TABLE IF NOT EXISTS classes (
            class_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            batch TEXT NOT NULL,
            start_time TEXT NOT NULL
        )
    ''')
    
    # attendance and conduct remarks table
    db_cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            class_id INTEGER NOT NULL,
            punch_time TEXT,
            status TEXT NOT NULL,
            reason TEXT,
            conduct_remarks TEXT DEFAULT 'None'
        )
    ''')
    
    # leave applications table
    db_cursor.execute('''
        CREATE TABLE IF NOT EXISTS leave_applications (
            app_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    
    # checking if users table is empty before putting test users
    db_cursor.execute("SELECT COUNT(*) FROM users")
    if db_cursor.fetchone()[0] == 0:
        db_cursor.executemany("INSERT INTO users VALUES (?, ?, ?, ?)", [
            ("S101", "Rahul Sharma", "pass1", "Student"),
            ("S102", "Priya Patel", "pass2", "Student"),
            ("T201", "Dr. Amit Verma", "admin", "Teacher")
        ])
        db_cursor.executemany("INSERT INTO classes (subject, batch, start_time) VALUES (?, ?, ?)", [
            ("Data Structures", "Batch A", "09:00"),
            ("Python Programming", "Batch B", "11:15")
        ])
        db_conn.commit()
    db_conn.close()

# running the database setup first
initialize_database()

# math logic to test if student gets marked present or late
def validate_15_min_rule(student_punch, class_start):
    time_format = "%H:%M"
    # convert strings to time objects
    p_time = datetime.strptime(student_punch, time_format)
    c_time = datetime.strptime(class_start, time_format)
    
    # 15 minutes grace period
    valid_limit = c_time + timedelta(minutes=15)
    
    if p_time <= valid_limit:
        return "Present"
    else:
        return "Late"

# Building the App GUI
class MyAttendanceApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student Attendance System")
        self.geometry("700x550")
        
        # main container to swap screens
        self.app_frame = tk.Frame(self)
        self.app_frame.pack(fill="both", expand=True)
        
        self.logged_in_user = None
        self.load_login_view()

    def wipe_screen(self):
        # clears old screen when switching views
        for item in self.app_frame.winfo_children():
            item.destroy()

    # --- Screen 1: The Login View ---
    def load_login_view(self):
        self.wipe_screen()
        
        # centering the login box on the window
        login_frame = tk.LabelFrame(self.app_frame, text=" Login to Continue ", padx=20, pady=20)
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(login_frame, text="User ID:").pack(anchor="w", pady=(0, 5))
        uid_input = tk.Entry(login_frame, width=25, font=("Arial", 11))
        uid_input.pack(pady=(0, 15))
        
        tk.Label(login_frame, text="Password:").pack(anchor="w", pady=(0, 5))
        pwd_input = tk.Entry(login_frame, width=25, show="*", font=("Arial", 11))
        pwd_input.pack(pady=(0, 20))
        
        def do_login():
            user_id = uid_input.get().strip()
            user_pass = pwd_input.get().strip()
            
            # search user in DB
            conn = sqlite3.connect("attendance_system.db")
            cursor = conn.cursor()
            cursor.execute("SELECT user_id, name, role FROM users WHERE user_id=? AND password=?", (user_id, user_pass))
            matched_user = cursor.fetchone()
            conn.close()
            
            if matched_user:
                # saving logged user details
                self.logged_in_user = {"id": matched_user[0], "name": matched_user[1], "role": matched_user[2]}
                if matched_user[2] == "Student":
                    self.load_student_view()
                else:
                    self.load_teacher_view()
            else:
                messagebox.showerror("Error", "Incorrect ID or Password.")

        tk.Button(login_frame, text="Log In", width=15, bg="lightblue", command=do_login).pack()

    # --- Screen 2: The Student View ---
    def load_student_view(self):
        self.wipe_screen()
        
        tk.Label(self.app_frame, text=f"Hi, {self.logged_in_user['name']} (Student)", 
                 font=("Arial", 14, "bold"), fg="blue").pack(pady=10)
        
        # main body split into two sections
        body_view = tk.Frame(self.app_frame)
        body_view.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Left section: class punch in
        left_side = tk.LabelFrame(body_view, text=" Class Punch Card ", padx=15, pady=15)
        left_side.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        tk.Label(left_side, text="Choose Class:").pack(anchor="w")
        
        conn = sqlite3.connect("attendance_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT class_id, subject, start_time FROM classes")
        rows = cursor.fetchall()
        conn.close()
        
        classes_menu = []
        for r in rows:
            classes_menu.append(f"{r[0]}. {r[1]} (Starts: {r[2]})")
            
        class_dropdown = ttk.Combobox(left_side, values=classes_menu, state="readonly", width=30)
        class_dropdown.pack(pady=5)
        if classes_menu: 
            class_dropdown.current(0)
        
        tk.Label(left_side, text="Any Issue?").pack(anchor="w", pady=(10, 0))
        incidents_list = ["No Issues", "Card Not Brought", "Left Early", "Misbehaved"]
        incident_dropdown = ttk.Combobox(left_side, values=incidents_list, state="readonly", width=30)
        incident_dropdown.pack(pady=5)
        incident_dropdown.current(0)
        
        tk.Label(left_side, text="Your Reason / Notes:").pack(anchor="w", pady=(10, 0))
        reason_box = tk.Text(left_side, height=3, width=30)
        reason_box.pack(pady=5)
        
        def save_punch():
            if not class_dropdown.get(): 
                return
            
            c_id = int(class_dropdown.get().split(".")[0])
            issue = incident_dropdown.get()
            justification = reason_box.get("1.0", "end-1c").strip()
            time_now = datetime.now().strftime("%H:%M")
            
            conn = sqlite3.connect("attendance_system.db")
            cursor = conn.cursor()
            cursor.execute("SELECT start_time FROM classes WHERE class_id=?", (c_id,))
            class_start = cursor.fetchone()[0]
            
            # calculate status (on-time vs late)
            attendance_status = validate_15_min_rule(time_now, class_start)
            conduct = "Normal"
            
            # manually updating based on choices
            if issue == "Card Not Brought":
                attendance_status = "No Card"
            elif issue == "Misbehaved":
                conduct = "Misbehaved"
            elif issue == "Left Early":
                conduct = "Left Early"
                
            # checking if justification text was left empty
            if (attendance_status == "Late" or conduct != "Normal") and not justification:
                messagebox.showwarning("Warning", "A reason must be given for this action.")
                conn.close()
                return
                
            cursor.execute('''
                INSERT INTO attendance (student_id, class_id, punch_time, status, reason, conduct_remarks)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (self.logged_in_user["id"], c_id, time_now, attendance_status, justification, conduct))
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "Attendance logged.")
            reason_box.delete("1.0", "end")

        tk.Button(left_side, text="Submit Punch", bg="lightgreen", command=save_punch).pack(pady=10)

        # Right section: leave request
        right_side = tk.LabelFrame(body_view, text=" Leave Applications ", padx=15, pady=15)
        right_side.pack(side="right", fill="both", expand=True)
        
        tk.Label(right_side, text="Why are you taking a leave?").pack(anchor="w")
        leave_box = tk.Text(right_side, height=4, width=30)
        leave_box.pack(pady=5)
        
        def handle_leave():
            text_reason = leave_box.get("1.0", "end-1c").strip()
            if not text_reason:
                messagebox.showwarning("Empty Box", "Leave reason is required.")
                return
            
            conn = sqlite3.connect("attendance_system.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO leave_applications (student_id, reason) VALUES (?, ?)", 
                           (self.logged_in_user["id"], text_reason))
            conn.commit()
            conn.close()
            messagebox.showinfo("Done", "Your application has been filed.")
            leave_box.delete("1.0", "end")

        tk.Button(right_side, text="File Application", bg="khaki", command=handle_leave).pack(pady=10)
        tk.Button(self.app_frame, text="Logout", width=10, command=self.load_login_view).pack(pady=10)

    # --- Screen 3: The Teacher View ---
    def load_teacher_view(self):
        self.wipe_screen()
        
        tk.Label(self.app_frame, text=f"Teacher Dashboard: {self.logged_in_user['name']}", 
                 font=("Arial", 14, "bold"), fg="darkgreen").pack(pady=10)
        
        conn = sqlite3.connect("attendance_system.db")
        cursor = conn.cursor()
        cursor.execute("SELECT class_id, subject FROM classes")
        subjects = cursor.fetchall()
        conn.close()
        
        subject_options = []
        for s in subjects:
            subject_options.append(f"{s[0]}. {s[1]}")
        
        filter_box = tk.Frame(self.app_frame)
        filter_box.pack(fill="x", padx=20, pady=5)
        
        tk.Label(filter_box, text="Pick Subject:").pack(side="left")
        subject_dropdown = ttk.Combobox(filter_box, values=subject_options, state="readonly")
        subject_dropdown.pack(side="left", padx=10)
        if subject_options: 
            subject_dropdown.current(0)
        
        # sheet table to display logs
        table_frame = tk.LabelFrame(self.main_frame if hasattr(self, 'main_frame') else self.app_frame, text=" Class Attendance Logs ", padx=10, pady=10)
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("name", "time", "status", "reason", "conduct")
        sheet = ttk.Treeview(table_frame, columns=cols, show="headings", height=8)
        sheet.heading("name", text="Student")
        sheet.heading("time", text="Time")
        sheet.heading("status", text="Status")
        sheet.heading("reason", text="Reason")
        sheet.heading("conduct", text="Remarks")
        
        sheet.column("name", width=120)
        sheet.column("time", width=70)
        sheet.column("status", width=80)
        sheet.column("reason", width=180)
        sheet.column("conduct", width=100)
        sheet.pack(fill="both", expand=True)
        
        def show_class_records():
            # empty previous logs
            for r in sheet.get_children():
                sheet.delete(r)
                
            if not subject_dropdown.get(): 
                return
            c_id = int(subject_dropdown.get().split(".")[0])
            
            conn = sqlite3.connect("attendance_system.db")
            cursor = conn.cursor()
            cursor.execute('''
                SELECT users.name, attendance.punch_time, attendance.status, attendance.reason, attendance.conduct_remarks
                FROM attendance 
                JOIN users ON attendance.student_id = users.user_id
                WHERE attendance.class_id = ?
            ''', (c_id,))
            rows = cursor.fetchall()
            conn.close()
            
            for row in rows:
                sheet.insert("", "end", values=row)
                
        tk.Button(filter_box, text="Refresh Records", command=show_class_records).pack(side="left")
        
        if subject_options: 
            show_class_records()
        
        tk.Button(self.app_frame, text="Logout", width=10, command=self.load_login_view).pack(pady=10)

# Entry point for the python application
if __name__ == "__main__":
    app = MyAttendanceApp()
    app.mainloop()
