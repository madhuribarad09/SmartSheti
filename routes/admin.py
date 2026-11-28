"""
routes/admin.py
Admin-side routes: analytics dashboard, manage farmers, crops, feedback, announcements.
"""
from datetime import datetime as dt
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import (
    db, Farmer, Admin, Crop, Recommendation, Feedback, Notification,
    GovernmentScheme, YieldPrediction, FertilizerRecommendation, DiseaseDetection
)
from services.notification_service import broadcast_to_all_farmers

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _require_admin():
    return isinstance(current_user, Admin)


@admin_bp.before_request
@login_required
def restrict_to_admins():
    if not _require_admin():
        flash("Please log in as admin to access this page.", "error")
        return redirect(url_for("auth.admin_login"))


@admin_bp.route("/dashboard")
def dashboard():
    total_farmers = Farmer.query.count()
    total_recommendations = Recommendation.query.count()
    total_feedback = Feedback.query.count()

    top_crops_raw = (db.session.query(Recommendation.recommended_crop,
                                       db.func.count(Recommendation.id).label("cnt"))
                      .group_by(Recommendation.recommended_crop)
                      .order_by(db.func.count(Recommendation.id).desc())
                      .limit(6).all())
    top_crops = [{"crop": c, "count": cnt} for c, cnt in top_crops_raw]

    recent_farmers = Farmer.query.order_by(Farmer.created_at.desc()).limit(5).all()

    return render_template("admin/dashboard.html",
                            total_farmers=total_farmers,
                            total_recommendations=total_recommendations,
                            total_feedback=total_feedback,
                            top_crops=top_crops,
                            recent_farmers=recent_farmers)
    

@admin_bp.route("/test-email")
def test_email():
    from utils.email_service import send_email
    result = send_email(
        to_email="your_real_email@gmail.com",   # <-- put YOUR actual email here
        subject="SmartSheti Test",
        message="If you see this, email sending works."
    )
    return f"send_email returned: {result}"


@admin_bp.route("/farmers")
def manage_farmers():
    q = request.args.get("q", "").strip()
    query = Farmer.query
    if q:
        query = query.filter(
    Farmer.full_name.ilike(f"%{q}%") |
    Farmer.email.ilike(f"%{q}%") |
    Farmer.phone.ilike(f"%{q}%")
)
    farmers = query.order_by(Farmer.created_at.desc()).all()
    return render_template("admin/manage_farmers.html", farmers=farmers, q=q)


@admin_bp.route("/farmers/<int:farmer_id>/toggle", methods=["POST"])
def toggle_farmer(farmer_id):
    farmer = Farmer.query.get_or_404(farmer_id)
    farmer.is_active_account = not farmer.is_active_account
    db.session.commit()
    flash(f"{farmer.full_name}'s account is now {'active' if farmer.is_active_account else 'disabled'}.", "success")
    return redirect(url_for("admin.manage_farmers"))


@admin_bp.route("/crops", methods=["GET", "POST"])
def manage_crops():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name and not Crop.query.filter_by(name=name).first():
            crop = Crop(
                name=name,
                season=request.form.get("season", "").strip(),
                avg_yield=request.form.get("avg_yield", "").strip(),
                water_requirement=request.form.get("water_requirement", "").strip(),
                market_demand=request.form.get("market_demand", "").strip(),
            )
            db.session.add(crop)
            db.session.commit()
            flash("Crop added successfully.", "success")
        else:
            flash("Crop already exists or name missing.", "error")
        return redirect(url_for("admin.manage_crops"))

    crops = Crop.query.order_by(Crop.name).all()
    return render_template("admin/manage_crops.html", crops=crops)


@admin_bp.route("/crops/<int:crop_id>/delete", methods=["POST"])
def delete_crop(crop_id):
    crop = Crop.query.get_or_404(crop_id)
    db.session.delete(crop)
    db.session.commit()
    flash("Crop removed.", "success")
    return redirect(url_for("admin.manage_crops"))


@admin_bp.route("/feedback")
def manage_feedback():
    feedback_list = (Feedback.query.order_by(Feedback.created_at.desc()).all())
    return render_template("admin/manage_feedback.html", feedback_list=feedback_list)


@admin_bp.route("/announcements", methods=["GET", "POST"])
def announcements():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()

        if not title:
            flash("Announcement title is required.", "error")
        elif len(message) < 10:
            flash("Announcement message should contain at least 10 characters.", "error")
        else:
            # FIX: previously this created ONE Notification row with both
            # farmer_id and admin_id left NULL, which violates the
            # "one or the other, never neither" rule in models.py and
            # meant the announcement was never actually visible to any
            # farmer (especially now that farmer.py's dashboard/notification
            # queries are correctly scoped by farmer_id).
            # Now we create one notification row per farmer so it shows
            # up on every farmer's dashboard/notifications list.
            farmer_ids = [f.id for f in Farmer.query.with_entities(Farmer.id).all()]

            for fid in farmer_ids:
                db.session.add(Notification(
                    farmer_id=fid,
                    title=title,
                    message=message,
                    type="admin_broadcast",
                ))
            db.session.commit()
            flash(f"Announcement published to {len(farmer_ids)} farmers.", "success")

        return redirect(url_for("admin.announcements"))

    notes = Notification.query.order_by(Notification.created_at.desc()).all()
    return render_template("admin/announcements.html", notes=notes)


@admin_bp.route("/schemes", methods=["GET", "POST"])
def manage_schemes():
    if request.method == "POST":
        scheme_id = request.form.get("scheme_id", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        link = request.form.get("link", "").strip()
        start_date_str = request.form.get("start_date", "").strip()
        end_date_str = request.form.get("end_date", "").strip()

        start_date = dt.strptime(start_date_str, "%Y-%m-%d").date() if start_date_str else None
        end_date = dt.strptime(end_date_str, "%Y-%m-%d").date() if end_date_str else None

        if not title:
            flash("Scheme title is required.", "error")
            return redirect(url_for("admin.manage_schemes"))

        if scheme_id:
            # ---- EDIT existing scheme ----
            scheme = GovernmentScheme.query.get_or_404(scheme_id)

            duplicate = GovernmentScheme.query.filter(
                GovernmentScheme.title == title,
                GovernmentScheme.id != scheme.id
            ).first()
            if duplicate:
                flash("Another scheme with this title already exists.", "error")
                return redirect(url_for("admin.manage_schemes", edit=scheme_id))

            scheme.title = title
            scheme.description = description
            scheme.link = link
            scheme.start_date = start_date
            scheme.end_date = end_date
            db.session.commit()
            flash("Scheme updated successfully.", "success")

        else:
            # ---- ADD new scheme ----
            if GovernmentScheme.query.filter_by(title=title).first():
                flash("A scheme with this title already exists.", "error")
            else:
                scheme = GovernmentScheme(
                    title=title,
                    description=description,
                    link=link,
                    start_date=start_date,
                    end_date=end_date,
                )
                db.session.add(scheme)
                db.session.commit()

                # Notify every farmer in-app, and email those with an
                # email on file. force_alert=True ensures the email goes
                # out regardless of priority thresholds.
                broadcast_to_all_farmers(
                    title=f"New Government Scheme: {title}",
                    message=description or "A new government scheme has been added. Check the Schemes page for details.",
                    priority="high",
                    action_url=url_for("farmer.schemes"),
                    force_alert=True,
                )

                flash("Scheme added successfully.", "success")

        return redirect(url_for("admin.manage_schemes"))

    # ---- GET request ----
    edit_id = request.args.get("edit")
    edit_scheme = GovernmentScheme.query.get(edit_id) if edit_id else None

    schemes_list = GovernmentScheme.query.order_by(GovernmentScheme.id.desc()).all()
    return render_template(
        "admin/manage_schemes.html",
        schemes=schemes_list,
        edit_scheme=edit_scheme
    )


@admin_bp.route("/schemes/<int:scheme_id>/delete", methods=["POST"])
def delete_scheme(scheme_id):
    scheme = GovernmentScheme.query.get_or_404(scheme_id)
    db.session.delete(scheme)
    db.session.commit()
    flash("Scheme removed.", "success")
    return redirect(url_for("admin.manage_schemes"))


@admin_bp.route("/reports")
def reports():
    recs = Recommendation.query.order_by(Recommendation.created_at.desc()).limit(200).all()
    yields = YieldPrediction.query.order_by(YieldPrediction.created_at.desc()).limit(200).all()
    fertilizers = FertilizerRecommendation.query.order_by(FertilizerRecommendation.created_at.desc()).limit(200).all()
    diseases = DiseaseDetection.query.order_by(DiseaseDetection.created_at.desc()).limit(200).all()

    # Build a unified list for the "All Reports" tab, each tagged with its type
    combined = []

    for r in recs:
        combined.append({
            "type": "Crop Recommendation",
            "farmer": r.farmer.full_name,
            "detail": f"{r.recommended_crop} ({r.confidence_score}% confidence)",
            "date": r.created_at,
        })

    for y in yields:
        combined.append({
            "type": "Yield Prediction",
            "farmer": y.farmer.full_name,
            "detail": f"{y.crop_name} — {y.predicted_yield} {y.yield_unit or ''}".strip(),
            "date": y.created_at,
        })

    for f in fertilizers:
        combined.append({
            "type": "Fertilizer",
            "farmer": f.farmer.full_name,
            "detail": f"{f.crop_name} — {f.recommended_fertilizer}",
            "date": f.created_at,
        })

    for d in diseases:
        combined.append({
            "type": "Disease Detection",
            "farmer": d.farmer.full_name,
            "detail": f"{d.crop_name} — {d.detected_disease} ({d.confidence_score}%)",
            "date": d.created_at,
        })

    combined.sort(key=lambda x: x["date"], reverse=True)

    return render_template(
        "admin/reports.html",
        combined=combined,
        recs=recs,
        yields=yields,
        fertilizers=fertilizers,
        diseases=diseases,
    )


@admin_bp.route("/reports/delete/<report_type>/<int:report_id>", methods=["POST"])
def delete_report(report_type, report_id):
    model_map = {
        "recommendation": Recommendation,
        "fertilizer": FertilizerRecommendation,
        "yield": YieldPrediction,
        "disease": DiseaseDetection,
    }

    model = model_map.get(report_type)
    if not model:
        flash("Invalid report type.", "error")
        return redirect(url_for("admin.reports"))

    record = model.query.get_or_404(report_id)
    db.session.delete(record)
    db.session.commit()
    flash("Report deleted successfully.", "success")

    # NEW: return to the same tab the admin was on, instead of
    # defaulting back to "All Reports"
    active_tab = request.form.get("active_tab", "all")
    return redirect(url_for("admin.reports", tab=active_tab))