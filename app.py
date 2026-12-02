import io
import os
from datetime import date
from flask import Flask, abort, request, render_template, redirect, session, send_file
from werkzeug.utils import secure_filename
import config
import tests
import users
import comments
import favorites
import math

MIN_COMMENT, MAX_COMMENT = 1, 500
MAX_YEAR = date.today().year + 1
MIN_YEAR = 2024
MIN_USERNAME, MAX_USERNAME = 5, 20
MIN_PASSWORD, MAX_PASSWORD = 8, 20
MIN_TOPIC, MAX_TOPIC = 3, 20
MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_TYPES = {".pdf": "application/pdf"}
SUBJECTS = ["Fysiikka", "Kemia", "Matematiikka"]
PAGE_SIZE = 20

app = Flask(__name__)
app.secret_key = config.secret_key
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

@app.errorhandler(413)
def file_too_large(_error):
    return "VIRHE: tiedosto on liian suuri (enintään 5 Mt)", 413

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

def owner_testing(test_id):
    test = tests.get_test(test_id)
    if not test:
        abort(404)
    if test["user_id"] != session.get("user_id"):
        abort(403)
    return test

def validate_test(aihe, vuosi):
    if not MIN_TOPIC <= len(aihe) <= MAX_TOPIC:
        return None, f"Aiheen pitää olla {MIN_TOPIC}-{MAX_TOPIC} merkkiä pitkä."

    try:
        int_vuosi = int(vuosi)
    except ValueError:
        int_vuosi = None

    if int_vuosi is None or not MIN_YEAR <= int_vuosi <= MAX_YEAR:
        return None, (
            f"Vuosiluvun pitää olla kokonaisluku väliltä "
            f"{MIN_YEAR}-{MAX_YEAR}."
        )
    return int_vuosi, None

def render_test_page(test, error=None):
    user_id = session.get("user_id")
    is_owner = user_id == test["user_id"]
    return render_template(
        "show_test.html",
        test=test,
        comments=comments.get_comments(test["id"], user_id, is_owner),
        is_favorite=bool(user_id) and favorites.is_favorite(user_id, test["id"]),
        error=error,
    )

@app.route("/")
def index():
    selected = [s for s in request.args.getlist("aine") if s in SUBJECTS]
    if not selected:
        selected = SUBJECTS
    query = request.args.get("query", "").strip()

    test_count = tests.count_tests(selected, query)
    page_count = max(math.ceil(test_count / PAGE_SIZE), 1)

    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        page = 1
    page = min(max(page, 1), page_count)

    all_tests = tests.get_tests(selected, query, page, PAGE_SIZE)
    return render_template(
        "index.html",
        tests=all_tests,
        subjects=SUBJECTS,
        selected=selected,
        query=query,
        page=page,
        page_count=page_count,
        test_count=test_count,
    )

@app.route("/user/<int:user_id>")
def show_user(user_id):
    user = users.get_user(user_id)
    if not user:
        abort(404)
    own_tests = users.user_tests(user_id)

    favorite_tests = []
    if session.get("user_id") == user_id:
        favorite_tests = favorites.get_favorites(user_id)

    return render_template(
        "show_user.html",
        user=user,
        tests=own_tests,
        favorite_tests=favorite_tests,
    )

@app.route("/test/<int:test_id>")
def show_test(test_id):
    test = tests.get_test(test_id)
    if not test:
        abort(404)
    return render_test_page(test)

@app.route("/new_test")
def new_test():
    if "user_id" not in session:
        return redirect("/login")
    return render_template("new_test.html")

@app.route("/create_test", methods=["POST"])
def create_test():
    if "user_id" not in session:
        abort(403)

    aine = request.form["aine"]
    aihe = request.form["aihe"].strip()
    vuosi = request.form["vuosi"]

    int_vuosi, error_message = validate_test(aihe, vuosi)
    file_info = None
    if not error_message:
        file_info, error_message = validate_file(request.files.get("file"))

    if not error_message:
        filename, content_type, data = file_info
        tests.add_test(aine, aihe, int_vuosi, filename, content_type,
                       data, session["user_id"])
        return redirect("/")

    return render_template(
        "new_test.html",
        error=error_message,
        aine=aine,
        aihe=aihe,
        vuosi=vuosi
    )

@app.route("/edit_test/<int:test_id>")
def edit_test(test_id):
    test = owner_testing(test_id)
    return render_template("edit_test.html", test=test)

@app.route("/update_test", methods=["POST"])
def update_test():
    test_id = request.form["test_id"]
    old_test = owner_testing(test_id)

    aine = request.form["aine"]
    aihe = request.form["aihe"].strip()
    vuosi = request.form["vuosi"]
    file = request.files.get("file")

    int_vuosi, error_message = validate_test(aihe, vuosi)
    file_info = None
    if not error_message and file and file.filename:
        file_info, error_message = validate_file(file)

    if not error_message:
        tests.update_test(test_id, aine, aihe, int_vuosi)
        if file_info:
            tests.update_file(test_id, *file_info)
        return redirect("/test/" + str(test_id))

    test = {
        "id": test_id,
        "aine": aine,
        "aihe": aihe,
        "vuosi": vuosi,
        "filename": old_test["filename"],
    }
    return render_template("edit_test.html", error=error_message, test=test)


@app.route("/remove_test/<int:test_id>", methods=["GET", "POST"])
def remove_test(test_id):
    test = owner_testing(test_id)

    if request.method == "GET":
        return render_template("remove_test.html", test=test)

    if "remove" in request.form:
        tests.remove_test(test_id)
        return redirect("/")
    return redirect("/test/" + str(test_id))

@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/create_user", methods=["POST"])
def create_user():
    username = request.form["username"].strip()
    password1 = request.form["password1"]
    password2 = request.form["password2"]

    if not MIN_USERNAME <= len(username) <= MAX_USERNAME:
        return (f"VIRHE: tunnuksen pitää olla {MIN_USERNAME}-{MAX_USERNAME} "
                "merkkiä pitkä")
    if not MIN_PASSWORD <= len(password1) <= MAX_PASSWORD:
        return (f"VIRHE: salasanan pitää olla {MIN_PASSWORD}-{MAX_PASSWORD} "
                "merkkiä pitkä")
    if password1 != password2:
        return "VIRHE: salasanat eivät ole samat"

    if not users.create_user(username, password1):
        return "VIRHE: tunnus on jo varattu"

    return render_template("create_user.html")

@app.route("/file/<int:test_id>")
def show_file(test_id):
    if "user_id" not in session:
        abort(403)
    file = tests.get_file(test_id)
    if not file or file["file"] is None:
        abort(404)
    return send_file(
        io.BytesIO(file["file"]),
        mimetype=file["content_type"],
        download_name=file["filename"],
    )

@app.route("/add_comment", methods=["POST"])
def add_comment():
    if "user_id" not in session:
        abort(403)

    test = tests.get_test(request.form["test_id"])
    if not test:
        abort(404)

    content = request.form["content"].strip()
    visible_to_author = "visible_to_author" in request.form

    if not MIN_COMMENT <= len(content) <= MAX_COMMENT:
        return render_test_page(
            test,
            error=f"Kommentin pitää olla {MIN_COMMENT}-{MAX_COMMENT} "
                  "merkkiä pitkä."
        )

    comments.add_comment(test["id"], session["user_id"], content,
                         visible_to_author)
    return redirect("/test/" + str(test["id"]))


@app.route("/favorite/<int:test_id>", methods=["POST"])
def favorite(test_id):
    if "user_id" not in session:
        abort(403)
    if not tests.get_test(test_id):
        abort(404)
    favorites.add_favorite(session["user_id"], test_id)
    return redirect("/test/" + str(test_id))


@app.route("/unfavorite/<int:test_id>", methods=["POST"])
def unfavorite(test_id):
    if "user_id" not in session:
        abort(403)
    favorites.remove_favorite(session["user_id"], test_id)
    return redirect("/test/" + str(test_id))

@app.route("/login", methods=["GET", "POST"])
def login():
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
    session.pop("user_id", None)
    session.pop("username", None)
    return redirect("/")

if __name__ == '__main__':
    app.run()
