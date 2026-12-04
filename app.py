import os
from functools import wraps
from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-in-production")

VALID_SHIFTS = {"ALL", "MORNING", "AFTERNOON", "EVENING"}
VALID_HABIT_TYPES = {"regular", "negative", "todo"}


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped_view


def execute_query(query, params=(), fetch=None, commit=False):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            result = None
            if fetch == "one":
                result = cursor.fetchone()
            elif fetch == "all":
                result = cursor.fetchall()
        if commit:
            conn.commit()
        return result
    finally:
        conn.close()


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            return "Please enter both email and password", 400

        user = execute_query(
            "SELECT user_id, password_hash FROM users WHERE LOWER(email) = %s",
            (email,),
            fetch="one",
        )

        if user and check_password_hash(user[1], password):
            session.clear()
            session["user_id"] = user[0]
            return redirect(url_for("dashboard"))

        return "Invalid email or password", 401

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not name or not email or not password:
            return "All fields are required", 400

        existing = execute_query(
            "SELECT user_id FROM users WHERE LOWER(email) = %s",
            (email,),
            fetch="one",
        )
        if existing:
            return "Email already registered", 409

        password_hash = generate_password_hash(password)
        execute_query(
            "INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
            (name, email, password_hash),
            commit=True,
        )

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/onboarding", methods=["GET", "POST"])
@login_required
def onboarding():
    user_id = session["user_id"]

    if request.method == "POST":
        wakeup = (request.form.get("wakeup_time") or "").strip()
        end_day = (request.form.get("end_day_time") or "").strip()
        target = (request.form.get("target") or "").strip()
        first_habit = (request.form.get("first_habit") or "").strip()

        if not wakeup or not end_day or not target or not first_habit:
            return "All fields are required", 400

        execute_query(
            """
            INSERT INTO user_onboarding (user_id, wakeup_time, end_day_time, target, first_habit)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE SET
                wakeup_time = EXCLUDED.wakeup_time,
                end_day_time = EXCLUDED.end_day_time,
                target = EXCLUDED.target,
                first_habit = EXCLUDED.first_habit
            """,
            (user_id, wakeup, end_day, target, first_habit),
            commit=True,
        )

        return redirect(url_for("dashboard"))

    return render_template("onboarding.html")


@app.route("/add-habit", methods=["POST"])
@login_required
def add_habit():
    data = request.get_json(silent=True) or request.form

    habit_name = (data.get("habit_name") or "").strip()
    habit_type = (data.get("habit_type") or "regular").strip().lower()
    shift = (data.get("shift") or "ALL").strip().upper()

    if not habit_name:
        return {"error": "Habit name is required"}, 400

    if habit_type not in VALID_HABIT_TYPES:
        habit_type = "regular"

    if shift not in VALID_SHIFTS:
        shift = "ALL"

    execute_query(
        """
        INSERT INTO habits (user_id, habit_name, habit_type, shift)
        VALUES (%s, %s, %s, %s)
        """,
        (session["user_id"], habit_name, habit_type, shift),
        commit=True,
    )

    if request.is_json:
        return {"status": "ok", "redirect": url_for("dashboard", shift=shift)}, 200

    return redirect(url_for("dashboard", shift=shift))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    active_shift = (request.args.get("shift") or "ALL").upper()
    if active_shift not in VALID_SHIFTS:
        active_shift = "ALL"

    user = execute_query(
        "SELECT full_name FROM users WHERE user_id = %s",
        (user_id,),
        fetch="one",
    )
    if not user:
        session.clear()
        return redirect(url_for("login"))

    onboarding_row = execute_query(
        """
        SELECT wakeup_time, end_day_time, target, first_habit
        FROM user_onboarding
        WHERE user_id = %s
        """,
        (user_id,),
        fetch="one",
    )
    if not onboarding_row:
        return redirect(url_for("onboarding"))

    if active_shift == "ALL":
        habit_rows = execute_query(
            """
            SELECT habit_id, habit_name, habit_type, shift
            FROM habits
            WHERE user_id = %s
            ORDER BY habit_id DESC
            """,
            (user_id,),
            fetch="all",
        )
    else:
        habit_rows = execute_query(
            """
            SELECT habit_id, habit_name, habit_type, shift
            FROM habits
            WHERE user_id = %s AND shift IN (%s, 'ALL')
            ORDER BY habit_id DESC
            """,
            (user_id, active_shift),
            fetch="all",
        )

    habits_list = [
        {"id": row[0], "name": row[1], "type": row[2], "shift": row[3]}
        for row in (habit_rows or [])
    ]

    user_data = {
        "full_name": user[0],
        "wakeup_time": onboarding_row[0],
        "end_day_time": onboarding_row[1],
        "target": onboarding_row[2],
        "first_habit": onboarding_row[3],
    }

    return render_template(
        "dashboard.html",
        data=user_data,
        habits=habits_list,
        active_shift=active_shift,
    )


@app.route("/create-habit")
@login_required
def create_habit():
    return render_template("create_habit.html")


@app.route("/select-shift", methods=["GET", "POST"])
@login_required
def select_shift():
    if request.method == "POST":
        habit_name = (request.form.get("habit_name") or "").strip()
        habit_type = (request.form.get("habit_type") or "regular").strip().lower()
        shift = (request.form.get("shift") or "ALL").upper()

        if not habit_name:
            return "Habit name is required", 400
        if habit_type not in VALID_HABIT_TYPES:
            habit_type = "regular"
        if shift not in VALID_SHIFTS:
            shift = "ALL"

        execute_query(
            """
            INSERT INTO habits (user_id, habit_name, habit_type, shift)
            VALUES (%s, %s, %s, %s)
            """,
            (session["user_id"], habit_name, habit_type, shift),
            commit=True,
        )

        return redirect(url_for("dashboard", shift=shift))

    habit_name = (request.args.get("habit") or "").strip()
    habit_type = (request.args.get("type") or "regular").strip().lower()
    if habit_type not in VALID_HABIT_TYPES:
        habit_type = "regular"

    if not habit_name:
        return redirect(url_for("create_habit"))

    return render_template(
        "add_habit.html",
        habit_name=habit_name,
        habit_type=habit_type,
    )


@app.route("/save_habit_plan", methods=["POST"])
@login_required
def save_habit_plan():
    habit_name = (request.form.get("habit_name") or "").strip()
    habit_time = (request.form.get("habit_time") or "").strip()

    if not habit_name or not habit_time:
        return "Please provide habit name and time", 400

    execute_query(
        "INSERT INTO habit_plans (user_id, habit_name, habit_time) VALUES (%s, %s, %s)",
        (session["user_id"], habit_name, habit_time),
        commit=True,
    )

    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)