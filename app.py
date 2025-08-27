from flask import Flask, request, render_template, send_file, redirect, url_for, flash
import os
import re
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader, PdfWriter

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")

# Configure upload settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")
ALLOWED_EXTENSIONS = {"pdf"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET"]) 
def index():
    return render_template("index.html")


@app.route("/sort", methods=["POST"]) 
def sort_pdf():
    if "file" not in request.files:
        flash("No file part in the request")
        return redirect(url_for("index"))

    file = request.files["file"]
    if file.filename == "":
        flash("No selected file")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("Only PDF files are allowed")
        return redirect(url_for("index"))

    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(input_path)

    try:
        output_filename = os.path.splitext(filename)[0] + "-sorted.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)

        # Perform sorting
        sort_pdf_pages_by_enrollment(input_pdf_path=input_path, output_pdf_path=output_path)

        return send_file(output_path, as_attachment=True, download_name=output_filename)
    except Exception as exc:
        flash(f"Failed to process PDF: {exc}")
        return redirect(url_for("index"))


def sort_pdf_pages_by_enrollment(input_pdf_path: str, output_pdf_path: str) -> None:
    reader = PdfReader(input_pdf_path)
    writer = PdfWriter()

    # Capture pages that contain enrollment numbers
    pages_with_enroll = []

    # Enrollment regex; adjust as needed. Example matches 2023BAXX001, 2023BAXX123
    pattern = re.compile(r"2023BAXX\d{3}")

    for index, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        match = pattern.search(text)
        if match:
            enrollment_no = match.group(0)
            last4 = enrollment_no[-4:]
            pages_with_enroll.append((last4, index, page))

    # Sort pages by the last 4 digits of the enrollment number
    pages_with_enroll.sort(key=lambda item: item[0])

    for _, _, page in pages_with_enroll:
        writer.add_page(page)

    with open(output_pdf_path, "wb") as output_file:
        writer.write(output_file)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)