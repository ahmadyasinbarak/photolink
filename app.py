from flask import Flask, render_template_string, request, redirect, session, send_from_directory
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "temporary-secret-key")

os.makedirs("photos", exist_ok=True)

USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
PASSWORD = os.environ.get("ADMIN_PASSWORD", "123")

PAGE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PhotoLink</title>
</head>
<body style="text-align:center;font-family:Arial;padding:20px">
<h2>PhotoLink</h2>
<p>برای گرفتن عکس، اجازه دسترسی به دوربین را بدهید.</p>
<video id="camera" autoplay playsinline style="width:100%;max-width:400px;border-radius:12px"></video>
<br><br>
<button id="start">باز کردن دوربین سلفی</button>
<button id="capture">گرفتن عکس</button>
<canvas id="canvas" style="display:none"></canvas>
<p id="status"></p>
<p><a href="/admin">ورود مدیر</a></p>
<script>
const video = document.getElementById("camera");
const canvas = document.getElementById("canvas");
const status = document.getElementById("status");

document.getElementById("start").onclick = async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user" }, audio: false
    });
    video.srcObject = stream;
    await video.play();
    status.textContent = "دوربین فعال شد.";
  } catch (error) {
    status.textContent = "دسترسی به دوربین ممکن نشد.";
  }
};

document.getElementById("capture").onclick = () => {
  if (!video.srcObject || !video.videoWidth) {
    status.textContent = "ابتدا دوربین را باز کنید.";
    return;
  }
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  canvas.toBlob(async (blob) => {
    if (!blob) {
      status.textContent = "ساخت عکس ناموفق بود.";
      return;
    }
    const data = new FormData();
    data.append("photo", blob, "selfie.jpg");
    try {
      const response = await fetch("/upload", {method: "POST", body: data});
      status.textContent = response.ok ? "عکس با موفقیت ارسال شد." : "ارسال عکس ناموفق بود.";
    } catch (error) {
      status.textContent = "خطا در ارسال عکس.";
    }
  }, "image/jpeg");
};
</script>
</body>
</html>
"""

LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ورود مدیر</title>
<body style="font-family:Arial;text-align:center;padding:30px">
<h2>ورود مدیر PhotoLink</h2>
<form method="post">
<input name="username" placeholder="نام کاربری" required><br><br>
<input name="password" type="password" placeholder="رمز عبور" required><br><br>
<button type="submit">ورود</button>
</form>
<p>{{ error }}</p>
</body>
</html>
"""

def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect("/admin")
        return func(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    return render_template_string(PAGE)

@app.route("/upload", methods=["POST"])
def upload():
    photo = request.files.get("photo")
    if not photo:
        return "No photo", 400
    filename = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".jpg"
    photo.save(os.path.join("photos", filename))
    return "OK"

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("username") == USERNAME and request.form.get("password") == PASSWORD:
            session["admin"] = True
            return redirect("/admin/photos")
        return render_template_string(LOGIN_PAGE, error="نام کاربری یا رمز اشتباه است.")
    return render_template_string(LOGIN_PAGE, error="")

@app.route("/admin/photos")
@admin_required
def admin_photos():
    files = sorted(os.listdir("photos"), reverse=True)
    html = "<html lang='fa' dir='rtl'><meta charset='UTF-8'><body style='font-family:Arial;text-align:center'>"
    html += "<h2>عکس‌های ارسال‌شده</h2><a href='/logout'>خروج</a><hr>"
    for filename in files:
        html += f"<p><a href='/photos/{filename}' target='_blank'>{filename}</a></p>"
    html += "</body></html>"
    return html

@app.route("/photos/<path:filename>")
@admin_required
def get_photo(filename):
    return send_from_directory("photos", filename)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin")

if __name__ == "__main__":
    app.run(debug=True)
