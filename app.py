"""Main file of the exam library."""

import io
import math
import os
from datetime import date

from flask import (Flask, abort, redirect, render_template, request,
                   send_file, session)
from werkzeug.utils import secure_filename

import comments
import config
import exams
import favorites
import secrets
import users

MIN_COMMENT, MAX_COMMENT = 1, 500
MIN_YEAR = 2024
MAX_YEAR = date.today().year + 1
MIN_USERNAME, MAX_USERNAME = 5, 20
MIN_PASSWORD, MAX_PASSWORD = 8, 20
MIN_TOPIC, MAX_TOPIC = 3, 20
MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_TYPES = {".pdf": "application/pdf"}
SUBJECTS = ["Fysiikka", "Kemia", "Matematiikka"]
PAGE_SIZE = 20
YEARS = list(range(MAX_YEAR, MIN_YEAR - 1, -1))
DEFAULT_ERRORS = {
    400: "Pyyntö oli virheellinen.",
    403: "Sinulla ei ole oikeutta tähän toimintoon.",
    404: "Sivua ei löytynyt.",
    413: "Tiedosto on liian suuri (enintään 5 Mt).",
}

app = Flask(__name__)
app.secret_key = config.secret_key
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE


@app.errorhandler(413)
def file_too_large(_error):
    """Show a message when the uploaded file is too large."""
    return "VIRHE: tiedosto on liian suuri (enintään 5 Mt)", 413

@app.context_processor
def inject_options():
    """Make the subject and year options available in every template."""
    return {"subjects": SUBJECTS, "years": YEARS}


def require_login():
    """Abort with 403 if the user is not logged in."""
    if "user_id" not in session:
        abort(403, description="Kirjaudu sisään ensin.")


def get_exam_or_404(exam_id):
    """Return the exam or abort with 404."""
    exam = exams.get_exam(exam_id)
    if not exam:
        abort(404, description="Koetta ei löytynyt.")
    return exam


def require_owner(exam_id):
    """Return the exam if the logged-in user owns it, otherwise abort."""
    exam = get_exam_or_404(exam_id)
    if exam["user_id"] != session.get("user_id"):
        abort(403, description="Vain kokeen tekijä voi muokata "
                               "tai poistaa koetta.")
    return exam


def validate_file(file):
    """Return ((filename, content_type, data), error message)."""
    if file is None or not file.filename:
        return None, "Valitse tiedosto."

    filename = secure_filename(file.filename)
    extension = os.path.splitext(filename)[1].lower()
    if extension not in ALLOWED_TYPES:
        return None, "Ainoa sallittu tiedostotyyppi on PDF"

    data = file.read()
    if not data:
        return None, "Tiedosto on tyhjä."
    return (filename, ALLOWED_TYPES[extension], data), None


def validate_exam(subject, topic, year):
    """Return (year as int, error message). The error is None if valid."""
    if subject not in SUBJECTS:
        return None, "Valitse aine listasta."

    if not MIN_TOPIC <= len(topic) <= MAX_TOPIC:
        return None, (
            f"Aiheen pitää olla {MIN_TOPIC}-{MAX_TOPIC} merkkiä pitkä."
        )

    try:
        int_year = int(year)
    except ValueError:
        int_year = None

    if int_year is None or not MIN_YEAR <= int_year <= MAX_YEAR:
        return None, (
            f"Vuosiluvun pitää olla kokonaisluku väliltä "
            f"{MIN_YEAR}-{MAX_YEAR}."
        )
    return int_year, None

def render_exam_page(exam, error=None, content="", visible_to_author=False):
    """Render the exam page with the comments the user may see."""
    user_id = session.get("user_id")
    is_owner = user_id == exam["user_id"]
    return render_template(
        "show_exam.html",
        exam=exam,
        comments=comments.get_comments(exam["id"], user_id, is_owner),
        is_favorite=bool(user_id) and favorites.is_favorite(user_id,
                                                            exam["id"]),
        error=error,
        content=content,
        visible_to_author=visible_to_author,
    )


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def show_error(error):
    """Show an error page. A description given to abort() is shown as is."""
    message = DEFAULT_ERRORS.get(error.code, "Tapahtui virhe.")
    if error.description != type(error).description:
        message = error.description
    return render_template("error.html", code=error.code,
                           message=message), error.code

@app.route("/")
def index():
    """Show the list of exams with search, subject filter and paging."""
    selected = [s for s in request.args.getlist("subject") if s in SUBJECTS]
    if not selected:
        selected = SUBJECTS
    query = request.args.get("query", "").strip()

    exam_count = exams.count_exams(selected, query)
    page_count = max(math.ceil(exam_count / PAGE_SIZE), 1)

    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        page = 1
    page = min(max(page, 1), page_count)

    all_exams = exams.get_exams(selected, query, page, PAGE_SIZE)
    return render_template(
        "index.html",
        exams=all_exams,
        subjects=SUBJECTS,
        selected=selected,
        query=query,
        page=page,
        page_count=page_count,
        exam_count=exam_count,
    )

@app.before_request
def csrf_protect():
    """Create a CSRF token for the session and check it on POST requests."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        if not secrets.compare_digest(token, session["csrf_token"]):
            abort(403)

@app.route("/user/<int:user_id>")
def show_user(user_id):
    """Show a user's page with their exams and, for the user, favorites."""
    user = users.get_user(user_id)
    if not user:
        abort(404, description="Käyttäjää ei löytynyt.")
    own_exams = users.user_exams(user_id)

    favorite_exams = []
    if session.get("user_id") == user_id:
        favorite_exams = favorites.get_favorites(user_id)

    return render_template(
        "show_user.html",
        user=user,
        exams=own_exams,
        favorite_exams=favorite_exams,
    )


@app.route("/exam/<int:exam_id>")
def show_exam(exam_id):
    """Show a single exam."""
    exam = get_exam_or_404(exam_id)
    return render_exam_page(exam)


@app.route("/new_exam")
def new_exam():
    """Show the form for adding an exam."""
    if "user_id" not in session:
        return redirect("/login")
    return render_template("new_exam.html")


@app.route("/create_exam", methods=["POST"])
def create_exam():
    """Validate the form and save a new exam."""
    require_login()

    subject = request.form["subject"]
    topic = request.form["topic"].strip()
    year = request.form["year"]

    int_year, error_message = validate_exam(subject, topic, year)
    file_info = None
    if not error_message:
        file_info, error_message = validate_file(request.files.get("file"))

    if not error_message:
        exams.add_exam(subject, topic, int_year, file_info,
                       session["user_id"])
        return redirect("/")

    return render_template(
        "new_exam.html",
        error=error_message,
        subject=subject,
        topic=topic,
        year=year
    )


@app.route("/edit_exam/<int:exam_id>")
def edit_exam(exam_id):
    """Show the form for editing an exam."""
    exam = require_owner(exam_id)
    return render_template("edit_exam.html", exam=exam)


@app.route("/update_exam", methods=["POST"])
def update_exam():
    """Validate the form and update an exam."""
    exam_id = request.form["exam_id"]
    old_exam = require_owner(exam_id)

    subject = request.form["subject"]
    topic = request.form["topic"].strip()
    year = request.form["year"]
    file = request.files.get("file")
    validate_exam(subject, topic, year)

    int_year, error_message = validate_exam(topic, year)
    file_info = None
    if not error_message and file and file.filename:
        file_info, error_message = validate_file(file)

    if not error_message:
        exams.update_exam(exam_id, subject, topic, int_year)
        if file_info:
            exams.update_file(exam_id, *file_info)
        return redirect("/exam/" + str(exam_id))

    exam = {
        "id": exam_id,
        "subject": subject,
        "topic": topic,
        "year": year,
        "filename": old_exam["filename"],
    }
    return render_template("edit_exam.html", error=error_message, exam=exam)


@app.route("/remove_exam/<int:exam_id>", methods=["GET", "POST"])
def remove_exam(exam_id):
    """Ask for confirmation and remove an exam."""
    exam = require_owner(exam_id)

    if request.method == "GET":
        return render_template("remove_exam.html", exam=exam)

    if "remove" in request.form:
        exams.remove_exam(exam_id)
        return redirect("/")
    return redirect("/exam/" + str(exam_id))


@app.route("/file/<int:exam_id>")
def show_file(exam_id):
    """Send the stored exam file to the browser."""
    require_login()
    file = exams.get_file(exam_id)
    if not file or file["file"] is None:
        abort(404, description="Koetta tai sen tiedostoa ei löytynyt.")
    return send_file(
        io.BytesIO(file["file"]),
        mimetype=file["content_type"],
        download_name=file["filename"],
    )


def add_comment():
    """Add a comment to an exam."""
    require_login()
    exam = get_exam_or_404(request.form["exam_id"])

    content = request.form["content"].strip()
    visible_to_author = "visible_to_author" in request.form

    if not MIN_COMMENT <= len(content) <= MAX_COMMENT:
        return render_exam_page(
            exam,
            error=f"Kommentin pitää olla {MIN_COMMENT}-{MAX_COMMENT} "
                  "merkkiä pitkä.",
            content=content,
            visible_to_author=visible_to_author,
        )

    comments.add_comment(exam["id"], session["user_id"], content,
                         visible_to_author)
    return redirect("/exam/" + str(exam["id"]))


@app.route("/favorite/<int:exam_id>", methods=["POST"])
def favorite(exam_id):
    """Mark an exam as a favorite."""
    require_login()
    get_exam_or_404(exam_id)
    favorites.add_favorite(session["user_id"], exam_id)
    return redirect("/exam/" + str(exam_id))


@app.route("/unfavorite/<int:exam_id>", methods=["POST"])
def unfavorite(exam_id):
    """Remove an exam from the favorites."""
    require_login()
    favorites.remove_favorite(session["user_id"], exam_id)
    return redirect("/exam/" + str(exam_id))


@app.route("/register")
def register():
    """Show the registration form."""
    return render_template("register.html")


@app.route("/create_user", methods=["POST"])
def create_user():
    """Validate the registration form and create a user."""
    username = request.form["username"].strip()
    password1 = request.form["password1"]
    password2 = request.form["password2"]

    error = None
    if not MIN_USERNAME <= len(username) <= MAX_USERNAME:
        error = (f"Tunnuksen pitää olla {MIN_USERNAME}-{MAX_USERNAME} "
                 "merkkiä pitkä.")
    elif not MIN_PASSWORD <= len(password1) <= MAX_PASSWORD:
        error = (f"Salasanan pitää olla {MIN_PASSWORD}-{MAX_PASSWORD} "
                 "merkkiä pitkä.")
    elif password1 != password2:
        error = "Salasanat eivät ole samat."
    elif not users.create_user(username, password1):
        error = "Tunnus on jo varattu."

    if error:
        return render_template("register.html", error=error,
                               username=username)
    return render_template("create_user.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if request.method == "GET":
        return render_template("login.html")

    username = request.form["username"]
    password = request.form["password"]

    user_id = users.check_login(username, password)
    if user_id is None:
        return "VIRHE: väärä tunnus tai salasana"

    session["user_id"] = user_id
    session["username"] = username
    return redirect("/")


@app.route("/logout")
def logout():
    """Log the user out."""
    session.pop("user_id", None)
    session.pop("username", None)
    return redirect("/")


if __name__ == "__main__":
    app.run()
