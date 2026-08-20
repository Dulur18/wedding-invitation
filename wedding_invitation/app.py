import os
import sqlite3
from pathlib import Path
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_from_directory
)
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "wedding.db"
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
_default_password = os.getenv("ADMIN_PASSWORD", "nikah123")
ADMIN_PASSWORD_HASH = os.getenv(
    "ADMIN_PASSWORD_HASH",
    generate_password_hash(_default_password)
)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    conn = db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            bride_name TEXT,
            groom_name TEXT,
            bride_full_name TEXT,
            groom_full_name TEXT,
            wedding_date TEXT,
            wedding_time TEXT,
            venue_name TEXT,
            venue_address TEXT,
            maps_url TEXT,
            opening_text TEXT,
            story_text TEXT,
            bank_name TEXT,
            bank_account TEXT,
            bank_holder TEXT,
            whatsapp TEXT,
            hero_photo TEXT,
            photo_1 TEXT,
            photo_2 TEXT,
            photo_3 TEXT,
            photo_4 TEXT
        );

        CREATE TABLE IF NOT EXISTS rsvp (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guest_name TEXT NOT NULL,
            attendance TEXT NOT NULL,
            guest_count INTEGER DEFAULT 1,
            message TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)

    exists = conn.execute("SELECT id FROM settings WHERE id = 1").fetchone()
    if not exists:
        conn.execute("""
            INSERT INTO settings (
                id, bride_name, groom_name, bride_full_name, groom_full_name,
                wedding_date, wedding_time, venue_name, venue_address, maps_url,
                opening_text, story_text, bank_name, bank_account, bank_holder,
                whatsapp
            ) VALUES (
                1, 'Alya', 'Raka', 'Alya Putri', 'Raka Pratama',
                '2026-12-12', '10:00 - selesai',
                'Gedung Pernikahan', 'Jakarta, Indonesia', '',
                'Dengan memohon rahmat dan ridho Tuhan Yang Maha Esa, kami mengundang Bapak/Ibu/Saudara/i untuk hadir di hari bahagia kami.',
                'Dua perjalanan, satu tujuan. Terima kasih telah menjadi bagian dari kisah kami.',
                'BCA', '1234567890', 'Alya Putri', '6281234567890'
            )
        """)
    conn.commit()
    conn.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def home():
    conn = db()
    settings = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    conn.close()
    guest = request.args.get("to", "Tamu Undangan")
    return render_template("index.html", settings=settings, guest=guest)


@app.post("/rsvp")
def rsvp():
    name = request.form.get("guest_name", "").strip()
    attendance = request.form.get("attendance", "").strip()
    count = request.form.get("guest_count", "1").strip()
    message = request.form.get("message", "").strip()

    if not name or attendance not in {"Hadir", "Tidak Hadir"}:
        flash("Mohon lengkapi nama dan status kehadiran.", "error")
        return redirect(url_for("home") + "#rsvp")

    try:
        count = max(1, min(int(count), 10))
    except ValueError:
        count = 1

    conn = db()
    conn.execute(
        "INSERT INTO rsvp (guest_name, attendance, guest_count, message) VALUES (?, ?, ?, ?)",
        (name, attendance, count, message)
    )
    conn.commit()
    conn.close()

    flash("Terima kasih, konfirmasi Anda sudah tersimpan.", "success")
    return redirect(url_for("home") + "#rsvp")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Username atau password salah.", "error")
    return render_template("login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin")
@login_required
def admin():
    conn = db()
    settings = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    rsvps = conn.execute("SELECT * FROM rsvp ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("admin.html", settings=settings, rsvps=rsvps)


@app.post("/admin/update")
@login_required
def admin_update():
    text_fields = [
        "bride_name", "groom_name", "bride_full_name", "groom_full_name",
        "wedding_date", "wedding_time", "venue_name", "venue_address",
        "maps_url", "opening_text", "story_text", "bank_name",
        "bank_account", "bank_holder", "whatsapp"
    ]

    conn = db()

    values = [request.form.get(field, "").strip() for field in text_fields]
    set_clause = ", ".join(f"{field} = ?" for field in text_fields)
    conn.execute(f"UPDATE settings SET {set_clause} WHERE id = 1", values)

    for field in ["hero_photo", "photo_1", "photo_2", "photo_3", "photo_4"]:
        file = request.files.get(field)
        if file and file.filename and allowed_file(file.filename):
            ext = secure_filename(file.filename).rsplit(".", 1)[1].lower()
            filename = f"{field}.{ext}"
            destination = UPLOAD_FOLDER / filename
            file.save(destination)
            conn.execute(f"UPDATE settings SET {field} = ? WHERE id = 1", (filename,))

    conn.commit()
    conn.close()

    flash("Data undangan berhasil diperbarui.", "success")
    return redirect(url_for("admin"))


@app.post("/admin/rsvp/delete/<int:rsvp_id>")
@login_required
def delete_rsvp(rsvp_id):
    conn = db()
    conn.execute("DELETE FROM rsvp WHERE id = ?", (rsvp_id,))
    conn.commit()
    conn.close()
    flash("Data RSVP dihapus.", "success")
    return redirect(url_for("admin"))


@app.errorhandler(413)
def file_too_large(_):
    flash("Ukuran file terlalu besar. Maksimum 8 MB per file.", "error")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
