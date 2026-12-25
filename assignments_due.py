import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from canvasapi import Canvas
from datetime import datetime, timedelta, timezone
from winotify import Notification


# ============================================================
# CANVAS SETTINGS & PROMPT
# ============================================================

API_URL = "https://iusd.instructure.com"
API_KEY = os.getenv("CANVAS_API_KEY")

if not API_KEY:
    temp_root = tk.Tk()
    temp_root.withdraw()  # Hide temporary window
    
    API_KEY = simpledialog.askstring(
        "Canvas API Key Required",
        "CANVAS_API_KEY environment variable not found.\n\n"
        "Please enter your Canvas API Token:",
        show="*"  # Masks the token input for security
    )
    
    temp_root.destroy()

    if not API_KEY or not API_KEY.strip():
        messagebox.showerror(
            "Canvas Error",
            "No API key provided. Exiting application."
        )
        raise SystemExit
    
    API_KEY = API_KEY.strip()
    os.environ["CANVAS_API_KEY"] = API_KEY


# ============================================================
# CONNECT TO CANVAS
# ============================================================

canvas = Canvas(API_URL, API_KEY)


# ============================================================
# GLOBAL DATA
# ============================================================

all_assignments = []
current_user = None


# ============================================================
# GET ASSIGNMENTS + SUBMISSIONS
# ============================================================

def get_assignments():
    global current_user
    assignments_list = []

    try:
        current_user = canvas.get_current_user()

        courses = current_user.get_courses(
            enrollment_state="active"
        )

        for course in courses:
            course_name = getattr(
                course,
                "name",
                "Unknown Course"
            )

            try:
                assignments = course.get_assignments()
            except Exception:
                continue

            for assignment in assignments:
                # Ignore assignments without due dates
                if not assignment.due_at:
                    continue

                try:
                    due_date = datetime.fromisoformat(
                        assignment.due_at.replace(
                            "Z",
                            "+00:00"
                        )
                    )
                except ValueError:
                    continue

                # ------------------------------------------------
                # GET SUBMISSION
                # ------------------------------------------------

                submitted = False
                submitted_at = None
                submission_status = "Not Turned In"

                try:
                    submission = assignment.get_submission(
                        current_user.id
                    )

                    workflow_state = getattr(
                        submission,
                        "workflow_state",
                        None
                    )

                    submitted_at = getattr(
                        submission,
                        "submitted_at",
                        None
                    )

                    # Canvas normally uses "submitted"
                    if (
                        workflow_state == "submitted"
                        or submitted_at
                    ):
                        submitted = True
                        submission_status = "Turned In"

                except Exception:
                    pass

                assignments_list.append({
                    "course": course_name,
                    "name": assignment.name,
                    "due": due_date,
                    "submitted": submitted,
                    "submitted_at": submitted_at,
                    "status": submission_status
                })

        assignments_list.sort(
            key=lambda x: x["due"]
        )

        return assignments_list

    except Exception as e:
        messagebox.showerror(
            "Canvas Connection Error",
            f"Could not connect to Canvas.\n\n{e}"
        )
        return []


# ============================================================
# WINDOW
# ============================================================

root = tk.Tk()

root.title(
    "📚 Canvas Homework Dashboard"
)

root.geometry(
    "1100x750"
)

root.minsize(
    850,
    650
)

BG_COLOR = "#f5f7fb"
CARD_COLOR = "#ffffff"
TEXT_COLOR = "#1f2937"
SECONDARY_TEXT = "#6b7280"

BLUE = "#3b82f6"
RED = "#ef4444"
ORANGE = "#f59e0b"
GREEN = "#22c55e"

root.configure(
    bg=BG_COLOR
)


# ============================================================
# HEADER
# ============================================================

header = tk.Frame(
    root,
    bg=BLUE,
    height=100
)

header.pack(
    fill="x"
)

header.pack_propagate(False)


title = tk.Label(
    header,
    text="📚 Canvas Homework Dashboard",
    font=("Segoe UI", 24, "bold"),
    bg=BLUE,
    fg="white"
)

title.pack(
    side="left",
    padx=30
)


subtitle = tk.Label(
    header,
    text="Stay on top of your assignments",
    font=("Segoe UI", 11),
    bg=BLUE,
    fg="#dbeafe"
)

subtitle.pack(
    side="left",
    pady=(35, 0)
)


# ============================================================
# SUMMARY CARDS
# ============================================================

summary_frame = tk.Frame(
    root,
    bg=BG_COLOR
)

summary_frame.pack(
    fill="x",
    padx=25,
    pady=20
)


def create_summary_card(
    parent,
    title_text,
    value_text,
    color
):
    card = tk.Frame(
        parent,
        bg=CARD_COLOR,
        height=95
    )

    card.pack(
        side="left",
        padx=7,
        fill="x",
        expand=True
    )

    card.pack_propagate(False)

    value = tk.Label(
        card,
        text=value_text,
        font=("Segoe UI", 24, "bold"),
        fg=color,
        bg=CARD_COLOR
    )

    value.pack(
        pady=(10, 0)
    )

    label = tk.Label(
        card,
        text=title_text,
        font=("Segoe UI", 10),
        fg=SECONDARY_TEXT,
        bg=CARD_COLOR
    )

    label.pack()

    return value


total_label = create_summary_card(
    summary_frame,
    "Total Assignments",
    "0",
    BLUE
)


urgent_label = create_summary_card(
    summary_frame,
    "Due Within 48 Hours",
    "0",
    RED
)


week_label = create_summary_card(
    summary_frame,
    "Due This Week",
    "0",
    ORANGE
)


turned_in_label = create_summary_card(
    summary_frame,
    "Turned In This Week",
    "0",
    GREEN
)


# ============================================================
# WEEKLY PROGRESS
# ============================================================

progress_card = tk.Frame(
    root,
    bg=CARD_COLOR
)

progress_card.pack(
    fill="x",
    padx=32,
    pady=(0, 15)
)


progress_title = tk.Label(
    progress_card,
    text="📊 This Week's Progress",
    font=("Segoe UI", 14, "bold"),
    bg=CARD_COLOR,
    fg=TEXT_COLOR
)

progress_title.pack(
    anchor="w",
    padx=20,
    pady=(15, 3)
)


progress_text = tk.Label(
    progress_card,
    text="0 / 0 assignments turned in",
    font=("Segoe UI", 10),
    bg=CARD_COLOR,
    fg=SECONDARY_TEXT
)

progress_text.pack(
    anchor="w",
    padx=20
)


progress = ttk.Progressbar(
    progress_card,
    orient="horizontal",
    mode="determinate",
    maximum=100
)

progress.pack(
    fill="x",
    padx=20,
    pady=12
)


# ============================================================
# SEARCH + REFRESH
# ============================================================

control_frame = tk.Frame(
    root,
    bg=BG_COLOR
)

control_frame.pack(
    fill="x",
    padx=30,
    pady=(0, 10)
)


search_var = tk.StringVar()


search_box = tk.Entry(
    control_frame,
    textvariable=search_var,
    font=("Segoe UI", 11),
    relief="solid",
    bd=1
)

search_box.pack(
    side="left",
    fill="x",
    expand=True,
    ipady=8
)

search_box.insert(
    0,
    "🔍 Search assignments..."
)


def clear_search(event):
    if search_box.get() == "🔍 Search assignments...":
        search_box.delete(
            0,
            tk.END
        )


search_box.bind(
    "<FocusIn>",
    clear_search
)


refresh_button = tk.Button(
    control_frame,
    text="🔄 Refresh",
    font=("Segoe UI", 10, "bold"),
    bg=BLUE,
    fg="white",
    relief="flat",
    padx=20,
    pady=8
)

refresh_button.pack(
    side="right",
    padx=(10, 0)
)


# ============================================================
# ASSIGNMENT DISPLAY
# ============================================================

container = tk.Frame(
    root,
    bg=BG_COLOR
)

container.pack(
    fill="both",
    expand=True,
    padx=25,
    pady=10
)


canvas_widget = tk.Canvas(
    container,
    bg=BG_COLOR,
    highlightthickness=0
)


scrollbar = ttk.Scrollbar(
    container,
    orient="vertical",
    command=canvas_widget.yview
)


assignment_frame = tk.Frame(
    canvas_widget,
    bg=BG_COLOR
)


assignment_frame.bind(
    "<Configure>",
    lambda e:
    canvas_widget.configure(
        scrollregion=canvas_widget.bbox(
            "all"
        )
    )
)


canvas_widget.create_window(
    (0, 0),
    window=assignment_frame,
    anchor="nw"
)


canvas_widget.configure(
    yscrollcommand=scrollbar.set
)


canvas_widget.pack(
    side="left",
    fill="both",
    expand=True
)


scrollbar.pack(
    side="right",
    fill="y"
)


# ============================================================
# CREATE ASSIGNMENT CARD
# ============================================================

def create_assignment_card(
    parent,
    assignment
):
    due = assignment["due"]

    now = datetime.now(
        timezone.utc
    )

    time_remaining = due - now

    # ------------------------------------------------
    # STATUS
    # ------------------------------------------------

    if assignment["submitted"]:
        status = "✅ TURNED IN"
        status_color = GREEN

    elif time_remaining.total_seconds() < 0:
        status = "🔴 OVERDUE"
        status_color = RED

    elif time_remaining <= timedelta(hours=48):
        status = "⚠ DUE SOON"
        status_color = RED

    elif time_remaining <= timedelta(days=7):
        status = "📅 THIS WEEK"
        status_color = ORANGE

    else:
        status = "UPCOMING"
        status_color = GREEN

    # ------------------------------------------------
    # CARD
    # ------------------------------------------------

    card = tk.Frame(
        parent,
        bg=CARD_COLOR,
        padx=20,
        pady=15
    )

    card.pack(
        fill="x",
        pady=6
    )

    # ------------------------------------------------
    # ASSIGNMENT NAME
    # ------------------------------------------------

    name = tk.Label(
        card,
        text=assignment["name"],
        font=("Segoe UI", 13, "bold"),
        bg=CARD_COLOR,
        fg=TEXT_COLOR,
        anchor="w"
    )

    name.pack(
        fill="x"
    )

    # ------------------------------------------------
    # COURSE
    # ------------------------------------------------

    course = tk.Label(
        card,
        text=f"📚 {assignment['course']}",
        font=("Segoe UI", 10),
        bg=CARD_COLOR,
        fg=SECONDARY_TEXT,
        anchor="w"
    )

    course.pack(
        fill="x",
        pady=(5, 0)
    )

    # ------------------------------------------------
    # DUE DATE
    # ------------------------------------------------

    local_due = due.astimezone()

    due_text = local_due.strftime(
        "%A, %B %d, %Y at %I:%M %p"
    )

    due_label = tk.Label(
        card,
        text=f"📅 Due: {due_text}",
        font=("Segoe UI", 10),
        bg=CARD_COLOR,
        fg=TEXT_COLOR,
        anchor="w"
    )

    due_label.pack(
        fill="x",
        pady=(5, 0)
    )

    # ------------------------------------------------
    # SUBMISSION INFORMATION
    # ------------------------------------------------

    if assignment["submitted"]:
        submitted_at = assignment[
            "submitted_at"
        ]

        if submitted_at:
            try:
                submitted_date = datetime.fromisoformat(
                    submitted_at.replace(
                        "Z",
                        "+00:00"
                    )
                )

                submitted_local = (
                    submitted_date.astimezone()
                )

                submitted_text = (
                    "Submitted "
                    + submitted_local.strftime(
                        "%A, %B %d at %I:%M %p"
                    )
                )

            except Exception:
                submitted_text = "Submitted"

        else:
            submitted_text = "Submitted"

        submission_label = tk.Label(
            card,
            text=f"✓ {submitted_text}",
            font=("Segoe UI", 10, "bold"),
            bg=CARD_COLOR,
            fg=GREEN,
            anchor="w"
        )

        submission_label.pack(
            fill="x",
            pady=(5, 0)
        )

    else:
        submission_label = tk.Label(
            card,
            text="✗ Not turned in",
            font=("Segoe UI", 10, "bold"),
            bg=CARD_COLOR,
            fg=RED,
            anchor="w"
        )

        submission_label.pack(
            fill="x",
            pady=(5, 0)
        )

    # ------------------------------------------------
    # STATUS BADGE
    # ------------------------------------------------

    status_label = tk.Label(
        card,
        text=status,
        font=("Segoe UI", 9, "bold"),
        bg=status_color,
        fg="white",
        padx=10,
        pady=4
    )

    status_label.pack(
        anchor="w",
        pady=(8, 0)
    )


# ============================================================
# UPDATE DISPLAY
# ============================================================

def update_display(*args):
    search = search_var.get().lower()

    if search == "🔍 search assignments...":
        search = ""

    # Clear cards
    for widget in assignment_frame.winfo_children():
        widget.destroy()

    # Filter
    filtered = []

    for assignment in all_assignments:
        if (
            search in assignment["name"].lower()
            or search in assignment["course"].lower()
        ):
            filtered.append(
                assignment
            )

    # ========================================================
    # CURRENT WEEK
    # ========================================================

    today = datetime.now(
        timezone.utc
    ).date()

    monday = today - timedelta(
        days=today.weekday()
    )

    sunday = monday + timedelta(
        days=6
    )

    this_week = []

    for assignment in all_assignments:
        due_date = assignment[
            "due"
        ].astimezone().date()

        if monday <= due_date <= sunday:
            this_week.append(
                assignment
            )

    # ========================================================
    # STATISTICS
    # ========================================================

    now = datetime.now(
        timezone.utc
    )

    total = len(
        all_assignments
    )

    urgent = sum(
        1
        for a in all_assignments
        if (
            not a["submitted"]
            and now <= a["due"]
            <= now + timedelta(hours=48)
        )
    )

    week_count = len(
        this_week
    )

    turned_in = sum(
        1
        for a in this_week
        if a["submitted"]
    )

    total_label.config(
        text=str(total)
    )

    urgent_label.config(
        text=str(urgent)
    )

    week_label.config(
        text=str(week_count)
    )

    turned_in_label.config(
        text=f"{turned_in}/{week_count}"
    )

    # ========================================================
    # PROGRESS
    # ========================================================

    if week_count > 0:
        percentage = (
            turned_in
            / week_count
            * 100
        )
    else:
        percentage = 0

    progress["value"] = percentage

    progress_text.config(
        text=(
            f"{turned_in} / {week_count} "
            f"assignments turned in "
            f"({percentage:.0f}%)"
        )
    )

    # ========================================================
    # WEEKLY SECTION
    # ========================================================

    if not this_week:
        weekly_title = tk.Label(
            assignment_frame,
            text="📅 No assignments due this week",
            font=("Segoe UI", 15, "bold"),
            bg=BG_COLOR,
            fg=SECONDARY_TEXT
        )

        weekly_title.pack(
            pady=30
        )

    else:
        weekly_title = tk.Label(
            assignment_frame,
            text="📅 THIS WEEK",
            font=("Segoe UI", 16, "bold"),
            bg=BG_COLOR,
            fg=TEXT_COLOR,
            anchor="w"
        )

        weekly_title.pack(
            fill="x",
            pady=(5, 10)
        )

        for assignment in this_week:
            create_assignment_card(
                assignment_frame,
                assignment
            )

    # ========================================================
    # OTHER UPCOMING ASSIGNMENTS
    # ========================================================

    other_assignments = [
        a
        for a in filtered
        if a not in this_week
    ]

    if other_assignments:
        upcoming_title = tk.Label(
            assignment_frame,
            text="📚 UPCOMING",
            font=("Segoe UI", 16, "bold"),
            bg=BG_COLOR,
            fg=TEXT_COLOR,
            anchor="w"
        )

        upcoming_title.pack(
            fill="x",
            pady=(20, 10)
        )

        for assignment in other_assignments:
            create_assignment_card(
                assignment_frame,
                assignment
            )


# ============================================================
# LOAD
# ============================================================

def load_assignments():
    refresh_button.config(
        text="⏳ Loading...",
        state="disabled"
    )

    root.update()

    global all_assignments

    all_assignments = get_assignments()

    refresh_button.config(
        text="🔄 Refresh",
        state="normal"
    )

    update_display()


# ============================================================
# SEARCH
# ============================================================

search_var.trace_add(
    "write",
    update_display
)


# ============================================================
# REFRESH BUTTON
# ============================================================

refresh_button.config(
    command=load_assignments
)


# ============================================================
# START APPLICATION
# ============================================================

load_assignments()

root.mainloop()