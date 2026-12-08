from flask import Flask, render_template_string, request
import os
from datetime import datetime

app = Flask(__name__)

os.makedirs("photos", exist_ok=True)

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

<video id="camera" autoplay playsinline
style="width:100%;max-width:400px;border-radius:12px"></video>

<br><br>
<button id="start">باز کردن دوربین سلفی</button>
<button id="capture">گرفتن عکس</button>

<canvas id="canvas" style="display:none"></canvas>
<p id="status"></p>

<script>
const video = document.getElementById("camera");
const canvas = document.getElementById("canvas");
const status = document.getElementById("status");

document.getElementById("start").onclick = async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user" },
      audio: false
    });
    video.srcObject = stream;
    status.textContent = "دوربین فعال شد.";
  } catch (error) {
    status.textContent = "اجازه دوربین داده نشد یا دوربین در دسترس نیست.";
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
    const data = new FormData();
    data.append("photo", blob, "selfie.jpg");

    const response = await fetch("/upload", {
      method: "POST",
      body: data
    });

    status.textContent = response.ok
      ? "عکس با موفقیت ارسال شد."
      : "ارسال عکس ناموفق بود.";
  }, "image/jpeg");
};
</script>
</body>
</html>
"""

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

if __name__ == "__main__":
    app.run(debug=True)