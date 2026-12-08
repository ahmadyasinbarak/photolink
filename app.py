from flask import Flask, render_template_string, request, redirect, session, send_from_directory
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "temporary-secret-key")

os.makedirs("photos", exist_ok=True)

USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
PASSWORD = os.environ.get("ADMIN_PASSWORD", "123")

# صفحه‌ی اصلی: کاملاً شفاف. کاربر می‌بیند دوربین چه زمانی باز می‌شود (پیش‌نمایش زنده)
# و خودش با زدن دکمه، عکس را می‌گیرد و ارسال می‌کند. هیچ کاری پنهانی انجام نمی‌شود.
PAGE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PhotoLink</title>
<style>
  body{font-family:Arial, sans-serif; text-align:center; padding:20px; background:#f7f7f9; color:#222}
  .card{max-width:420px; margin:0 auto; background:#fff; border-radius:14px; padding:20px; box-shadow:0 2px 10px rgba(0,0,0,.08)}
  video{width:100%; border-radius:12px; background:#000; display:none}
  button{padding:10px 18px; margin:6px; border-radius:8px; border:none; font-size:15px; cursor:pointer}
  #start{background:#2563eb; color:#fff}
  #capture{background:#16a34a; color:#fff}
  #capture:disabled, #start:disabled{opacity:.5; cursor:not-allowed}
  #status{margin-top:10px; font-size:14px; color:#444}
  #notice{font-size:13px; color:#555; background:#fef9c3; padding:10px; border-radius:8px; margin-bottom:14px; text-align:right}
  #preview{max-width:100%; border-radius:10px; margin-top:10px; display:none}
</style>
</head>
<body>
<div class="card">
  <h2>PhotoLink</h2>
  <div id="notice">
    این صفحه با بارگذاری، از شما اجازه‌ی دسترسی به دوربین را می‌خواهد.
    اگر اجازه بدهید، تصویر زنده‌ی دوربین بلافاصله همین‌جا روی صفحه نمایش داده می‌شود.
    عکس فقط وقتی گرفته و ارسال می‌شود که خودتان روی «گرفتن و ارسال عکس» بزنید.
  </div>

  <video id="camera" autoplay playsinline></video>
  <img id="preview" alt="پیش‌نمایش عکس گرفته‌شده">
  <br>
  <button id="switch" style="display:none;background:#6b7280;color:#fff">تعویض دوربین (جلو/عقب)</button>
  <br>
  <button id="capture" disabled>گرفتن و ارسال عکس</button>
  <canvas id="canvas" style="display:none"></canvas>
  <p id="status"></p>
  <p><a href="/admin">ورود مدیر</a></p>
</div>

<script>
const video = document.getElementById("camera");
const canvas = document.getElementById("canvas");
const preview = document.getElementById("preview");
const status = document.getElementById("status");
const captureBtn = document.getElementById("capture");
const switchBtn = document.getElementById("switch");

let currentStream = null;
let facingMode = "user"; // جلو به‌صورت پیش‌فرض؛ کاربر می‌تواند تعویض کند

async function openCamera(mode) {
  // دوربین قبلی را متوقف می‌کنیم تا دوربین دیگری در پس‌زمینه روشن نماند
  if (currentStream) {
    currentStream.getTracks().forEach(track => track.stop());
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: mode }, audio: false
    });
    currentStream = stream;
    video.srcObject = stream;
    video.style.display = "block";
    await video.play();
    captureBtn.disabled = false;
    switchBtn.style.display = "inline-block";
    status.textContent = "دوربین فعال است. تصویر زنده روی صفحه نمایش داده می‌شود.";
  } catch (error) {
    status.textContent = "دسترسی به دوربین داده نشد یا ممکن نشد.";
  }
}

switchBtn.onclick = () => {
  facingMode = facingMode === "user" ? "environment" : "user";
  openCamera(facingMode);
};

// به‌محض بارگذاری صفحه، درخواست دسترسی به دوربین زده می‌شود (مرورگر خودش
// پنجره‌ی اجازه را نشان می‌دهد). اگر کاربر اجازه بدهد، ویدیوی زنده بلافاصله دیده می‌شود.
window.addEventListener("DOMContentLoaded", () => {
  openCamera(facingMode);
});

captureBtn.onclick = () => {
  if (!video.srcObject || !video.videoWidth) {
    status.textContent = "ابتدا دوربین را باز کنید.";
    return;
  }
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);

  // پیش‌نمایش عکس گرفته‌شده را به خود کاربر هم نشان می‌دهیم، تا شفاف باشد چه چیزی ارسال می‌شود
  preview.src = canvas.toDataURL("image/jpeg");
  preview.style.display = "block";

  canvas.toBlob(async (blob) => {
    if (!blob) {
      status.textContent = "ساخت عکس ناموفق بود.";
      return;
    }
    const data = new FormData();
    data.append("photo", blob, "photo.jpg");
    try {
      const response = await fetch("/upload", {method: "POST", body: data});
      status.textContent = response.ok ? "عکس با موفقیت ارسال شد." : "ارسال عکس ناموفق بود.";
    } catch (error) {
      status.textContent = "خطا در ارسال عکس.";
    }
  }, "image/jpeg");
};

// وقتی کاربر صفحه را ترک می‌کند، دوربین را خاموش می‌کنیم
window.addEventListener("beforeunload", () => {
  if (currentStream) currentStream.getTracks().forEach(t => t.stop());
});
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
