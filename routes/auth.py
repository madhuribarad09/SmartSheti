"""
routes/auth.py
Handles Farmer & Admin login, registration,profile, logout, and forgot-password flow.
"""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from models import db, Farmer, Admin

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email or ""))


def _is_farmer(user) -> bool:
    return isinstance(user, Farmer)


def _is_admin(user) -> bool:
    return isinstance(user, Admin)


# ---------------- Farmer ----------------

@auth_bp.route("/login", methods=["GET", "POST"])
def farmer_login():

    # Only redirect if the logged-in user is actually a Farmer
    if current_user.is_authenticated and _is_farmer(current_user):
        return redirect(url_for("farmer.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        farmer = Farmer.query.filter_by(email=email).first()

        if farmer and not farmer.is_active_account:
            flash("Your account has been disabled. Please contact the administrator.", "error")
            return render_template("auth/login.html")

        if farmer and farmer.check_password(password):
            login_user(farmer)
            flash(f"Welcome back, {farmer.full_name}!", "success")
            return redirect(url_for("farmer.dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        village = request.form.get("village", "").strip()
        district = request.form.get("district", "").strip()
        state = request.form.get("state", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        errors = []

        if not full_name:
            errors.append("Full name is required.")

        if not valid_email(email):
            errors.append("Please enter a valid email address.")

        if phone:
            if not phone.isdigit():
                errors.append("Phone number should contain only digits.")
            elif len(phone) != 10:
                errors.append("Phone number must be exactly 10 digits.")

        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")

        if password != confirm:
            errors.append("Passwords do not match.")

        if Farmer.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("auth/register.html", form=request.form)

        # FIX: models.py has `phone = db.Column(db.String(20), unique=True)`
        # with no nullable=False, so Postgres allows NULL but NOT duplicate
        # empty strings. Saving "" for every farmer who skips phone caused
        # an unhandled IntegrityError (500 error) on the SECOND such
        # registration. Storing None instead lets any number of farmers
        # skip phone safely, since NULL never collides with the unique
        # constraint.
        farmer = Farmer(
            full_name=full_name,
            email=email,
            phone=phone or None,
            village=village,
            district=district,
            state=state,
        )

        farmer.set_password(password)

        db.session.add(farmer)
        db.session.commit()

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("auth.farmer_login"))

    return render_template("auth/register.html", form={})


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        farmer = Farmer.query.filter_by(email=email).first()

        # Always show the same message
        flash(
            "If that email is registered, password reset instructions have been sent.",
            "success",
        )

        return redirect(url_for("auth.farmer_login"))

    return render_template("auth/forgot_password.html")


# ---------------- Admin ----------------

@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    # Only redirect if the logged-in user is actually an Admin
    if current_user.is_authenticated and _is_admin(current_user):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(email=email).first()

        if admin and admin.check_password(password):
            login_user(admin)
            flash(f"Welcome back, {admin.full_name}!", "success")
            return redirect(url_for("admin.dashboard"))

        flash("Invalid admin credentials.", "error")

    return render_template("auth/admin_login.html")


@auth_bp.route("/admin/profile", methods=["GET", "POST"])
@login_required
def admin_profile():
    if not _is_admin(current_user):
        flash("Please log in as admin to access this page.", "error")
        return redirect(url_for("auth.admin_login"))

    admin = current_user

    if request.method == "POST":
        form_type = request.form.get("form_type")

        # --- Update name / email ---
        if form_type == "profile":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()

            errors = []
            if not full_name:
                errors.append("Full name is required.")
            if not valid_email(email):
                errors.append("Please enter a valid email address.")
            elif email != admin.email and Admin.query.filter_by(email=email).first():
                errors.append("Another admin account already uses this email.")

            if errors:
                for e in errors:
                    flash(e, "error")
            else:
                admin.full_name = full_name
                admin.email = email
                db.session.commit()
                flash("Profile updated successfully.", "success")

            return redirect(url_for("auth.admin_profile"))

        # --- Change password ---
        elif form_type == "password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not admin.check_password(current_password):
                flash("Current password is incorrect.", "error")
            elif len(new_password) < 6:
                flash("New password must be at least 6 characters.", "error")
            elif new_password != confirm_password:
                flash("New passwords do not match.", "error")
            else:
                admin.set_password(new_password)
                db.session.commit()
                flash("Password changed successfully.", "success")

            return redirect(url_for("auth.admin_profile"))

    return render_template("admin/profile.html", admin=admin)


# ---------------- Shared ----------------

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))