# Secure Password Manager & Credential Vault

A beginner-friendly Flask full-stack project for an MCA Web Technology course.

## Features
- User registration and login
- bcrypt hash for the master password
- Per-user vault key derived with PBKDF2-HMAC-SHA256
- Fernet encryption for saved website passwords
- SQLite database using SQLAlchemy ORM
- Server-side sessions with HTTP-only cookies
- CSRF protection for form and API requests
- Credential add, list, search, copy and delete
- Basic password-strength feedback

## Setup (Windows / VS Code)

1. Install Python 3.10 or newer.
2. Open this project folder in VS Code.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\activate
   ```

4. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`. Generate a strong secret key:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Paste the output as `SECRET_KEY` in `.env`.

6. Start the app:

   ```powershell
   python app.py
   ```

7. Open `http://127.0.0.1:5000` in your browser and register.

## Project structure

```text
secure_password_manager/
├── app.py
├── config.py
├── extensions.py
├── models.py
├── security.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── settings.html
└── static/
    ├── css/style.css
    └── js/
        ├── register.js
        └── dashboard.js
```

## Important security notes for a college project
- This is an educational starter, not a production password manager.
- Use HTTPS and set `COOKIE_SECURE=1` in production.
- Never deploy with Flask debug mode enabled.
- Back up the database and server-side session storage securely.
- The vault key is held in the server-side session while logged in. Protect the server and session directory.
- Clipboard clearing is best-effort: browsers may block clipboard read/write permissions.
- Fernet uses authenticated symmetric encryption. It does not expose the saved password as plaintext in the database.
- If you change or forget the master password, the current design cannot decrypt the vault. A real product needs a carefully designed recovery/re-encryption process.
- Consider rate limiting, password reset design, audit logging, CSP headers, dependency updates and security testing before production use.
