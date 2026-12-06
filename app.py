"""Main file of the exam library."""

import io
import math
import os
import secrets

from flask import (Flask, abort, redirect, render_template, request,
                   send_file, session)
from werkzeug.utils import secure_filename

import comments
import config
import exams
import favorites
import users

MIN_COMMENT, MAX_COMMENT = 1, 500
MIN_USERNAME, MAX_USERNAME = 5, 20
MIN_PASSWORD, MAX_PASSWORD = 8, 20
MIN_TOPIC, MAX_TOPIC = 3, 20
MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_TYPES = {".pdf": "application/pdf"}
SUBJECT_CLASS = "Aine"
MULTI_CLASSES = {"Vuosiluokka"}
PAGE_SIZE = 20
USER_PAGE_SIZE = 10
DEFAULT_ERRORS = {
    400: "Pyyntö oli virheellinen.",
    403: "Sinulla ei ole oikeutta tähän toimintoon.",
    404: "Sivua ei löytynyt.",
    405: "Tätä osoitetta ei voi avata tällä tavalla.",
    413: "Tiedosto on liian suuri (enintään 5 Mt).",
    500: "Palvelimella tapahtui virhe. Yritä myöhemmin uudelleen.",
}

app = Flask(__name__)
app.secret_key = config.secret_key
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE


@app.before_request
def csrf_protect():
    """Create a CSRF token for the session and check it on POST requests."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        expected = session["csrf_token"]
        if not secrets.compare_digest(token.encode(), expected.encode()):
            abort(403, description="Lomakkeen tunniste puuttuu tai on "
                                   "vanhentunut. Lataa sivu uudelleen ja "
                                   "yritä uudelleen.")


@app.context_processor
def inject_defaults():
    """Give every template an empty errors dictionary and the classes
    that allow several choices."""
    return {"errors": {}, "multi_classes": MULTI_CLASSES}


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(413)
@app.errorhandler(500)
def show_error(error):
    """Show an error page. A description given to abort() is shown as is."""
    message = DEFAULT_ERRORS.get(error.code, "Tapahtui virhe.")
    if error.description != type(error).description:
        message = error.description
    return render_template("error.html", code=error.code,
                           message=message), error.code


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
        return None, "Ainoa sallittu tiedostotyyppi on PDF."

    data = file.read()
    if not data:
        return None, "Tiedosto on tyhjä."
    return (filename, ALLOWED_TYPES[extension], data), None


def validate_classes(entries, all_classes):
    """Return (classes, errors) for the chosen "title:value" entries.

    Classes is a list of (title, value) pairs. Every class needs one
    choice, and only the classes in MULTI_CLASSES allow several.
    """
    classes = []
    for entry in entries:
        if not entry:
            continue
        title, _, value = entry.partition(":")
        if value not in all_classes.get(title, []):
            abort(400, description="Lomakkeessa oli virheellinen valinta.")
        if (title, value) not in classes:
            classes.append((title, value))

    errors = {}
    for title in all_classes:
        count = sum(1 for class_title, _ in classes if class_title == title)
        if count == 0:
            errors[title] = f"Valitse {title.lower()}."
        elif count > 1 and title not in MULTI_CLASSES:
            errors[title] = f"Valitse vain yksi {title.lower()}."
    return classes, errors


def validate_exam(topic, entries, all_classes):
    """Return (classes, errors). Errors map field names to messages."""
    classes, errors = validate_classes(entries, all_classes)

    if not topic:
        errors["topic"] = "Aihe ei voi olla tyhjä."
    elif not MIN_TOPIC <= len(topic) <= MAX_TOPIC:
        errors["topic"] = (
            f"Aiheen pitää olla {MIN_TOPIC}-{MAX_TOPIC} merkkiä pitkä."
        )

    return classes, errors


def class_entries(rows):
    """Turn class rows into "title:value" strings used by the forms."""
    return [row["title"] + ":" + row["value"] for row in rows]


def render_exam_page(exam, error=None, content="", visible_to_author=False):
    """Render the exam page with the comments the user may see."""
    user_id = session.get("user_id")
    is_owner = user_id == exam["user_id"]
    return render_template(
        "show_exam.html",
        exam=exam,
        classes=exams.get_classes(exam["id"]),
        comments=comments.get_comments(exam["id"], user_id, is_owner),
        is_favorite=bool(user_id) and favorites.is_favorite(user_id,
                                                            exam["id"]),
        error=error,
        content=content,
        visible_to_author=visible_to_author,
    )


@app.route("/")
def index():
    """Show the list of exams with search, subject filter and paging."""
    if "user_id" not in session:
        return render_template("index.html")

    subjects = exams.get_all_classes().get(SUBJECT_CLASS, [])
    selected = [s for s in request.args.getlist("subject") if s in subjects]
    if not selected:
        selected = subjects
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
        subjects=subjects,
        selected=selected,
        query=query,
        page=page,
        page_count=page_count,
        exam_count=exam_count,
    )


@app.route("/user/<int:user_id>")
def show_user(user_id):
    """Show a user's page with their exams and, for the user, favorites."""
    if "user_id" not in session:
        return redirect("/login")

    user = users.get_user(user_id)
    if not user:
        abort(404, description="Käyttäjää ei löytynyt.")

    exam_count = users.count_user_exams(user_id)
    page_count = max(math.ceil(exam_count / USER_PAGE_SIZE), 1)
    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        page = 1
    page = min(max(page, 1), page_count)
    own_exams = users.user_exams(user_id, page, USER_PAGE_SIZE)

    favorite_exams = []
    if session.get("user_id") == user_id:
        favorite_exams = favorites.get_favorites(user_id)

    return render_template(
        "show_user.html",
        user=user,
        exams=own_exams,
        exam_count=exam_count,
        page=page,
        page_count=page_count,
        favorite_exams=favorite_exams,
    )


@app.route("/exam/<int:exam_id>")
def show_exam(exam_id):
    """Show a single exam."""
    if "user_id" not in session:
        return redirect("/login")

    exam = get_exam_or_404(exam_id)
    return render_exam_page(exam)


@app.route("/new_exam")
def new_exam():
    """Show the form for adding an exam."""
    if "user_id" not in session:
        return redirect("/login")
    return render_template("new_exam.html",
                           all_classes=exams.get_all_classes(),
                           selected_classes=[])


@app.route("/create_exam", methods=["POST"])
def create_exam():
    """Validate the form and save a new exam."""
    require_login()

    all_classes = exams.get_all_classes()
    topic = request.form.get("topic", "").strip()
    entries = request.form.getlist("classes")

    classes, form_errors = validate_exam(topic, entries, all_classes)
    file_info, file_error = validate_file(request.files.get("file"))
    if file_error:
        form_errors["file"] = file_error

    if not form_errors:
        exams.add_exam(topic, file_info, session["user_id"], classes)
        return redirect("/")

    return render_template(
        "new_exam.html",
        errors=form_errors,
        all_classes=all_classes,
        selected_classes=entries,
        topic=topic,
    )


@app.route("/edit_exam/<int:exam_id>")
def edit_exam(exam_id):
    """Show the form for editing an exam."""
    exam = require_owner(exam_id)
    return render_template(
        "edit_exam.html",
        exam=exam,
        all_classes=exams.get_all_classes(),
        selected_classes=class_entries(exams.get_classes(exam_id)),
    )


@app.route("/update_exam", methods=["POST"])
def update_exam():
    """Validate the form and update an exam."""
    exam_id = request.form["exam_id"]
    old_exam = require_owner(exam_id)

    all_classes = exams.get_all_classes()
    topic = request.form.get("topic", "").strip()
    entries = request.form.getlist("classes")
    file = request.files.get("file")

    classes, form_errors = validate_exam(topic, entries, all_classes)
    file_info = None
    if file and file.filename:
        file_info, file_error = validate_file(file)
        if file_error:
            form_errors["file"] = file_error

    if not form_errors:
        exams.update_exam(exam_id, topic, classes)
        if file_info:
            exams.update_file(exam_id, *file_info)
        return redirect("/exam/" + str(exam_id))

    exam = {
        "id": exam_id,
        "topic": topic,
        "filename": old_exam["filename"],
    }
    return render_template(
        "edit_exam.html",
        errors=form_errors,
        exam=exam,
        all_classes=all_classes,
        selected_classes=entries,
    )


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


@app.route("/add_comment", methods=["POST"])
def add_comment():
    """Add a comment to an exam."""
    require_login()
    exam = get_exam_or_404(request.form.get("exam_id", ""))

    content = request.form.get("content", "").strip()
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
    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")

    form_errors = {}
    if not MIN_USERNAME <= len(username) <= MAX_USERNAME:
        form_errors["username"] = (
            f"Tunnuksen pitää olla {MIN_USERNAME}-{MAX_USERNAME} "
            "merkkiä pitkä."
        )
    if not MIN_PASSWORD <= len(password1) <= MAX_PASSWORD:
        form_errors["password1"] = (
            f"Salasanan pitää olla {MIN_PASSWORD}-{MAX_PASSWORD} "
            "merkkiä pitkä."
        )
    if password1 != password2:
        form_errors["password2"] = "Salasanat eivät ole samat."
    if not form_errors and not users.create_user(username, password1):
        form_errors["username"] = "Tunnus on jo varattu."

    if form_errors:
        return render_template("register.html", errors=form_errors,
                               username=username)
    return render_template("create_user.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and log the user in."""
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "")
    password = request.form.get("password", "")

    user_id = users.check_login(username, password)
    if user_id is None:
        return render_template("login.html", username=username,
                               error="Väärä tunnus tai salasana.")

    session["user_id"] = user_id
    session["username"] = username
    session["csrf_token"] = secrets.token_hex(16)
    return redirect("/")


@app.route("/logout")
def logout():
    """Log the user out."""
    session.pop("user_id", None)
    session.pop("username", None)
    return redirect("/")


if __name__ == "__main__":
    app.run()
