import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_session import Session
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError
from email_validator import validate_email, EmailNotValidError

from config import Config
from extensions import db, bcrypt, csrf, server_session
from models import User, Credential
from security import (
    derive_vault_key, encrypt_password, decrypt_password,
    valid_website, valid_text
)

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["SESSION_FILE_DIR"], exist_ok=True)
    db.init_app(app)
    bcrypt.init_app(app)
    csrf.init_app(app)
    server_session.init_app(app)

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id") or not session.get("vault_key"):
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Please log in again."}), 401
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.context_processor
    def inject_csrf_token():
        from flask_wtf.csrf import generate_csrf
        return {"csrf_token": generate_csrf}

    @app.route("/")
    def home():
        return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            master_password = request.form.get("master_password", "")
            confirm = request.form.get("confirm_password", "")

            if not valid_text(full_name, 80):
                flash("Please enter your name (maximum 80 characters).", "danger")
            else:
                try:
                    email = validate_email(email, check_deliverability=False).normalized
                    if len(master_password) < 10:
                        raise ValueError("Master password must be at least 10 characters.")
                    if master_password != confirm:
                        raise ValueError("Passwords do not match.")
                    if User.query.filter_by(email=email).first():
                        raise ValueError("An account with this email already exists.")

                    import secrets
                    salt = secrets.token_bytes(16)
                    user = User(
                        full_name=full_name,
                        email=email,
                        password_hash=bcrypt.generate_password_hash(master_password).decode("utf-8"),
                        kdf_salt=salt,
                    )
                    db.session.add(user)
                    db.session.commit()
                    flash("Account created. Please log in.", "success")
                    return redirect(url_for("login"))
                except (EmailNotValidError, ValueError) as exc:
                    flash(str(exc), "danger")
                except IntegrityError:
                    db.session.rollback()
                    flash("That email is already registered.", "danger")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("master_password", "")
            user = User.query.filter_by(email=email).first()
            if user and bcrypt.check_password_hash(user.password_hash, password):
                session.clear()
                session["user_id"] = user.id
                session["vault_key"] = derive_vault_key(password, user.kdf_salt).decode("utf-8")
                session["full_name"] = user.full_name
                return redirect(url_for("dashboard"))
            flash("Invalid email or master password.", "danger")
        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        return render_template("dashboard.html", full_name=session.get("full_name", "User"))

    @app.route("/settings")
    @login_required
    def settings():
        user = db.session.get(User, session["user_id"])
        return render_template("settings.html", user=user)

    @app.route("/api/credentials", methods=["GET", "POST"])
    @login_required
    def credentials_api():
        user_id = session["user_id"]
        key = session["vault_key"].encode("utf-8")

        if request.method == "GET":
            rows = Credential.query.filter_by(user_id=user_id).order_by(Credential.created_at.desc()).all()
            # Passwords are not returned until the user is authenticated.
            result = []
            for row in rows:
                try:
                    password = decrypt_password(row.encrypted_password, key)
                except Exception:
                    return jsonify({"error": "Could not decrypt a vault item. Please log in again."}), 403
                result.append({
                    "id": row.id, "website": row.website,
                    "username": row.username, "password": password
                })
            return jsonify(result)

        data = request.get_json(silent=True) or {}
        website = (data.get("website") or "").strip()
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""

        if not valid_website(website):
            return jsonify({"error": "Enter a valid website or http(s) URL."}), 400
        if not valid_text(username, 255):
            return jsonify({"error": "Username/email is required (maximum 255 characters)."}), 400
        if not valid_text(password, 2000):
            return jsonify({"error": "Password is required (maximum 2000 characters)."}), 400

        item = Credential(
            user_id=user_id,
            website=website,
            username=username,
            encrypted_password=encrypt_password(password, key),
        )
        db.session.add(item)
        db.session.commit()
        return jsonify({"message": "Credential saved.", "id": item.id}), 201

    @app.route("/api/credentials/<int:item_id>", methods=["DELETE"])
    @login_required
    def delete_credential(item_id):
        item = Credential.query.filter_by(id=item_id, user_id=session["user_id"]).first_or_404()
        db.session.delete(item)
        db.session.commit()
        return jsonify({"message": "Credential deleted."})

    @app.errorhandler(400)
    def bad_request(error):
        # Includes CSRF validation failures.
        if request.path.startswith("/api/"):
            return jsonify({"error": "Invalid request or CSRF token expired. Refresh the page and try again."}), 400
        return "Invalid request or CSRF token expired. Please refresh and try again.", 400

    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == "__main__":
    # Debug mode is for local development only. Never use it in production.
    app.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG", "0") == "1")
