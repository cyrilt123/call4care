from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps


app = Flask(__name__)

# Required for sessions and flash messages.
# In production, this should be changed to a stronger secret key.
app.secret_key = "dev-secret-key-change-later"

# Connect to the SQLite database used by the application.
# The database stores users, care requests, visit notes, doctor reviews,
# and medication requests.
db = SQL("sqlite:///instance/call4care.db")


# ----------------------------
# Access control helpers
# ----------------------------
# These decorators protect routes from unauthorised access.
# login_required ensures that only logged-in users can access a page.
# role_required ensures that only users with the correct role can access
# role-specific pages such as patient, nurse, doctor, pharmacist, or admin pages.

def login_required(f):
    """Require user to be logged in."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            flash("Please log in first.", "warning")
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


def role_required(role):
    """Require user to have a specific role."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get("role") != role:
                flash("You do not have permission to access that page.", "danger")
                return redirect("/dashboard")
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ----------------------------
# Public homepage
# ----------------------------
# The homepage introduces Call4Care and allows new users to register or log in.
# Logged-in users can return to their dashboard from the homepage.

@app.route("/")
def index():
    return render_template("index.html")


# ----------------------------
# Authentication routes
# ----------------------------
# Handles account creation and login.
# Patients are approved automatically.
# Nurses, doctors, and pharmacists must be approved by an admin before they can log in.

@app.route("/register", methods=["GET", "POST"])
def register():
    # If a user is already logged in, prevent them from opening the register page.
    if session.get("user_id"):
        return redirect("/dashboard")

    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        role = request.form.get("role")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not full_name or not email or not role or not password or not confirmation:
            flash("Please complete all required fields.", "danger")
            return redirect("/register")

        if password != confirmation:
            flash("Passwords do not match.", "danger")
            return redirect("/register")

        allowed_roles = ["patient", "nurse", "doctor", "pharmacist"]

        if role not in allowed_roles:
            flash("Invalid role selected.", "danger")
            return redirect("/register")

        existing_user = db.execute("SELECT * FROM users WHERE email = ?", email)

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return redirect("/register")

        password_hash = generate_password_hash(password)

        # Providers are not approved automatically because healthcare workers
        # should be reviewed by an admin before accessing patient requests.
        approved = 1 if role == "patient" else 0

        db.execute(
            """
            INSERT INTO users (full_name, email, phone, role, password_hash, approved)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            full_name,
            email,
            phone,
            role,
            password_hash,
            approved
        )

        flash("Registration successful. You can now log in.", "success")
        return redirect("/login")

    return render_template("auth/register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    # If a user is already logged in, send them back to their dashboard.
    if session.get("user_id"):
        return redirect("/dashboard")

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if not email or not password:
            flash("Please enter your email and password.", "danger")
            return redirect("/login")

        users = db.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            email
        )

        if len(users) != 1 or not check_password_hash(users[0]["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return redirect("/login")

        user = users[0]

        # Provider accounts remain blocked until an admin approves them.
        if user["approved"] != 1:
            flash("Your account is awaiting admin approval.", "warning")
            return redirect("/login")

        # Store key user details in the session after successful login.
        session.clear()
        session["user_id"] = user["id"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]

        flash("Logged in successfully.", "success")
        return redirect("/dashboard")

    return render_template("auth/login.html")


@app.route("/logout")
def logout():
    # Remove all user information from the session.
    session.clear()
    flash("You have been logged out.", "info")
    return redirect("/")


# ----------------------------
# Main dashboard router
# ----------------------------
# After login, this route checks the user's role and redirects them to the
# correct dashboard. This allows the app to use one login system for all roles.

@app.route("/dashboard")
@login_required
def dashboard():
    role = session.get("role")

    if role == "patient":
        return redirect("/patient/dashboard")
    elif role == "nurse":
        return redirect("/nurse/dashboard")
    elif role == "doctor":
        return redirect("/doctor/dashboard")
    elif role == "pharmacist":
        return redirect("/pharmacist/dashboard")
    elif role == "admin":
        return redirect("/admin/dashboard")

    flash("Invalid user role.", "danger")
    return redirect("/")


# ----------------------------
# Role-specific dashboards
# ----------------------------
# Each dashboard gives a different view depending on the user's role.
# Patients manage care requests.
# Nurses accept and update care requests.
# Doctors review referred cases.
# Pharmacists manage medication requests.
# Admins monitor users, approvals, and care activity.

@app.route("/patient/dashboard")
@login_required
@role_required("patient")
def patient_dashboard():
    return render_template("patient/dashboard.html")


@app.route("/nurse/dashboard")
@login_required
@role_required("nurse")
def nurse_dashboard():
    return render_template("nurse/dashboard.html")


@app.route("/doctor/dashboard")
@login_required
@role_required("doctor")
def doctor_dashboard():
    # Count all pending doctor reviews so doctors know how many cases need attention.
    pending_reviews = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM doctor_reviews
        WHERE status = 'pending'
        """
    )[0]["count"]

    # Count completed reviews for the currently logged-in doctor.
    completed_reviews = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM doctor_reviews
        WHERE doctor_id = ?
        AND status = 'completed'
        """,
        session["user_id"]
    )[0]["count"]

    # Show the doctor's most recent completed reviews on the dashboard.
    recent_reviews = db.execute(
        """
        SELECT doctor_reviews.*,
               care_requests.service_type,
               users.full_name AS patient_name
        FROM doctor_reviews
        JOIN care_requests ON doctor_reviews.care_request_id = care_requests.id
        JOIN users ON care_requests.patient_id = users.id
        WHERE doctor_reviews.doctor_id = ?
        ORDER BY doctor_reviews.reviewed_at DESC
        LIMIT 5
        """,
        session["user_id"]
    )

    return render_template(
        "doctor/dashboard.html",
        pending_reviews=pending_reviews,
        completed_reviews=completed_reviews,
        recent_reviews=recent_reviews
    )


@app.route("/pharmacist/dashboard")
@login_required
@role_required("pharmacist")
def pharmacist_dashboard():
    # Summary counts help pharmacists see how many medication requests are active.
    pending_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM medication_requests
        WHERE status = 'pending'
        """
    )[0]["count"]

    ready_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM medication_requests
        WHERE pharmacist_id = ?
        AND status = 'ready'
        """,
        session["user_id"]
    )[0]["count"]

    completed_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM medication_requests
        WHERE pharmacist_id = ?
        AND status = 'completed'
        """,
        session["user_id"]
    )[0]["count"]

    # Show the pharmacist's recent medication requests.
    recent_requests = db.execute(
        """
        SELECT medication_requests.*,
               users.full_name AS patient_name
        FROM medication_requests
        JOIN users ON medication_requests.patient_id = users.id
        WHERE medication_requests.pharmacist_id = ?
        ORDER BY medication_requests.created_at DESC
        LIMIT 5
        """,
        session["user_id"]
    )

    return render_template(
        "pharmacist/dashboard.html",
        pending_requests=pending_requests,
        ready_requests=ready_requests,
        completed_requests=completed_requests,
        recent_requests=recent_requests
    )


@app.route("/admin/dashboard")
@login_required
@role_required("admin")
def admin_dashboard():
    # The admin dashboard gives a high-level overview of platform activity.
    total_users = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM users
        """
    )[0]["count"]

    total_patients = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM users
        WHERE role = 'patient'
        """
    )[0]["count"]

    total_providers = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM users
        WHERE role IN ('nurse', 'doctor', 'pharmacist')
        """
    )[0]["count"]

    pending_providers = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM users
        WHERE role IN ('nurse', 'doctor', 'pharmacist')
        AND approved = 0
        """
    )[0]["count"]

    total_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM care_requests
        """
    )[0]["count"]

    pending_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM care_requests
        WHERE status = 'pending'
        """
    )[0]["count"]

    completed_requests = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM care_requests
        WHERE status = 'completed'
        """
    )[0]["count"]

    recent_users = db.execute(
        """
        SELECT id, full_name, email, role, approved, created_at
        FROM users
        ORDER BY created_at DESC
        LIMIT 5
        """
    )

    recent_requests = db.execute(
        """
        SELECT care_requests.*, users.full_name AS patient_name
        FROM care_requests
        JOIN users ON care_requests.patient_id = users.id
        ORDER BY care_requests.created_at DESC
        LIMIT 5
        """
    )

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_patients=total_patients,
        total_providers=total_providers,
        pending_providers=pending_providers,
        total_requests=total_requests,
        pending_requests=pending_requests,
        completed_requests=completed_requests,
        recent_users=recent_users,
        recent_requests=recent_requests
    )


# ----------------------------
# Patient care request routes
# ----------------------------
# These routes allow patients to create, view, track, and cancel care requests.

@app.route("/patient/request-care", methods=["GET", "POST"])
@login_required
@role_required("patient")
def request_care():
    # Patients submit a new non-emergency home-care request.
    # The request starts as pending until a nurse accepts it.
    if request.method == "POST":
        service_type = request.form.get("service_type")
        description = request.form.get("description")
        address = request.form.get("address")
        urgency = request.form.get("urgency")

        if not service_type or not address or not urgency:
            flash("Please complete all required fields.", "danger")
            return redirect("/patient/request-care")

        db.execute(
            """
            INSERT INTO care_requests
            (patient_id, service_type, description, address, urgency, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            session["user_id"],
            service_type,
            description,
            address,
            urgency,
            "pending"
        )

        flash("Care request submitted successfully.", "success")
        return redirect("/patient/requests")

    return render_template("patient/request_care.html")


@app.route("/patient/requests")
@login_required
@role_required("patient")
def patient_requests():
    # Shows all care requests submitted by the logged-in patient.
    # The query also shows the assigned nurse's name when a nurse has accepted it.
    requests = db.execute(
        """
        SELECT care_requests.*, users.full_name AS nurse_name
        FROM care_requests
        LEFT JOIN users ON care_requests.nurse_id = users.id
        WHERE care_requests.patient_id = ?
        ORDER BY care_requests.created_at DESC
        """,
        session["user_id"]
    )

    return render_template("patient/requests.html", requests=requests)


@app.route("/patient/request/<int:request_id>")
@login_required
@role_required("patient")
def patient_request_detail(request_id):
    # Shows the full details of a single patient request.
    # This page brings together the care request, nurse details, visit notes,
    # doctor reviews, and medication requests linked to the case.
    care_request = db.execute(
        """
        SELECT care_requests.*,
               nurse.full_name AS nurse_name,
               nurse.phone AS nurse_phone
        FROM care_requests
        LEFT JOIN users AS nurse ON care_requests.nurse_id = nurse.id
        WHERE care_requests.id = ?
        AND care_requests.patient_id = ?
        """,
        request_id,
        session["user_id"]
    )

    if not care_request:
        flash("Care request not found or you do not have access.", "danger")
        return redirect("/patient/requests")

    visit_notes = db.execute(
        """
        SELECT visit_notes.*,
               users.full_name AS nurse_name
        FROM visit_notes
        JOIN users ON visit_notes.nurse_id = users.id
        WHERE visit_notes.care_request_id = ?
        ORDER BY visit_notes.created_at DESC
        """,
        request_id
    )

    doctor_reviews = db.execute(
        """
        SELECT doctor_reviews.*,
               doctor.full_name AS doctor_name,
               nurse.full_name AS requested_by_name
        FROM doctor_reviews
        LEFT JOIN users AS doctor ON doctor_reviews.doctor_id = doctor.id
        JOIN users AS nurse ON doctor_reviews.requested_by = nurse.id
        WHERE doctor_reviews.care_request_id = ?
        ORDER BY doctor_reviews.created_at DESC
        """,
        request_id
    )

    medication_requests = db.execute(
        """
        SELECT medication_requests.*,
               pharmacist.full_name AS pharmacist_name
        FROM medication_requests
        LEFT JOIN users AS pharmacist ON medication_requests.pharmacist_id = pharmacist.id
        WHERE medication_requests.care_request_id = ?
        ORDER BY medication_requests.created_at DESC
        """,
        request_id
    )

    return render_template(
        "patient/request_detail.html",
        care_request=care_request[0],
        visit_notes=visit_notes,
        doctor_reviews=doctor_reviews,
        medication_requests=medication_requests
    )


@app.route("/patient/cancel-request/<int:request_id>", methods=["POST"])
@login_required
@role_required("patient")
def patient_cancel_request(request_id):
    # Allows a patient to cancel their own request only while it is still pending.
    # Once a nurse accepts a request, cancellation from the patient side is blocked.
    care_request = db.execute(
        """
        SELECT *
        FROM care_requests
        WHERE id = ?
        AND patient_id = ?
        """,
        request_id,
        session["user_id"]
    )

    if not care_request:
        flash("Care request not found or you do not have access.", "danger")
        return redirect("/patient/requests")

    if care_request[0]["status"] != "pending":
        flash("Only pending requests can be cancelled.", "warning")
        return redirect(f"/patient/request/{request_id}")

    db.execute(
        """
        UPDATE care_requests
        SET status = 'cancelled'
        WHERE id = ?
        AND patient_id = ?
        """,
        request_id,
        session["user_id"]
    )

    flash("Care request cancelled successfully.", "info")
    return redirect("/patient/requests")


# ----------------------------
# Nurse care management routes
# ----------------------------
# Nurses can view open requests, accept a request, update its status,
# add visit notes, and refer cases to doctors or pharmacists.

@app.route("/nurse/open-requests")
@login_required
@role_required("nurse")
def nurse_open_requests():
    # Shows all pending requests that have not yet been accepted by a nurse.
    requests = db.execute(
        """
        SELECT care_requests.*, users.full_name AS patient_name, users.phone AS patient_phone
        FROM care_requests
        JOIN users ON care_requests.patient_id = users.id
        WHERE care_requests.status = 'pending'
        ORDER BY care_requests.created_at DESC
        """
    )

    return render_template("nurse/open_requests.html", requests=requests)


@app.route("/nurse/accept/<int:request_id>", methods=["POST"])
@login_required
@role_required("nurse")
def nurse_accept_request(request_id):
    # Allows a nurse to accept a pending request.
    # The nurse's ID is saved on the request and the status changes to accepted.
    care_request = db.execute(
        "SELECT * FROM care_requests WHERE id = ?",
        request_id
    )

    if not care_request:
        flash("Care request not found.", "danger")
        return redirect("/nurse/open-requests")

    if care_request[0]["status"] != "pending":
        flash("This request is no longer available.", "warning")
        return redirect("/nurse/open-requests")

    db.execute(
        """
        UPDATE care_requests
        SET nurse_id = ?, status = ?
        WHERE id = ?
        """,
        session["user_id"],
        "accepted",
        request_id
    )

    flash("You have accepted the care request.", "success")
    return redirect("/nurse/my-requests")


@app.route("/nurse/my-requests")
@login_required
@role_required("nurse")
def nurse_my_requests():
    # Shows all care requests accepted by the currently logged-in nurse.
    requests = db.execute(
        """
        SELECT care_requests.*, users.full_name AS patient_name, users.phone AS patient_phone
        FROM care_requests
        JOIN users ON care_requests.patient_id = users.id
        WHERE care_requests.nurse_id = ?
        ORDER BY care_requests.created_at DESC
        """,
        session["user_id"]
    )

    return render_template("nurse/my_requests.html", requests=requests)


@app.route("/nurse/update-request/<int:request_id>", methods=["GET", "POST"])
@login_required
@role_required("nurse")
def nurse_update_request(request_id):
    # Allows the assigned nurse to update the care request status and add notes.
    # It also displays doctor reviews and medication requests linked to this case.
    care_request = db.execute(
        """
        SELECT care_requests.*, users.full_name AS patient_name, users.phone AS patient_phone
        FROM care_requests
        JOIN users ON care_requests.patient_id = users.id
        WHERE care_requests.id = ? AND care_requests.nurse_id = ?
        """,
        request_id,
        session["user_id"]
    )

    if not care_request:
        flash("Care request not found or you do not have access.", "danger")
        return redirect("/nurse/my-requests")

    if request.method == "POST":
        status = request.form.get("status")
        notes = request.form.get("notes")

        allowed_statuses = ["accepted", "on_the_way", "arrived", "completed", "cancelled"]

        if status not in allowed_statuses:
            flash("Invalid status selected.", "danger")
            return redirect(f"/nurse/update-request/{request_id}")

        if status == "completed":
            db.execute(
                """
                UPDATE care_requests
                SET status = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                status,
                request_id
            )
        else:
            db.execute(
                """
                UPDATE care_requests
                SET status = ?
                WHERE id = ?
                """,
                status,
                request_id
            )

        # Visit notes are optional. If provided, they are saved separately
        # so that the request can have a simple care history.
        if notes:
            db.execute(
                """
                INSERT INTO visit_notes (care_request_id, nurse_id, notes)
                VALUES (?, ?, ?)
                """,
                request_id,
                session["user_id"],
                notes
            )

        flash("Care request updated successfully.", "success")
        return redirect("/nurse/my-requests")

    notes = db.execute(
        """
        SELECT *
        FROM visit_notes
        WHERE care_request_id = ?
        ORDER BY created_at DESC
        """,
        request_id
    )

    doctor_reviews_for_request = db.execute(
        """
        SELECT doctor_reviews.*,
               doctor.full_name AS doctor_name,
               nurse.full_name AS requested_by_name
        FROM doctor_reviews
        LEFT JOIN users AS doctor ON doctor_reviews.doctor_id = doctor.id
        JOIN users AS nurse ON doctor_reviews.requested_by = nurse.id
        WHERE doctor_reviews.care_request_id = ?
        ORDER BY doctor_reviews.created_at DESC
        """,
        request_id
    )

    medication_requests_for_request = db.execute(
        """
        SELECT medication_requests.*,
               pharmacist.full_name AS pharmacist_name
        FROM medication_requests
        LEFT JOIN users AS pharmacist ON medication_requests.pharmacist_id = pharmacist.id
        WHERE medication_requests.care_request_id = ?
        ORDER BY medication_requests.created_at DESC
        """,
        request_id
    )

    return render_template(
        "nurse/update_request.html",
        care_request=care_request[0],
        notes=notes,
        doctor_reviews=doctor_reviews_for_request,
        medication_requests=medication_requests_for_request
    )


# ----------------------------
# Admin user management routes
# ----------------------------
# Admins approve healthcare providers and can activate or deactivate users.

@app.route("/admin/users")
@login_required
@role_required("admin")
def admin_users():
    # Shows all registered users and their approval status.
    users = db.execute(
        """
        SELECT id, full_name, email, phone, role, approved, created_at
        FROM users
        ORDER BY created_at DESC
        """
    )

    return render_template("admin/users.html", users=users)


@app.route("/admin/pending-providers")
@login_required
@role_required("admin")
def admin_pending_providers():
    # Shows nurses, doctors, and pharmacists who are waiting for approval.
    providers = db.execute(
        """
        SELECT id, full_name, email, phone, role, approved, created_at
        FROM users
        WHERE role IN ('nurse', 'doctor', 'pharmacist')
        AND approved = 0
        ORDER BY created_at DESC
        """
    )

    return render_template("admin/pending_providers.html", providers=providers)


@app.route("/admin/approve-user/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_approve_user(user_id):
    # Approves a provider account so the user can log in and access their dashboard.
    user = db.execute(
        """
        SELECT id, full_name, role, approved
        FROM users
        WHERE id = ?
        """,
        user_id
    )

    if not user:
        flash("User not found.", "danger")
        return redirect("/admin/users")

    if user[0]["role"] == "admin":
        flash("Admin accounts do not need approval.", "warning")
        return redirect("/admin/users")

    db.execute(
        """
        UPDATE users
        SET approved = 1
        WHERE id = ?
        """,
        user_id
    )

    flash(f"{user[0]['full_name']} has been approved.", "success")
    return redirect("/admin/pending-providers")


@app.route("/admin/deactivate-user/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_deactivate_user(user_id):
    # Deactivates a user account by setting approved to 0.
    # The logged-in admin is protected from deactivating their own account.
    if user_id == session["user_id"]:
        flash("You cannot deactivate your own admin account.", "danger")
        return redirect("/admin/users")

    user = db.execute(
        """
        SELECT id, full_name, role
        FROM users
        WHERE id = ?
        """,
        user_id
    )

    if not user:
        flash("User not found.", "danger")
        return redirect("/admin/users")

    db.execute(
        """
        UPDATE users
        SET approved = 0
        WHERE id = ?
        """,
        user_id
    )

    flash(f"{user[0]['full_name']} has been deactivated.", "info")
    return redirect("/admin/users")


@app.route("/admin/activate-user/<int:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def admin_activate_user(user_id):
    # Reactivates a user account by setting approved back to 1.
    user = db.execute(
        """
        SELECT id, full_name, role
        FROM users
        WHERE id = ?
        """,
        user_id
    )

    if not user:
        flash("User not found.", "danger")
        return redirect("/admin/users")

    db.execute(
        """
        UPDATE users
        SET approved = 1
        WHERE id = ?
        """,
        user_id
    )

    flash(f"{user[0]['full_name']} has been activated.", "success")
    return redirect("/admin/users")


@app.route("/admin/requests")
@login_required
@role_required("admin")
def admin_requests():
    # Shows all care requests on the platform so the admin can monitor activity.
    requests = db.execute(
        """
        SELECT care_requests.*,
               patient.full_name AS patient_name,
               patient.phone AS patient_phone,
               nurse.full_name AS nurse_name
        FROM care_requests
        JOIN users AS patient ON care_requests.patient_id = patient.id
        LEFT JOIN users AS nurse ON care_requests.nurse_id = nurse.id
        ORDER BY care_requests.created_at DESC
        """
    )

    return render_template("admin/requests.html", requests=requests)


# ----------------------------
# Doctor review workflow
# ----------------------------
# Nurses can request doctor input for a care request.
# Doctors can then review the case and submit a recommendation.

@app.route("/nurse/request-doctor-review/<int:request_id>", methods=["POST"])
@login_required
@role_required("nurse")
def nurse_request_doctor_review(request_id):
    # Creates a pending doctor review for the care request.
    reason = request.form.get("reason")

    if not reason:
        flash("Please provide a reason for requesting doctor review.", "danger")
        return redirect(f"/nurse/update-request/{request_id}")

    care_request = db.execute(
        """
        SELECT *
        FROM care_requests
        WHERE id = ? AND nurse_id = ?
        """,
        request_id,
        session["user_id"]
    )

    if not care_request:
        flash("Care request not found or you do not have access.", "danger")
        return redirect("/nurse/my-requests")

    # Prevent multiple pending doctor reviews for the same care request.
    existing_review = db.execute(
        """
        SELECT *
        FROM doctor_reviews
        WHERE care_request_id = ?
        AND status = 'pending'
        """,
        request_id
    )

    if existing_review:
        flash("A doctor review is already pending for this request.", "warning")
        return redirect(f"/nurse/update-request/{request_id}")

    db.execute(
        """
        INSERT INTO doctor_reviews
        (care_request_id, requested_by, reason, status)
        VALUES (?, ?, ?, ?)
        """,
        request_id,
        session["user_id"],
        reason,
        "pending"
    )

    flash("Doctor review requested successfully.", "success")
    return redirect(f"/nurse/update-request/{request_id}")


@app.route("/doctor/reviews")
@login_required
@role_required("doctor")
def doctor_reviews():
    # Shows all pending doctor review requests.
    reviews = db.execute(
        """
        SELECT doctor_reviews.*,
               care_requests.service_type,
               care_requests.description,
               care_requests.address,
               care_requests.urgency,
               care_requests.status AS care_status,
               users.full_name AS patient_name,
               users.phone AS patient_phone
        FROM doctor_reviews
        JOIN care_requests ON doctor_reviews.care_request_id = care_requests.id
        JOIN users ON care_requests.patient_id = users.id
        WHERE doctor_reviews.status = 'pending'
        ORDER BY doctor_reviews.created_at ASC
        """
    )

    return render_template("doctor/reviews.html", reviews=reviews)


@app.route("/doctor/review-case/<int:review_id>", methods=["GET", "POST"])
@login_required
@role_required("doctor")
def doctor_review_case(review_id):
    # Allows a doctor to open a referred case and submit a recommendation.
    review = db.execute(
        """
        SELECT doctor_reviews.*,
               care_requests.service_type,
               care_requests.description,
               care_requests.address,
               care_requests.urgency,
               care_requests.status AS care_status,
               users.full_name AS patient_name,
               users.phone AS patient_phone
        FROM doctor_reviews
        JOIN care_requests ON doctor_reviews.care_request_id = care_requests.id
        JOIN users ON care_requests.patient_id = users.id
        WHERE doctor_reviews.id = ?
        """,
        review_id
    )

    if not review:
        flash("Doctor review not found.", "danger")
        return redirect("/doctor/reviews")

    if request.method == "POST":
        recommendation = request.form.get("recommendation")

        if not recommendation:
            flash("Please enter a recommendation.", "danger")
            return redirect(f"/doctor/review-case/{review_id}")

        db.execute(
            """
            UPDATE doctor_reviews
            SET doctor_id = ?,
                recommendation = ?,
                status = 'completed',
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            session["user_id"],
            recommendation,
            review_id
        )

        flash("Doctor recommendation submitted successfully.", "success")
        return redirect("/doctor/reviews")

    # Show the doctor any visit notes that the nurse has already added.
    notes = db.execute(
        """
        SELECT visit_notes.*, users.full_name AS nurse_name
        FROM visit_notes
        JOIN users ON visit_notes.nurse_id = users.id
        WHERE visit_notes.care_request_id = ?
        ORDER BY visit_notes.created_at DESC
        """,
        review[0]["care_request_id"]
    )

    return render_template(
        "doctor/review_case.html",
        review=review[0],
        notes=notes
    )


# ----------------------------
# Medication support workflow
# ----------------------------
# Nurses can create medication support requests.
# Pharmacists can view and update those requests.

@app.route("/nurse/request-medication/<int:request_id>", methods=["POST"])
@login_required
@role_required("nurse")
def nurse_request_medication(request_id):
    # Creates a medication support request linked to a care request.
    medication_name = request.form.get("medication_name")
    notes = request.form.get("notes")

    if not medication_name:
        flash("Please enter the medication name or medication support needed.", "danger")
        return redirect(f"/nurse/update-request/{request_id}")

    care_request = db.execute(
        """
        SELECT *
        FROM care_requests
        WHERE id = ? AND nurse_id = ?
        """,
        request_id,
        session["user_id"]
    )

    if not care_request:
        flash("Care request not found or you do not have access.", "danger")
        return redirect("/nurse/my-requests")

    db.execute(
        """
        INSERT INTO medication_requests
        (care_request_id, patient_id, medication_name, notes, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        request_id,
        care_request[0]["patient_id"],
        medication_name,
        notes,
        "pending"
    )

    flash("Medication request submitted successfully.", "success")
    return redirect(f"/nurse/update-request/{request_id}")


@app.route("/pharmacist/requests")
@login_required
@role_required("pharmacist")
def pharmacist_requests():
    # Shows active medication requests for pharmacists to process.
    requests = db.execute(
        """
        SELECT medication_requests.*,
               users.full_name AS patient_name,
               users.phone AS patient_phone,
               care_requests.service_type,
               care_requests.address,
               care_requests.status AS care_status
        FROM medication_requests
        JOIN users ON medication_requests.patient_id = users.id
        LEFT JOIN care_requests ON medication_requests.care_request_id = care_requests.id
        WHERE medication_requests.status IN ('pending', 'processing', 'ready')
        ORDER BY medication_requests.created_at ASC
        """
    )

    return render_template("pharmacist/requests.html", requests=requests)


@app.route("/pharmacist/update-request/<int:medication_request_id>", methods=["GET", "POST"])
@login_required
@role_required("pharmacist")
def pharmacist_update_request(medication_request_id):
    # Allows a pharmacist to update the status of a medication request.
    # Status can move from pending to processing, ready, completed, or cancelled.
    medication_request = db.execute(
        """
        SELECT medication_requests.*,
               users.full_name AS patient_name,
               users.phone AS patient_phone,
               care_requests.service_type,
               care_requests.address,
               care_requests.status AS care_status
        FROM medication_requests
        JOIN users ON medication_requests.patient_id = users.id
        LEFT JOIN care_requests ON medication_requests.care_request_id = care_requests.id
        WHERE medication_requests.id = ?
        """,
        medication_request_id
    )

    if not medication_request:
        flash("Medication request not found.", "danger")
        return redirect("/pharmacist/requests")

    if request.method == "POST":
        status = request.form.get("status")
        pharmacist_notes = request.form.get("pharmacist_notes")

        allowed_statuses = ["pending", "processing", "ready", "completed", "cancelled"]

        if status not in allowed_statuses:
            flash("Invalid medication request status.", "danger")
            return redirect(f"/pharmacist/update-request/{medication_request_id}")

        db.execute(
            """
            UPDATE medication_requests
            SET pharmacist_id = ?,
                status = ?,
                notes = COALESCE(notes, '') || ?
            WHERE id = ?
            """,
            session["user_id"],
            status,
            f"\n\nPharmacist update: {pharmacist_notes}" if pharmacist_notes else "",
            medication_request_id
        )

        flash("Medication request updated successfully.", "success")
        return redirect("/pharmacist/requests")

    return render_template(
        "pharmacist/update_request.html",
        medication_request=medication_request[0]
    )


# ----------------------------
# Run the Flask development server
# ----------------------------

#To run the app locally

if __name__ == "__main__":
    app.run(debug=True)