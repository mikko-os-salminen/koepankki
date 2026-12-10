"""Fill the database with test data.

Run after schema.sql and the classes have been added to the database:

    python3 seed.py

Every test user has the password "salasana123".
"""

import random
import sqlite3

from werkzeug.security import generate_password_hash

DATABASE = "database.db"
USER_COUNT = 50
EXAM_COUNT = 500
COMMENT_COUNT = 1000
FAVORITE_COUNT = 300
PASSWORD = "salasana123"

TOPICS = [
    "Sähkö", "Valo", "Liike", "Voimat", "Energia", "Lämpö", "Aallot",
    "Hapot", "Emäkset", "Alkuaineet", "Reaktiot", "Liuokset", "Atomit",
    "Yhtälöt", "Funktiot", "Geometria", "Prosentit", "Murtoluvut",
    "Tilastot", "Todennäköisyys", "Potenssit", "Juuret",
]

COMMENTS = [
    "Hyvä koe!", "Kiitos, tästä oli apua.", "Tehtävä 3 oli vaikea.",
    "Sopiva kertaukseen.", "Vastaukset olisivat kiva lisä.",
    "Käytin tätä omalla tunnillani.", "Melko helppo koe.",
]

MULTI_CLASSES = {"Vuosiluokka"}


def make_pdf(text):
    """Return a small valid one-page PDF that shows the text."""
    stream = f"BT /F1 24 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = b"%PDF-1.4\n"
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n".encode()
    pdf += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return pdf


def get_classes(con):
    """Return {title: [class ids]} from the classes table."""
    classes = {}
    for class_id, title in con.execute("SELECT id, title FROM classes"):
        classes.setdefault(title, []).append(class_id)
    return classes


def main():
    """Add test users, exams, comments and favorites."""
    con = sqlite3.connect(DATABASE)
    classes = get_classes(con)
    if not classes:
        print("classes-taulu on tyhjä: lisää luokat ensin.")
        return

    password_hash = generate_password_hash(PASSWORD)
    user_ids = []
    for i in range(1, USER_COUNT + 1):
        cursor = con.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            [f"testaaja{i}", password_hash],
        )
        user_ids.append(cursor.lastrowid)

    pdf = make_pdf("Testikoe")
    exam_ids = []
    for i in range(1, EXAM_COUNT + 1):
        topic = f"{random.choice(TOPICS)} {i}"
        cursor = con.execute(
            """INSERT INTO exams (topic, filename, content_type, file,
                                  user_id)
               VALUES (?, ?, ?, ?, ?)""",
            [topic, f"koe{i}.pdf", "application/pdf", pdf,
             random.choice(user_ids)],
        )
        exam_id = cursor.lastrowid
        exam_ids.append(exam_id)

        for title, ids in classes.items():
            if title in MULTI_CLASSES:
                chosen = random.sample(ids, random.randint(1, len(ids)))
            else:
                chosen = [random.choice(ids)]
            for class_id in chosen:
                con.execute(
                    "INSERT INTO exam_classes (exam_id, class_id) "
                    "VALUES (?, ?)",
                    [exam_id, class_id],
                )

    for _ in range(COMMENT_COUNT):
        con.execute(
            """INSERT INTO comments (exam_id, user_id, content,
                                     visible_to_author)
               VALUES (?, ?, ?, ?)""",
            [random.choice(exam_ids), random.choice(user_ids),
             random.choice(COMMENTS), random.randint(0, 1)],
        )

    for _ in range(FAVORITE_COUNT):
        con.execute(
            "INSERT OR IGNORE INTO favorites (user_id, exam_id) "
            "VALUES (?, ?)",
            [random.choice(user_ids), random.choice(exam_ids)],
        )

    con.commit()
    con.close()
    print(f"Lisätty {USER_COUNT} käyttäjää, {EXAM_COUNT} koetta, "
          f"{COMMENT_COUNT} kommenttia ja suosikkeja.")


if __name__ == "__main__":
    main()