
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connection, create_tables
from fraud_engine import calculate_risk
from datetime import date, timedelta
import uuid


app = Flask(__name__)
app.secret_key = "return-fraud-detection-secret-key"

create_tables()


# ---------------- HELPER: LATEST CUSTOMER REQUEST ----------------

def get_latest_request(user_id):
    conn = get_connection()

    try:
        return conn.execute("""
            SELECT *
            FROM returns
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
        """, (user_id,)).fetchone()

    finally:
        conn.close()


# ---------------- HELPER: GENERATE PICKUP DATE ----------------

def generate_pickup_date():
    estimated_date = date.today() + timedelta(days=3)
    return estimated_date.isoformat()


# ---------------- HOME PAGE ----------------

@app.route("/")
def home():

    if "user_id" in session:

        if session.get("role") == "staff":
            return redirect(url_for("staff_dashboard"))

        return redirect(url_for("customer_dashboard"))

    return redirect(url_for("login"))


# ---------------- CUSTOMER REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
            return render_template("register.html")

        conn = get_connection()

        try:
            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (
                name,
                email,
                generate_password_hash(password)
            ))

            conn.commit()

            flash(
                "Account created successfully. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except Exception:
            flash("This email may already be registered.", "error")

        finally:
            conn.close()

    return render_template("register.html")


# ---------------- CUSTOMER LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()

        try:
            user = conn.execute("""
                SELECT * FROM users WHERE email = ?
            """, (email,)).fetchone()

        finally:
            conn.close()

        if user and check_password_hash(user["password"], password):

            if user["email"] == "staff@demo.com":
                flash("Please use the staff login page.", "error")
                return redirect(url_for("staff_login"))

            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = "customer"

            return redirect(url_for("customer_dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# ---------------- STAFF LOGIN ----------------

@app.route("/staff-login", methods=["GET", "POST"])
def staff_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()

        try:
            staff = conn.execute("""
                SELECT * FROM users WHERE email = ?
            """, (email,)).fetchone()

        finally:
            conn.close()

        if (
            staff
            and staff["email"] == "staff@demo.com"
            and check_password_hash(staff["password"], password)
        ):

            session.clear()
            session["user_id"] = staff["id"]
            session["name"] = staff["name"]
            session["role"] = "staff"

            return redirect(url_for("staff_dashboard"))

        flash("Invalid staff login details.", "error")

    return render_template("staff_login.html")


# ---------------- CUSTOMER DASHBOARD ----------------

@app.route("/dashboard")
def customer_dashboard():

    if session.get("role") != "customer":
        return redirect(url_for("login"))

    conn = get_connection()

    try:
        returns = conn.execute("""
            SELECT *
            FROM returns
            WHERE user_id = ?
            ORDER BY id DESC
        """, (session["user_id"],)).fetchall()

    finally:
        conn.close()

    latest_request = returns[0] if returns else None

    return render_template(
        "customer_dashboard.html",
        returns=returns,
        latest_request=latest_request
    )


# ---------------- SUBMIT RETURN REQUEST ----------------

@app.route("/return-request", methods=["GET", "POST"])
def return_request():

    if session.get("role") != "customer":
        return redirect(url_for("login"))

    if request.method == "POST":

        try:
            product = request.form.get("product", "").strip()
            price = float(request.form.get("price", 0))

            account_age = int(
                request.form.get("account_age", 0)
            )

            previous_returns = int(
                request.form.get("previous_returns", 0)
            )

            reason = request.form.get("reason", "")

            expected_weight = float(
                request.form.get("expected_weight", 0)
            )

            received_weight = float(
                request.form.get("received_weight", 0)
            )

            banned_devices = int(
                request.form.get("banned_devices", 0)
            )

            new_payment_card = int(
                request.form.get("new_payment_card", 0)
            )

            order_date = request.form.get("order_date", "")
            delivery_date = request.form.get("delivery_date", "")
            return_date = request.form.get("return_date", "")

            # Validate required fields

            if not product or not reason:
                raise ValueError(
                    "Product name and return reason are required."
                )

            if reason not in [
                "Damaged Item",
                "Wrong Item",
                "Missing Item",
                "Changed Mind"
            ]:
                raise ValueError("Please select a valid return reason.")

            if (
                price <= 0
                or account_age < 0
                or previous_returns < 0
                or expected_weight <= 0
                or received_weight < 0
                or banned_devices < 0
                or new_payment_card not in [0, 1]
            ):
                raise ValueError(
                    "Please enter valid values in all fields."
                )

            # Validate dates

            order = date.fromisoformat(order_date)
            delivery = date.fromisoformat(delivery_date)
            returned = date.fromisoformat(return_date)

            today = date.today()

            if (
                order > today
                or delivery > today
                or returned > today
            ):
                raise ValueError("Future dates are not allowed.")

            if delivery < order:
                raise ValueError(
                    "Delivery date cannot be before the order date."
                )

            if returned < delivery:
                raise ValueError(
                    "Return request date cannot be before the delivery date."
                )

            # Prepare data for fraud detection

            fraud_data = {
                "account_age": account_age,
                "price": price,
                "previous_returns": previous_returns,
                "reason": reason,
                "expected_weight": expected_weight,
                "received_weight": received_weight,
                "banned_devices": banned_devices,
                "new_payment_card": new_payment_card
            }

            result = calculate_risk(fraud_data)

            risk_score = result["risk_score"]
            risk_level = result["risk_level"]
            reasons = result["reasons"]

            # Low Risk: Automatically approve
            # Medium and High Risk: Staff review

            if risk_level == "Low Risk":

                status = "Approved"

                tracking_id = (
                    "RET-" + uuid.uuid4().hex[:8].upper()
                )

                pickup_date = generate_pickup_date()
                pickup_status = "Pickup Scheduled"

            else:

                status = "Pending Staff Review"
                tracking_id = None
                pickup_date = None
                pickup_status = "Pickup Pending"

            # Save return request

            conn = get_connection()

            try:
                cursor = conn.execute("""
                    INSERT INTO returns (
                        user_id,
                        product,
                        price,
                        account_age,
                        previous_returns,
                        reason,
                        expected_weight,
                        received_weight,
                        banned_devices,
                        new_payment_card,
                        order_date,
                        delivery_date,
                        return_date,
                        risk_score,
                        risk_level,
                        status,
                        tracking_id,
                        staff_reason,
                        pickup_date,
                        pickup_status
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                """, (
                    session["user_id"],
                    product,
                    price,
                    account_age,
                    previous_returns,
                    reason,
                    expected_weight,
                    received_weight,
                    banned_devices,
                    new_payment_card,
                    order_date,
                    delivery_date,
                    return_date,
                    risk_score,
                    risk_level,
                    status,
                    tracking_id,
                    "; ".join(reasons),
                    pickup_date,
                    pickup_status
                ))

                return_id = cursor.lastrowid
                conn.commit()

            finally:
                conn.close()

            return redirect(url_for(
                "result",
                return_id=return_id
            ))

        except (ValueError, TypeError) as error:

            flash(str(error), "error")

        except Exception:

            flash(
                "Unable to submit your request. Please try again.",
                "error"
            )

    latest_request = get_latest_request(session["user_id"])

    return render_template(
        "return_request.html",
        latest_request=latest_request
    )


# ---------------- RETURN RESULT ----------------

@app.route("/result/<int:return_id>")
def result(return_id):

    if session.get("role") != "customer":
        return redirect(url_for("login"))

    conn = get_connection()

    try:
        return_data = conn.execute("""
            SELECT *
            FROM returns
            WHERE id = ? AND user_id = ?
        """, (
            return_id,
            session["user_id"]
        )).fetchone()

    finally:
        conn.close()

    if return_data is None:
        flash("Return request not found.", "error")
        return redirect(url_for("customer_dashboard"))

    return render_template(
        "result.html",
        return_data=return_data
    )


# ---------------- TRACK RETURN ----------------

@app.route("/track/<tracking_id>")
def track_return(tracking_id):

    if session.get("role") != "customer":
        return redirect(url_for("login"))

    conn = get_connection()

    try:
        return_data = conn.execute("""
            SELECT *
            FROM returns
            WHERE tracking_id = ? AND user_id = ?
        """, (
            tracking_id,
            session["user_id"]
        )).fetchone()

    finally:
        conn.close()

    if return_data is None:
        flash("Tracking details not found.", "error")
        return redirect(url_for("customer_dashboard"))

    return render_template(
        "track.html",
        return_data=return_data
    )


# ---------------- STAFF DASHBOARD ----------------

@app.route("/staff-dashboard")
def staff_dashboard():

    if session.get("role") != "staff":
        return redirect(url_for("staff_login"))

    conn = get_connection()

    try:
        total_requests = conn.execute("""
            SELECT COUNT(*) FROM returns
        """).fetchone()[0]

        low_risk_count = conn.execute("""
            SELECT COUNT(*)
            FROM returns
            WHERE risk_level = 'Low Risk'
        """).fetchone()[0]

        medium_risk_count = conn.execute("""
            SELECT COUNT(*)
            FROM returns
            WHERE risk_level = 'Medium Risk'
        """).fetchone()[0]

        high_risk_count = conn.execute("""
            SELECT COUNT(*)
            FROM returns
            WHERE risk_level = 'High Risk'
        """).fetchone()[0]

        pending_requests = conn.execute("""
            SELECT returns.*, users.name, users.email
            FROM returns
            JOIN users ON returns.user_id = users.id
            WHERE returns.status = 'Pending Staff Review'
            ORDER BY returns.id DESC
        """).fetchall()

        all_requests = conn.execute("""
            SELECT returns.*, users.name, users.email
            FROM returns
            JOIN users ON returns.user_id = users.id
            ORDER BY returns.id DESC
        """).fetchall()

        rejected_count = conn.execute("""
            SELECT COUNT(*)
            FROM returns
            WHERE status = 'Rejected'
        """).fetchone()[0]

    finally:
        conn.close()

    return render_template(
        "staff_dashboard.html",
        total_requests=total_requests,
        low_risk_count=low_risk_count,
        medium_risk_count=medium_risk_count,
        high_risk_count=high_risk_count,
        rejected_count=rejected_count,
        pending_requests=pending_requests,
        all_requests=all_requests,
        today=date.today().isoformat()
    )


# ---------------- STAFF ACCEPT / REJECT ----------------

@app.route("/staff-decision/<int:return_id>", methods=["POST"])
def staff_decision(return_id):

    if session.get("role") != "staff":
        return redirect(url_for("staff_login"))

    decision = request.form.get("decision", "")

    if decision not in ["Accept", "Reject"]:
        flash("Invalid staff decision.", "error")
        return redirect(url_for("staff_dashboard"))

    conn = get_connection()

    try:
        return_data = conn.execute("""
            SELECT * FROM returns WHERE id = ?
        """, (return_id,)).fetchone()

        if return_data is None:
            flash("Return request not found.", "error")
            return redirect(url_for("staff_dashboard"))

        if return_data["status"] != "Pending Staff Review":
            flash(
                "This request has already been reviewed.",
                "error"
            )
            return redirect(url_for("staff_dashboard"))

        if decision == "Accept":

            status = "Approved"

            tracking_id = (
                "RET-" + uuid.uuid4().hex[:8].upper()
            )

            pickup_date = generate_pickup_date()
            pickup_status = "Pickup Scheduled"

        else:

            status = "Rejected"
            tracking_id = None
            pickup_date = None
            pickup_status = "Pickup Pending"

        conn.execute("""
            UPDATE returns
            SET status = ?,
                tracking_id = ?,
                pickup_date = ?,
                pickup_status = ?
            WHERE id = ?
        """, (
            status,
            tracking_id,
            pickup_date,
            pickup_status,
            return_id
        ))

        conn.commit()

    finally:
        conn.close()

    flash(
        f"Return request {status.lower()} successfully.",
        "success"
    )

    return redirect(url_for("staff_dashboard"))


# ---------------- ANALYTICS ----------------

@app.route("/analytics")
def analytics():

    if session.get("role") != "staff":
        return redirect(url_for("staff_login"))

    conn = get_connection()

    try:
        reason_stats = conn.execute("""
            SELECT reason, COUNT(*) AS total
            FROM returns
            GROUP BY reason
        """).fetchall()

        status_stats = conn.execute("""
            SELECT status, COUNT(*) AS total
            FROM returns
            GROUP BY status
        """).fetchall()

    finally:
        conn.close()

    return render_template(
        "analytics.html",
        reason_stats=reason_stats,
        status_stats=status_stats
    )


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("login"))


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    app.run(debug=True)
