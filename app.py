
import os
import json
import uuid
import hmac
from pathlib import Path
from functools import wraps

from flask import (
    Flask, request, redirect, url_for,
    session, send_from_directory, abort,
    render_template_string, flash
)
from werkzeug.utils import secure_filename


# =========================
# إعدادات المتجر
# =========================

BASE_DIR = Path(__file__).resolve().parent
UPLOADS = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"
DB_FILE = DATA_DIR / "apps.json"

UPLOADS.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

SECRET_KEY = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY is missing or too short")

if not ADMIN_PASSWORD:
    raise RuntimeError("ADMIN_PASSWORD is missing")


app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False


# =========================
# قاعدة بيانات التطبيقات
# =========================

def get_apps():
    if not DB_FILE.exists():
        return []

    try:
        with open(DB_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_apps(apps):
    with open(DB_FILE, "w", encoding="utf-8") as file:
        json.dump(apps, file, ensure_ascii=False, indent=4)


# =========================
# الحماية
# =========================

def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = uuid.uuid4().hex
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


def check_csrf():
    token = request.form.get("csrf_token", "")
    saved = session.get("csrf_token", "")
    return bool(saved and token and hmac.compare_digest(token, saved))


# =========================
# تصميم المتجر
# =========================

STYLE = """
<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: #101010;
    color: #f5f5f5;
    font-family: Arial, sans-serif;
    direction: rtl;
}

header {
    background: #171717;
    border-bottom: 1px solid #b99535;
    padding: 22px 15px;
    text-align: center;
}

header h1 {
    color: #d8b34d;
    margin: 0;
    font-size: 27px;
}

header p {
    color: #aaa;
    margin-bottom: 0;
}

.container {
    width: 92%;
    max-width: 950px;
    margin: 25px auto;
}

.card {
    background: #1b1b1b;
    border: 1px solid #333;
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 17px;
}

input, textarea, select {
    width: 100%;
    padding: 13px;
    margin: 8px 0;
    background: #111;
    border: 1px solid #444;
    border-radius: 8px;
    color: white;
    font-size: 15px;
}

button, .btn {
    display: inline-block;
    background: #c6a13b;
    color: #111;
    border: none;
    border-radius: 8px;
    padding: 12px 18px;
    font-weight: bold;
    cursor: pointer;
    text-decoration: none;
    margin-top: 8px;
}

button:hover, .btn:hover {
    background: #e4c35e;
}

.app-image {
    width: 90px;
    height: 90px;
    object-fit: cover;
    border-radius: 15px;
    background: #333;
}

.app-title {
    color: #e0bd54;
    margin: 0 0 8px;
}

.muted {
    color: #aaa;
    line-height: 1.7;
}

.row {
    display: flex;
    gap: 15px;
    align-items: center;
}

.row-content {
    flex: 1;
    min-width: 0;
}

.danger {
    background: #a83232;
    color: white;
}

.alert {
    background: #292313;
    color: #e8c65c;
    padding: 12px;
    border-radius: 8px;
    margin-bottom: 12px;
}

footer {
    text-align: center;
    color: #777;
    padding: 25px;
}

@media(max-width: 500px) {
    .row {
        align-items: flex-start;
    }

    .app-image {
        width: 70px;
        height: 70px;
    }
}
</style>
"""


# =========================
# الصفحة الرئيسية
# =========================

HOME_HTML = """
<!DOCTYPE html>
<html lang="ar">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>سكلانص BRAND STORE</title>
""" + STYLE + """
</head>
<body>

<header>
    <h1>سكلانص BRAND STORE</h1>
    <p>متجرك لتحميل التطبيقات</p>
</header>

<div class="container">

    {% with messages = get_flashed_messages() %}
      {% for message in messages %}
        <div class="alert">{{ message }}</div>
      {% endfor %}
    {% endwith %}

    {% if apps %}
        {% for item in apps %}
        <div class="card">
            <div class="row">

                {% if item.get("image") %}
                <img class="app-image"
                     src="{{ url_for('uploaded_file', filename=item['image']) }}"
                     alt="صورة التطبيق">
                {% endif %}

                <div class="row-content">
                    <h3 class="app-title">{{ item.name }}</h3>
                    <div class="muted">
                        {{ item.description }}
                    </div>
                    <p class="muted">
                        التصنيف: {{ item.category }}
                    </p>

                    <a class="btn"
                       href="{{ url_for('download', filename=item.apk) }}">
                       تحميل التطبيق
                    </a>
                    <p class="muted">
                        عدد التحميلات: {{ item.get("downloads", 0) }}
                    </p>
                </div>

            </div>
        </div>
        {% endfor %}
    {% else %}
        <div class="card" style="text-align:center">
            <h3 class="app-title">أهلًا بك في سكلانص</h3>
            <p class="muted">لا توجد تطبيقات مضافة حاليًا.</p>
        </div>
    {% endif %}

</div>

<footer>
    سكلانص BRAND STORE
</footer>

</body>
</html>
"""


# =========================
# صفحة تسجيل الدخول
# =========================

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="ar">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>دخول المدير</title>
""" + STYLE + """
</head>
<body>

<header>
    <h1>دخول المدير</h1>
</header>

<div class="container">
    <div class="card">
        <h3 class="app-title">تسجيل الدخول</h3>

        {% with messages = get_flashed_messages() %}
          {% for message in messages %}
            <div class="alert">{{ message }}</div>
          {% endfor %}
        {% endwith %}

        <form method="POST">
            <input type="hidden" name="csrf_token"
                   value="{{ csrf_token() }}">

            <input type="password"
                   name="password"
                   placeholder="كلمة مرور المدير"
                   required>

            <button type="submit">دخول</button>
        </form>

        <a class="btn" href="{{ url_for('home') }}">العودة للمتجر</a>
    </div>
</div>

</body>
</html>
"""


# =========================
# لوحة التحكم
# =========================

ADMIN_HTML = """
<!DOCTYPE html>
<html lang="ar">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>لوحة التحكم</title>
""" + STYLE + """
</head>
<body>

<header>
    <h1>لوحة تحكم سكلانص</h1>
    <p>إدارة التطبيقات</p>
</header>

<div class="container">

    {% with messages = get_flashed_messages() %}
      {% for message in messages %}
        <div class="alert">{{ message }}</div>
      {% endfor %}
    {% endwith %}

    <div class="card">
        <h3 class="app-title">إضافة تطبيق جديد</h3>

        <form method="POST"
              action="{{ url_for('add_app') }}"
              enctype="multipart/form-data">

            <input type="hidden" name="csrf_token"
                   value="{{ csrf_token() }}">

            <input type="text"
                   name="name"
                   placeholder="اسم التطبيق"
                   required>

            <textarea name="description"
                      placeholder="وصف التطبيق"
                      required></textarea>

            <input type="text"
                   name="category"
                   placeholder="تصنيف التطبيق"
                   required>

            <label>ملف التطبيق APK</label>
            <input type="file"
                   name="apk"
                   accept=".apk"
                   required>

            <label>صورة التطبيق</label>
            <input type="file"
                   name="image"
                   accept=".png,.jpg,.jpeg,.webp">

            <button type="submit">إضافة التطبيق</button>
        </form>
    </div>

    <h3 class="app-title">التطبيقات الموجودة</h3>

    {% for item in apps %}
    <div class="card">
        <h3>{{ item.name }}</h3>
        <p class="muted">{{ item.description }}</p>

        <form method="POST"
              action="{{ url_for('delete_app', app_id=item.id) }}"
              onsubmit="return confirm('هل أنت متأكد من حذف التطبيق؟')">

            <input type="hidden" name="csrf_token"
                   value="{{ csrf_token() }}">

            <button class="danger" type="submit">حذف التطبيق</button>
        </form>
    </div>
    {% else %}
    <div class="card">
        <p class="muted">لا توجد تطبيقات حتى الآن.</p>
    </div>
    {% endfor %}

    <a class="btn" href="{{ url_for('home') }}">عرض المتجر</a>
    <a class="btn danger" href="{{ url_for('logout') }}">تسجيل الخروج</a>

</div>

</body>
</html>
"""


# =========================
# الصفحة الرئيسية
# =========================

@app.route("/")
def home():
    return render_template_string(
        HOME_HTML,
        apps=get_apps()
    )


# =========================
# تسجيل دخول المدير
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        if not check_csrf():
            abort(400)

        password = request.form.get("password", "")

        if hmac.compare_digest(password, ADMIN_PASSWORD):
            session.clear()
            session["admin"] = True
            return redirect(url_for("dashboard"))

        flash("كلمة المرور غير صحيحة.")

    return render_template_string(LOGIN_HTML)


# =========================
# لوحة المدير
# =========================

@app.route("/admin")
@admin_required
def dashboard():
    return render_template_string(
        ADMIN_HTML,
        apps=get_apps()
    )


# =========================
# إضافة تطبيق
# =========================

@app.route("/add", methods=["POST"])
@admin_required
def add_app():

    if not check_csrf():
        abort(400)

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "").strip()

    apk = request.files.get("apk")
    image = request.files.get("image")

    if not name or not description or not category:
        flash("من فضلك أكمل بيانات التطبيق.")
        return redirect(url_for("dashboard"))

    if not apk or not apk.filename:
        flash("يجب اختيار ملف APK.")
        return redirect(url_for("dashboard"))

    if not apk.filename.lower().endswith(".apk"):
        flash("الملف المختار ليس APK.")
        return redirect(url_for("dashboard"))

    app_id = uuid.uuid4().hex

    apk_name = app_id + ".apk"
    apk.save(UPLOADS / apk_name)

    image_name = ""

    if image and image.filename:
        original_image = secure_filename(image.filename)
        extension = Path(original_image).suffix.lower()

        if extension not in [".png", ".jpg", ".jpeg", ".webp"]:
            (UPLOADS / apk_name).unlink(missing_ok=True)
            flash("صيغة الصورة غير مدعومة.")
            return redirect(url_for("dashboard"))

        image_name = app_id + extension
        image.save(UPLOADS / image_name)

    apps = get_apps()

    apps.append({
        "id": app_id,
        "name": name,
        "description": description,
        "category": category,
        "apk": apk_name,
        "image": image_name,
        "downloads": 0
    })

    save_apps(apps)

    flash("تمت إضافة التطبيق بنجاح.")
    return redirect(url_for("dashboard"))


# =========================
# حذف تطبيق
# =========================

@app.route("/delete/<app_id>", methods=["POST"])
@admin_required
def delete_app(app_id):

    if not check_csrf():
        abort(400)

    apps = get_apps()
    remaining = []

    for item in apps:

        if item.get("id") == app_id:

            apk_name = item.get("apk", "")
            image_name = item.get("image", "")

            if apk_name:
                (UPLOADS / apk_name).unlink(missing_ok=True)

            if image_name:
                (UPLOADS / image_name).unlink(missing_ok=True)

        else:
            remaining.append(item)

    save_apps(remaining)

    flash("تم حذف التطبيق.")
    return redirect(url_for("dashboard"))


# =========================
# عرض الصور والملفات
# =========================

@app.route("/files/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOADS, filename)


# =========================
# تنزيل التطبيقات
# =========================

@app.route("/download/<path:filename>")
def download(filename):

    if not filename.lower().endswith(".apk"):
        abort(404)

    if not (UPLOADS / filename).is_file():
        abort(404)

    if request.method == "GET":
        apps = get_apps()
        for item in apps:
            if item.get("apk") == filename:
                item["downloads"] = item.get("downloads", 0) + 1
                save_apps(apps)
                break

    return send_from_directory(
        UPLOADS,
        filename,
        as_attachment=True
    )


# =========================
# تسجيل الخروج
# =========================

@app.route("/logout")
@admin_required
def logout():
    session.clear()
    return redirect(url_for("home"))


# =========================
# تشغيل السيرفر
# =========================

if __name__ == "__main__":
    print("SKALANS BRAND STORE SERVER STARTED")
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )

