from flask import Flask, render_template, request, jsonify, redirect, session
from database import databaseManager
import random
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timedelta
import io
import csv

app = Flask(__name__)
db = databaseManager()
print(db.create_connection("quran.db"))
db.create_tables()
rukus = db.find_all_rukus(para=1)
current_para = 1
current_ruku = 1
app.secret_key = "quran_hifz"
this_user_id=1
user_id=0
labels = ["MANZIL", "SABAQ", "SABQEE", "REVISION", "TEST_PREP", "TEST"]

def ensure_admin_exists():
    admin = db.find_user(user_id=1)
    if not admin:
        db.add_user(
            email="akhtarhasan2005@gmail.com",
            name="Hasan Akhtar",
            password=generate_password_hash("Admin123!"),
        )

@app.route("/check_admin")
def check_if_admin_logged_in():
    if session["user_id"] == 1:
        session["is_admin_user"] = True
        print("User is admin!")
    else:
        session["is_admin_user"] = False
        print("User is not admin")
    return redirect("/")

def parse_session_date(date_string):
    # Try ISO first
    try:
        return datetime.strptime(date_string, "%Y-%m-%d").date()
    except ValueError:
        pass

    # Try DD-MM-YYYY
    try:
        return datetime.strptime(date_string, "%d-%m-%Y").date()
    except ValueError:
        pass

    raise ValueError(f"Unrecognized date format: {date_string}")

def calculate_streaks():
    sessions = sorted(
        db.find_all_sessions(user_id=1),
        key=lambda s: parse_session_date(s[2])
    )

    dates = [
        parse_session_date(s[2])
        for s in sessions
    ]

    longest_streak = 0
    current_streak = 0

    if dates:
        longest_streak = 1
        current_streak = 0

        for i in range(1, len(dates)):
            if dates[i] == dates[i-1] + timedelta(days=1):
                current_streak += 1
                longest_streak = max(longest_streak, current_streak)
            else:
                current_streak = 0

    return longest_streak, current_streak

def calculate_days_since():
    sessions = sorted(
        db.find_all_sessions(user_id=this_user_id),
        key=lambda s: parse_session_date(s[2])
    )

    dates = [
        parse_session_date(s[2])
        for s in sessions
    ]

    days_since_last_session = 0

    if dates:
        days_since_last_session = (date.today() - dates[-1]).days
    else:
        days_since_last_session = None

    return days_since_last_session

def generate_dashboard_stats():
    sessions = db.find_all_sessions(user_id=this_user_id)
    tests = []
    total_ayat = 0
    total_rukus = 0
    earliest_para = 30
    latest_para = 1
    total_paras = 0
    longest_streak, current_streak = calculate_streaks()
    days_since_last_session = calculate_days_since()
    for session in sessions:
        if session[3].lower() == "test":
            tests.append(session)
            sessions.remove(session)
        start_ayah = db.find_ayah(ayah_number=session[6], surah_id=session[5])
        end_ayah = db.find_ayah(ayah_number=session[9], surah_id=session[8])
        total_ayat += (end_ayah[0] - start_ayah[0]) + 1
        total_rukus += (session[7] - session[4]) + 1
        start_ruku = db.find_ruku(ruku_id=session[4])
        end_ruku = db.find_ruku(ruku_id=session[7])
        if start_ruku[2] < earliest_para:
            earliest_para = start_ruku[2]
        if end_ruku[2] < earliest_para:
            earliest_para = end_ruku[2]
        if start_ruku[2] > latest_para:
            latest_para = start_ruku[2]
        if end_ruku[2] > latest_para:
            latest_para = end_ruku[2]
    print(f"""Statistics for user {this_user_id}:
Total sessions: {len(sessions)},
Total Ayat Covered: {total_ayat},
Total Rukus Covered: {total_rukus},
Total Paras Covered: {total_paras},
Longest Memorisation streak: {longest_streak},
Current Memorisation streak: {current_streak},
Total tests: {len(tests)},
Days since your last session: {days_since_last_session}
""")
    total_paras = (latest_para - earliest_para) + 1
    return [len(sessions), total_ayat, total_rukus, total_paras,
    longest_streak, current_streak, len(tests), days_since_last_session]

ensure_admin_exists()

@app.route("/")
def dashboard():
    if "user_id" not in session:
        session["user_id"] = 1
    # 0=number of sessions, 1=total ayat, 2=total rukus, 3=total paras,
    # 4=longest streak, 5=current streak, 6=number of tests, 7=days since last session
    dashboard_stats = generate_dashboard_stats()
    recent_sessions = db.find_recent_sessions(user_id=1)
    sessions = []
    #required: Date(2), Label(3), Surah(5), Para(4), Start Ruku(7), End Ruku(8), Start Ayah(6), End Ayah(9)
    for this_session in recent_sessions:
        start_ruku = db.find_ruku(this_session[4])
        end_ruku = db.find_ruku(this_session[7])
        para = start_ruku[2]
        sessions.append([this_session[0], this_session[1], this_session[2], this_session[3],
         para, this_session[5], this_session[6], start_ruku[6], end_ruku[6], this_session[9]])
    #required: Date(2), Start Para(3), End Para(7), Start Ruku(4), End Ruku(5), Start Ayah(6), End Ayah(9)
    recent_tests = db.find_recent_tests(user_id=1)
    tests = []
    for test in recent_tests:
        start_ruku = db.find_ruku(test[4])
        end_ruku = db.find_ruku(test[7])
        end_ayah = end_ruku[5]
        start_para = start_ruku[2]
        end_para = end_ruku[2]
        tests.append([test[0], test[1], test[2], start_para, start_ruku[6],
                      end_ruku[6], test[6], end_para, test[8], end_ayah])
    return render_template(
        "base.html",
        title="Dashboard",
        stats=dashboard_stats,
        recent_sessions=sessions,
        recent_tests=tests,
    )

# ---------------------------
# PRACTICE MODE
# ---------------------------
@app.route("/hifz/practice", methods=["GET", "POST"])
def hifz_practice():
    # Initialise if first visit
    if "practice_para" not in session:
        session["practice_para"] = 1
        session["practice_ruku"] = 1
    if "user_id" not in session:
        session["user_id"] = 1

    # Handle form submission (user selects range)
    if request.method == "POST":
        start_para = int(request.form.get("start_para"))
        start_ruku = int(request.form.get("start_ruku"))
        this_start_ruku = db.find_ruku(para_number=start_para, para_ruku=start_ruku)
        start_ayah = this_start_ruku[3]
        end_para = int(request.form.get("end_para"))
        end_ruku = int(request.form.get("end_ruku"))
        this_end_ruku = db.find_ruku(para_number=end_para, para_ruku=end_ruku)
        end_ayah = this_end_ruku[5]

        # Save starting point
        session["practice_para"] = start_para
        session["practice_ruku"] = start_ruku

        # Save practice session to database
        db.create_hifz_session(
            user_id=session["user_id"],
            label="PRACTICE",
            start_ruku=this_start_ruku[0],
            start_para=start_para,
            start_surah_id=this_start_ruku[1],
            start_ayah_number=start_ayah,
            end_ruku=this_end_ruku[0],
            end_para=end_para,
            end_surah_id=this_end_ruku[1],
            end_ayah_number=end_ayah
        )

        return redirect("/hifz/practice")

    # Handle navigation buttons
    nav = request.args.get("nav")
    if nav == "next":
        session["practice_ruku"] += 1
    elif nav == "prev" and session["practice_ruku"] > 1:
        session["practice_ruku"] -= 1

    # Fetch ayat for current ruku
    para = session["practice_para"]
    ruku = session["practice_ruku"]

    ayat = db.find_all_ayat(para=para, ruku_number=ruku)
    rukus = db.find_all_rukus(para=para)

    return render_template("practice.html",ayat=ayat,para=para,
        ruku=ruku,rukus=rukus,planner_mode=False,nav_base="/hifz/practice")

@app.route("/hifz/practice/planner")
def hifz_practice_planner():
    # Initialise if first visit
    if "user_id" not in session:
        session["user_id"] = 1
    if "planner_ruku_index" not in session:
        session["planner_ruku_index"] = 0

    today = date.today()
    generated_date = parse_session_date(session["practice_plan_start_date"])
    planner_day = (today - generated_date).days + 1
    todays_rukus = session["practice_plan"]["Day " + str(planner_day)]
    start_ruku = todays_rukus[0]
    end_ruku = todays_rukus[-1]
    start_para = start_ruku[2]
    session["practice_ruku"] = start_ruku[6]
    session["practice_para"] = start_para

    # Handle navigation buttons
    nav = request.args.get("nav")
    if nav == "next":
        if session["planner_ruku_index"] == len(todays_rukus) - 1:
            return render_template("planner_complete.html",
            planner_day=planner_day,total_days=len(session["practice_plan"]))
        session["planner_ruku_index"] += 1

    elif nav == "prev":
        if session["planner_ruku_index"] > 0:
            session["planner_ruku_index"] -= 1

    # Fetch ayat for current ruku
    current_ruku = todays_rukus[session["planner_ruku_index"]]
    para = current_ruku[2]
    ruku = current_ruku[6]
    #print(f"Para: {para}, Ruku: {ruku}")

    ayat = db.find_all_ayat(ruku_number=current_ruku[0])
    #print(ayat)
    rukus = db.find_all_rukus(para=para)

    return render_template("practice.html",ayat=ayat,
            para=para,ruku=ruku,rukus=rukus,planner_mode=True,
            planner_day=planner_day,planner_position=session["planner_ruku_index"] + 1,
            planner_total=len(todays_rukus),nav_base="/hifz/practice/planner")

# ---------------------------
# HIFZ ENTRY
# ---------------------------
@app.route("/hifz/new", methods=["GET", "POST"])
def hifz_new():
    global rukus
    surahs = db.get_all_from_table("surah")
    if "user_id" not in session:
        session["user_id"] = 1

    if request.method == "POST":

        start_ayah = request.form.get("start_ayah")
        ayah_number = start_ayah if start_ayah else 0
        this_user_id = session["user_id"] if session["user_id"] != 0 else 1
        
        db.create_hifz_session(
            user_id=this_user_id,
            session_date=request.form["date"],
            label=request.form["label"],
            start_ruku=request.form["start_ruku"],
            start_para=request.form["start_para"],
            start_surah_id=request.form["start_surah"],
            start_ayah_number=ayah_number,
            end_ruku=request.form["end_ruku"],
            end_para=request.form["end_para"],
            end_surah_id=request.form["end_surah"],
            end_ayah_number=request.form["end_ayah"]
        )
        
        return redirect("/")

    return render_template("hifz_new.html", surahs=surahs, rukus=rukus)

# ---------------------------
# EXPORT SESSIONS
# ---------------------------
from io import StringIO, BytesIO
import csv
from fpdf import FPDF
from flask import send_file

@app.route("/export", methods=["GET", "POST"])
def export():
    if "user_id" not in session:
        session["user_id"] = 1
    this_user_id = session["user_id"]

    if request.method == "POST":
        export_option = request.form.get("export_type")
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")

        # Fetch sessions
        sessions = sorted(
            db.find_all_sessions(user_id=this_user_id),
            key=lambda s: parse_session_date(s[2])
        )

        # Filter by date range
        start = parse_session_date(start_date)
        end = parse_session_date(end_date)

        filtered = [
            s for s in sessions
            if start <= parse_session_date(s[2]) <= end
        ]

        # -------------------------
        # CSV EXPORT
        # -------------------------
        if export_option == "csv":
            output = StringIO()
            writer = csv.writer(output)

            writer.writerow([
                "Date", "Label", "Start Ruku", "Start Surah", "Start Ayah",
                "End Ruku", "End Surah", "End Ayah"
            ])

            for s in filtered:
                print(s)
                writer.writerow([
                    s[2], s[3], s[4], s[5], s[6], s[7], s[8], s[9]
                ])

            output.seek(0)
            return send_file(
                BytesIO(output.getvalue().encode()),
                mimetype="text/csv",
                as_attachment=True,
                download_name="hifz_export.csv"
            )

        # -------------------------
        # -------------------------
        # PDF EXPORT
        # -------------------------
        if export_option == "pdf":
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)

            pdf.cell(200, 10, txt="Hifz Sessions Export", ln=True)

            for s in filtered:
                line = (
                    f"{s[2]} | {s[3]} | "
                    f"Ruku {s[4]} -> {s[7]}, "
                    f"Ayah {s[6]} -> {s[9]}"
                )
                pdf.cell(200, 10, txt=line, ln=True)

            pdf_bytes = pdf.output(dest='S').encode('latin-1')
            pdf_stream = BytesIO(pdf_bytes)

            return send_file(
                pdf_stream,
                mimetype="application/pdf",
                as_attachment=True,
                download_name="hifz_export.pdf"
            )

        return redirect("/")

    return render_template("export.html")

# ---------------------------
# IMPORT SESSIONS
# ---------------------------
@app.route("/import", methods=["GET", "POST"])
def import_sessions():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        uploaded_file = request.files["session_file"]

        successful = 0
        failed = 0
        error_list = []

        stream = io.StringIO(uploaded_file.stream.read().decode("utf-8"))

        reader = csv.reader(stream)

        next(reader, None)

        for row in reader:
            valid_import, details, errors = process_import(row)

            if valid_import:
                successful += 1

                db.create_hifz_session(
                    user_id=session["user_id"],
                    label=details[1],
                    start_ruku=db.find_ruku(ruku_id=details[2])[6],
                    start_para=db.find_ruku(ruku_id=details[2])[2],
                    start_surah_id=details[3],
                    start_ayah_number=details[4],
                    end_ruku=db.find_ruku(ruku_id=details[5])[6],
                    end_para=db.find_ruku(ruku_id=details[5])[2],
                    end_surah_id=details[6],
                    end_ayah_number=details[7],
                    session_date=details[0]
                )

            else:
                failed += 1
                error_list.append(errors)

        import_results = {
            "successful": successful,
            "failed": failed,
            "errors": error_list
        }

        return render_template(
            "import.html",
            import_results=import_results
        )

    return render_template("import.html")

def process_import(row):
    global labels
    errors = []
    try:
        # Extract values
        date_string = row[0].strip()
        label = row[1].strip().upper()

        start_ruku = int(row[2])
        start_surah = int(row[3])
        start_ayah = int(row[4])

        end_ruku = int(row[5])
        end_surah = int(row[6])
        end_ayah = int(row[7])

        # Validate date
        parsed_date = parse_session_date(date_string)

        if label not in labels:
            errors.append(f"Invalid label: {label}")

        # Validate start ruku
        if db.find_ruku(ruku_id=start_ruku) is None:
            errors.append(f"Invalid start ruku: {start_ruku}")

        # Validate end ruku
        if db.find_ruku(ruku_id=end_ruku) is None:
            errors.append(f"Invalid end ruku: {end_ruku}")

        # Build result list
        details = [
            parsed_date,
            label,
            start_ruku,
            start_surah,
            start_ayah,
            end_ruku,
            end_surah,
            end_ayah
        ]

        if len(errors) > 0:
            raise ValueError(','.join(errors))

        return True, details, errors

    except Exception as e:
        print(f"Import error(s) processing row {row}: {e}")
        return False, [], errors

# ---------------------------
# API: AYAH LIST FOR SURAH
# ---------------------------
@app.route("/api/surah/<int:this_surah_id>/ayat")
def api_surah_ayat(this_surah_id):
    ayat = db.find_all_ayat(surah_id=this_surah_id)
    return jsonify([{"ayah_number": a[2]} for a in ayat])

# ---------------------------
# API: AYAH LIST FOR PARA
# ---------------------------
@app.route("/api/para/<int:this_para>/ayat")
def api_para_ayat(this_para):
    ayat = db.find_all_ayat(para=this_para)
    return jsonify([{"ayah_number": a[2]} for a in ayat])

# ---------------------------
# API: AYAH LIST FOR RUKU
# ---------------------------
@app.route("/api/ruku/<int:this_ruku>/para/<int:this_para>/ayat")
def api_ruku_ayat(this_ruku, this_para):
    ayat = db.find_all_ayat(ruku_number=this_ruku, para=this_para)
    return jsonify([{"ayah_number": a[2]} for a in ayat])

# ---------------------------
# API: RUKU LIST FOR PARA
# ---------------------------
@app.route("/api/para/<int:this_para>/rukus")
def api_para_ruku(this_para):
    rukus = db.find_all_rukus(para=this_para)
    return jsonify([{"ruku_number": r[6]} for r in rukus])

# ---------------------------
# API: RUKU LIST FOR SURAH
# ---------------------------
@app.route("/api/surah/<int:this_surah_id>/rukus")
def api_surah_ruku(this_surah_id):
    rukus = db.find_all_rukus(surah_id=this_surah_id)
    return jsonify([{"ruku_number": r[7]} for r in rukus])

# ---------------------------
# TEST GENERATOR
# ---------------------------
@app.route("/tests", methods=["GET", "POST"])
def tests():
    if "user_id" not in session:
        session["user_id"] = 1
    test_ayahs = []

    if request.method == "POST":
        from_para = int(request.form["from_para"])
        to_para = int(request.form["to_para"])
        from_ruku = int(request.form["start_ruku"])
        to_ruku = int(request.form["end_ruku"])
        test_rukus = []
        start_ruku = db.find_ruku(para_number=from_para, para_ruku=from_ruku)
        end_ruku = db.find_ruku(para_number=to_para, para_ruku=to_ruku)

        test_rukus = set() #avoid duplicates

        while len(test_rukus) < 5: #5 rukus standard for a test
            #generate using id of each ruku as start and end points
            random_ruku = random.randint(start_ruku[0], end_ruku[0])
            test_rukus.add(random_ruku)

        test_rukus = list(test_rukus) #convert set back to for usage with html page

        db.create_hifz_session(user_id=session["user_id"], label="TEST", start_ruku=from_ruku, start_para=from_para,
                               start_surah_id=start_ruku[1], start_ayah_number=start_ruku[3], end_ruku=to_ruku,
                               end_para=to_para, end_surah_id=end_ruku[1], end_ayah_number=end_ruku[3])

        for ruku in test_rukus:
            test_ruku = db.find_ruku(ruku_id=ruku)
            start_ayah = db.find_ayah(ayah_number=test_ruku[3], surah_id=test_ruku[1])
            test_ayahs.append(start_ayah)

    return render_template("tests.html", test_ayahs=test_ayahs)

# ---------------------------
# HIFZ PLANNER
# ---------------------------
@app.route("/hifz/planner", methods=["GET", "POST"])
def hifz_planner():
    if "user_id" not in session:
        session["user_id"] = 1
    user_sessions = db.find_all_sessions(user_id=session["user_id"])
    calculated_plan = []

    if request.method == "POST":
        plan_type = request.form["plan_type"]
        days = int(request.form["days"])
        percentage_coverage = int(request.form["coverage"])

        calculated_plan = generate_plan(user_sessions, plan_type, days, percentage_coverage)
        print(calculated_plan)

        session["practice_plan"] = calculated_plan
        session["practice_plan_start_date"] = date.today().isoformat()

    return render_template("planner.html", plan=calculated_plan)

def generate_plan(user_sessions, plan_type, days, coverage):
    calculated_plan = {}
    today = date.today()
    new_sessions = filter_and_order_sessions(user_sessions, to_filter=["All"], to_remove=["TEST", "PRACTICE"])
    rukus_covered = []
    rukus_range = []
    for user_session in new_sessions:
#         print(user_session)
         rukus_range = range(user_session[4], user_session[7]+1)
#         print(rukus_range)
         rukus_covered.extend(rukus_range)
    rukus_covered = set(rukus_covered)
    rukus_covered = sorted(list(rukus_covered))
#    print("Amount of rukus covered:",len(rukus_covered))
#    print("Last ruku originally:",rukus_covered[-1])
    plan_rukus_amount = int((coverage / 100) * len(rukus_covered))
#    print(plan_rukus_amount)
    plan_rukus = rukus_covered[0:plan_rukus_amount]
#    print("Last ruku:",plan_rukus[-1])
    per_day = plan_rukus_amount // days
#    print(per_day)
    end_bucket = per_day * days
#    print(end_bucket)
    buckets = []
    for i in range(0, end_bucket, per_day):
        buckets.append(plan_rukus[i:i + per_day])
    remaining_rukus = plan_rukus[end_bucket:]
    if remaining_rukus:
        buckets[-1].extend(remaining_rukus)
#    print(plan_type + ": " + str(buckets))
    if plan_type.lower() == "fixed":
        for num in range(len(buckets)):
            rukus = []
            for this_ruku in buckets[num]:
                ruku = db.find_ruku(ruku_id=this_ruku)
                rukus.append(ruku)
            calculated_plan["Day "+str(num+1)] = rukus
    if plan_type.lower() == "adaptive":
        calculated_plan = {}
        rukus = []
        user_sessions_rukus = {}
        for user_session in new_sessions:
            last_seen_date = parse_session_date(user_session[2])
            rukus_range = range(user_session[4], user_session[7]+1)
            test_failures = 0
            days_since_last_seen = (today - last_seen_date).days
            priority_score = (days_since_last_seen * 2) + (test_failures * 5)
            for ruku in rukus_range:
                user_sessions_rukus[ruku] = priority_score
        user_sessions_rukus = dict(sorted(user_sessions_rukus.items(),
                              key=lambda item: item[1], reverse=True))
#        print(user_sessions_rukus)
        user_sessions_rukus_keys = list(user_sessions_rukus.keys())
        plan_rukus_amount = int((coverage / 100) * len(user_sessions_rukus_keys))
#        print(plan_rukus_amount)
        plan_rukus = user_sessions_rukus_keys[0:plan_rukus_amount]
#        print(plan_rukus)
#        print("Last ruku:",user_sessions_rukus_keys[-1])
        per_day = plan_rukus_amount // days
#        print("Last ruku in plan:",plan_rukus[-1])
#        print(per_day)
        end_bucket = per_day * days
        buckets = []
        current_bucket = []
        for i in range(0, end_bucket, per_day):
            buckets.append(plan_rukus[i:i + per_day])
        remaining_rukus = plan_rukus[end_bucket:]
        if remaining_rukus:
            buckets[-1].extend(remaining_rukus)
        rukus = []
        for num in range(len(buckets)):
            day_rukus = []
            for this_ruku in buckets[num]:
                ruku = db.find_ruku(ruku_id=this_ruku)
                day_rukus.append(ruku)
            calculated_plan["Day "+str(num+1)] = day_rukus
    return calculated_plan
    
def filter_and_order_sessions(user_sessions, to_filter, to_remove):
    ordered_sessions = sorted(user_sessions, key=lambda s: parse_session_date(s[2]))
    if to_filter[0] == "All":
        for user_session in ordered_sessions:
            if user_session[3] in to_remove:
                ordered_sessions.remove(user_session)
    else:
        for user_session in ordered_sessions:
            if user_session[3] not in to_filter:
                ordered_sessions.remove(user_session)
    return ordered_sessions

# ---------------------------
# REGISTER NEW USER
# ---------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = ""
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        if request.form["username"]:
            username = request.form["username"]

        if db.find_user(email):
            return "Email already registered"

        if len(username) < 1:
            db.create_user(
                email=email,
                name=name,
                password=generate_password_hash(password)
            )
        else:
            db.create_user(
                email=email,
                name=name,
                password=generate_password_hash(password),
                username=username
            )

        return redirect("/login")

    return render_template("register.html")

# ---------------------------
# USER LOGIN
# ---------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = db.find_user(email=email)
        if not user:
            return "Invalid email or password"

        if not check_password_hash(user[3], password):  # password_hash column
            return "Invalid email or password"

        session["user_id"] = user[0]
        session["name"] = user[2]
        session["username"] = user[4]

        this_user_id = session["user_id"]

        check_if_admin_logged_in()

        return redirect("/")

    return render_template("login.html")

# ---------------------------
# USER LOGOUT
# ---------------------------
@app.route("/logout")
def logout():
    session.clear()
    this_user_id = 0
    return redirect("/login")

if __name__ == "__main__":
    app.run("localhost", port=6922)
