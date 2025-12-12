import tkinter as tk
from tkinter import messagebox
import json
import os
import datetime
import tkinter.ttk # Required for the tabbed interface

# --- 1. Data Persistence and Initialization ---
DATA_FILE = 'planner_data.json'

def load_data():
    """Loads all data (subjects, assignments, attendance) from the JSON file."""
    if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                return data.get('subjects', []), data.get('assignments', []), data.get('attendance_records', [])
        except json.JSONDecodeError:
            return [], [], []
    return [], [], []

def save_data():
    """Saves all current data to the JSON file."""
    global subjects, assignments, attendance_records
    data = {
        'subjects': subjects,
        'assignments': assignments,
        'attendance_records': attendance_records
    }
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# Global variables to hold our app data (initialized by loading)
subjects, assignments, attendance_records = load_data() 

# --- 2. Utility Functions ---

def calculate_attendance_percentage(subject_id):
    """Calculates the percentage of Present records for a given subject."""
    records = [r for r in attendance_records if r['subject_id'] == subject_id]
    total_classes = len(records)
    present_count = len([r for r in records if r['status'] == 'Present'])

    if total_classes == 0:
        return 1.0, 0 # Return 100% and 0 total classes if no data
    
    return present_count / total_classes, total_classes

def get_subject_name_by_id(subject_id):
    """Utility to quickly get a subject name from its ID."""
    for s in subjects:
        if s['id'] == subject_id:
            return s['name']
    return "Unknown Subject"


# --- 3. Core Logic Functions ---

def add_subject():
    """Handles adding a new subject record."""
    global subjects
    name = name_entry.get().strip()
    code = code_entry.get().strip()
    professor = prof_entry.get().strip()

    if not name or not code:
        messagebox.showerror("Error", "Subject Name and Code are required.")
        return

    new_subject = {
        'id': datetime.datetime.now().timestamp(),
        'name': name,
        'code': code,
        'professor': professor if professor else 'N/A',
        'target_attendance': 0.75
    }

    subjects.append(new_subject)
    save_data()

    # Clear input fields and refresh UI
    name_entry.delete(0, tk.END)
    code_entry.delete(0, tk.END)
    prof_entry.delete(0, tk.END)
    
    render_subjects()
    update_option_menus() # Update dropdowns with new subject
    render_dashboard()
    messagebox.showinfo("Success", f"Subject '{name}' added successfully!")

def add_assignment():
    """Handles adding a new assignment record."""
    global assignments
    title = assignment_title_entry.get().strip()
    deadline = assignment_deadline_entry.get().strip()
    subject_name = assignment_subject_var.get()

    if not title or not deadline or subject_name == "Select Subject":
        messagebox.showerror("Error", "All assignment fields must be filled.")
        return

    subject_id = next((s['id'] for s in subjects if s['name'] == subject_name), None)

    # Basic check to ensure date format is plausible
    try:
        datetime.datetime.strptime(deadline, '%Y-%m-%d')
    except ValueError:
        messagebox.showerror("Error", "Deadline must be in YYYY-MM-DD format (e.g., 2025-01-31).")
        return

    new_assignment = {
        'id': datetime.datetime.now().timestamp(),
        'subject_id': subject_id,
        'title': title,
        'deadline': deadline, 
        'is_complete': False
    }

    assignments.append(new_assignment)
    save_data()

    # Clear inputs and refresh view
    assignment_title_entry.delete(0, tk.END)
    assignment_deadline_entry.delete(0, tk.END)
    assignment_subject_var.set("Select Subject") 
    render_dashboard()
    messagebox.showinfo("Success", f"Assignment '{title}' added.")

def record_attendance():
    """Handles recording a new attendance entry."""
    global attendance_records
    subject_name = attendance_subject_var.get()
    status = attendance_status_var.get()

    if subject_name == "Select Subject":
        messagebox.showerror("Error", "Please select a Subject.")
        return
    if status not in ['Present', 'Absent']:
        messagebox.showerror("Error", "Please select an Attendance Status.")
        return

    subject_id = next((s['id'] for s in subjects if s['name'] == subject_name), None)
    
    new_record = {
        'id': datetime.datetime.now().timestamp(),
        'subject_id': subject_id,
        'date': datetime.date.today().strftime('%Y-%m-%d'), 
        'status': status
    }

    attendance_records.append(new_record)
    save_data()

    attendance_subject_var.set("Select Subject") # Reset input
    render_subjects() # Refresh subject list to show updated attendance alert
    messagebox.showinfo("Success", f"Attendance recorded for {subject_name} as {status}.")


# --- 4. Rendering/UI Update Functions ---

def update_option_menus():
    """Dynamically updates the subjects available in OptionMenus (Dropdowns)."""
    global assignment_subject_dropdown, attendance_subject_dropdown
    
    subject_names = [s['name'] for s in subjects]
    
    # Helper to update a menu widget
    def refresh_menu(menu_widget, variable, names):
        menu = menu_widget["menu"]
        menu.delete(0, "end")
        
        # Add the default 'Select Subject' option
        menu.add_command(label="Select Subject", command=tk._setit(variable, "Select Subject"))
        
        # Add all actual subjects
        if names:
            for name in names:
                menu.add_command(label=name, command=tk._setit(variable, name))

    # Update Assignment Dropdown
    refresh_menu(assignment_subject_dropdown, assignment_subject_var, subject_names)
    
    # Update Attendance Dropdown
    refresh_menu(attendance_subject_dropdown, attendance_subject_var, subject_names)


def render_subjects():
    """Renders the list of all subjects with attendance alerts."""
    for widget in subjects_frame.winfo_children():
        widget.destroy()

    if not subjects:
        tk.Label(subjects_frame, text="No subjects added yet.", bg='white').pack()
        return

    for subject in subjects:
        percent, total = calculate_attendance_percentage(subject['id'])
        percent_display = f"{percent*100:.1f}% ({total} classes)"
        
        alert_text = ""
        bg_color = '#e0e0e0' 
        if percent < subject['target_attendance']:
            alert_text = "⚠️ LOW ATTENDANCE ALERT! ⚠️"
            bg_color = '#ffcccc' 

        text = f"Sub: {subject['name']} ({subject['code']}) | Prof: {subject['professor']}\n"
        text += f"Att: {percent_display} | {alert_text}"
        
        tk.Label(subjects_frame, text=text, anchor='w', width=50, bg=bg_color, padx=5, justify=tk.LEFT).pack(fill=tk.X, pady=2)


def render_dashboard():
    """Renders the Dashboard showing today's classes and upcoming assignments."""
    for widget in dashboard_frame.winfo_children():
        widget.destroy()

    # --- Today's Classes (Placeholder) ---
    tk.Label(dashboard_frame, text="Today's Overview:", font=('Arial', 12, 'bold'), bg='#e6f0ff').pack(fill=tk.X, pady=5)
    
    if subjects:
        for subject in subjects:
            # Simple list of all subjects as a timetable placeholder
            tk.Label(dashboard_frame, text=f"-> Class: {subject['name']}", anchor='w', padx=10).pack(fill=tk.X)
    else:
        tk.Label(dashboard_frame, text="No classes scheduled (Add subjects first).", anchor='w', padx=10).pack(fill=tk.X)

    # --- Upcoming Assignments ---
    tk.Label(dashboard_frame, text="Upcoming Work:", font=('Arial', 12, 'bold'), bg='#e6f0ff').pack(fill=tk.X, pady=5)

    # Filter and sort assignments by deadline and completeness
    today_str = datetime.date.today().strftime('%Y-%m-%d')
    upcoming = sorted([a for a in assignments if a['deadline'] >= today_str and not a['is_complete']], key=lambda x: x['deadline'])
    
    if upcoming:
        for assignment in upcoming:
            sub_name = get_subject_name_by_id(assignment['subject_id'])
            
            # Check for due date urgency
            try:
                deadline_dt = datetime.datetime.strptime(assignment['deadline'], '%Y-%m-%d').date()
                days_left = (deadline_dt - datetime.date.today()).days
                urgency = f"({days_left} days left)"
                if days_left <= 3:
                    urgency = f"‼️ DUE SOON! {days_left} days left"
            except ValueError:
                urgency = "(Invalid Date)"

            text = f"Due {assignment['deadline']} - {assignment['title']} ({sub_name}) {urgency}"
            tk.Label(dashboard_frame, text=text, anchor='w', padx=10).pack(fill=tk.X, pady=1)
    else:
        tk.Label(dashboard_frame, text="No upcoming assignments! 🎉", anchor='w', padx=10).pack(fill=tk.X)


# --- 5. Main Application Setup ---

root = tk.Tk()
root.title("University Planner")

# Setup Tabbed Interface
notebook = tkinter.ttk.Notebook(root)
notebook.pack(pady=10, padx=10, expand=True, fill="both")

# --- Tab 1: Dashboard ---
dashboard_tab = tk.Frame(notebook)
notebook.add(dashboard_tab, text='📊 Dashboard')
dashboard_frame = tk.Frame(dashboard_tab, padx=10, pady=10)
dashboard_frame.pack(fill=tk.BOTH, expand=True)

# --- Tab 2: Manage Subjects & Attendance ---
manage_tab = tk.Frame(notebook)
notebook.add(manage_tab, text='📚 Manage Subjects')

# Left Frame for Inputs
input_frame = tk.Frame(manage_tab, padx=10, pady=10)
input_frame.pack(side=tk.LEFT, fill=tk.Y)

# Right Frame for Subject List
subjects_list_container = tk.Frame(manage_tab, padx=10, pady=10)
subjects_list_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
tk.Label(subjects_list_container, text="All Subjects & Attendance", font=('Arial', 14, 'bold')).pack(pady=10)
subjects_frame = tk.Frame(subjects_list_container, bg='white')
subjects_frame.pack(fill=tk.BOTH, expand=True)

# --- 6. Input Widgets (In Input Frame) ---

# --- A. Add Subject ---
tk.Label(input_frame, text="--- Add New Subject ---", font=('Arial', 12, 'bold')).pack(pady=5)
tk.Label(input_frame, text="Subject Name:").pack()
name_entry = tk.Entry(input_frame, width=40)
name_entry.pack(pady=2)

tk.Label(input_frame, text="Code:").pack()
code_entry = tk.Entry(input_frame, width=40)
code_entry.pack(pady=2)

tk.Label(input_frame, text="Professor:").pack()
prof_entry = tk.Entry(input_frame, width=40)
prof_entry.pack(pady=2)

tk.Button(input_frame, text="Save Subject", command=add_subject, bg='#5cb85c', fg='white').pack(pady=10)

tk.Frame(input_frame, height=1, bd=1, relief=tk.SUNKEN).pack(fill=tk.X, padx=5, pady=10) # Separator

# --- B. Record Attendance ---
attendance_subject_var = tk.StringVar(root, value="Select Subject")
attendance_status_var = tk.StringVar(root, value="Present")

tk.Label(input_frame, text="--- Record Attendance ---", font=('Arial', 12, 'bold')).pack(pady=5)
tk.Label(input_frame, text="Select Subject:").pack()

# FIX: Dropdown initialization adjusted to use update_option_menus immediately below
attendance_subject_dropdown = tk.OptionMenu(input_frame, attendance_subject_var, "No Subjects Added")
attendance_subject_dropdown.config(width=37)
attendance_subject_dropdown.pack(pady=2)

status_frame = tk.Frame(input_frame)
status_frame.pack(pady=5)
tk.Radiobutton(status_frame, text="Present", variable=attendance_status_var, value="Present").pack(side=tk.LEFT, padx=10)
tk.Radiobutton(status_frame, text="Absent", variable=attendance_status_var, value="Absent").pack(side=tk.LEFT, padx=10)

tk.Button(input_frame, text="Record Today's Attendance", command=record_attendance, bg='#f0ad4e', fg='white').pack(pady=10)

# --- Tab 3: Manage Assignments ---
assignments_tab = tk.Frame(notebook)
notebook.add(assignments_tab, text='📝 Assignments')

assignment_input_frame = tk.Frame(assignments_tab, padx=10, pady=10)
assignment_input_frame.pack(fill=tk.X, pady=10)

# --- C. Add Assignment (In Assignment Tab) ---
assignment_subject_var = tk.StringVar(root, value="Select Subject")

tk.Label(assignment_input_frame, text="--- Add New Assignment ---", font=('Arial', 14, 'bold')).pack(pady=5)

tk.Label(assignment_input_frame, text="Assignment Title:").pack()
assignment_title_entry = tk.Entry(assignment_input_frame, width=50)
assignment_title_entry.pack(pady=2)

tk.Label(assignment_input_frame, text="Deadline (YYYY-MM-DD):").pack()
assignment_deadline_entry = tk.Entry(assignment_input_frame, width=50)
assignment_deadline_entry.pack(pady=2)

tk.Label(assignment_input_frame, text="Select Subject:").pack()
# FIX: Dropdown initialization adjusted to use update_option_menus immediately below
assignment_subject_dropdown = tk.OptionMenu(assignment_input_frame, assignment_subject_var, "No Subjects Added")
assignment_subject_dropdown.config(width=47)
assignment_subject_dropdown.pack(pady=2)

tk.Button(assignment_input_frame, text="Save Assignment", command=add_assignment, bg='#337ab7', fg='white').pack(pady=10)


# --- 7. Initial Render and Main Loop ---

# Initial rendering calls to populate views
render_subjects()
render_dashboard()
update_option_menus() # This will populate the dropdowns correctly on startup

# Start the application loop
root.mainloop()