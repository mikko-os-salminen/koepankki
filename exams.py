"""Database functions for exams."""

import db


def _filters(subjects, query):
    """Build the WHERE clause and its parameters."""
    conditions = []
    params = []

    if subjects:
        placeholders = ", ".join("?" * len(subjects))
        conditions.append(f"E.subject IN ({placeholders})")
        params.extend(subjects)

    if query:
        conditions.append(
            "(U.username LIKE ? OR E.topic LIKE ? "
            "OR CAST(E.year AS TEXT) LIKE ?)"
        )
        like = "%" + query + "%"
        params.extend([like, like, like])

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return where, params


def add_exam(subject, topic, year, file_info, user_id):
    """Add an exam together with its file.

    file_info is a (filename, content_type, data) tuple.
    """
    filename, content_type, data = file_info
    sql = """INSERT INTO exams (subject, topic, year, filename,
                                content_type, file, user_id)
             VALUES (?, ?, ?, ?, ?, ?, ?)"""
    db.execute(sql, [subject, topic, year, filename, content_type, data,
                     user_id])


def count_exams(subjects=None, query=None):
    """Return the number of exams matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"""SELECT COUNT(*) AS count
              FROM exams AS E
              JOIN users AS U ON E.user_id = U.id{where}"""
    return db.query(sql, params)[0]["count"]


def get_exams(subjects=None, query=None, page=1, page_size=20):
    """Return one page of exams matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"""SELECT E.id,
                     E.subject,
                     E.topic,
                     E.year,
                     E.user_id,
                     U.username
              FROM exams AS E
              JOIN users AS U ON E.user_id = U.id{where}
              ORDER BY E.subject, E.topic, E.id
              LIMIT ? OFFSET ?"""
    params.extend([page_size, (page - 1) * page_size])
    return db.query(sql, params)


def get_exam(exam_id):
    """Return an exam without its file, or None if it does not exist."""
    sql = """SELECT E.id,
                    E.subject,
                    E.topic,
                    E.year,
                    E.filename,
                    E.user_id,
                    U.username
             FROM exams AS E
             JOIN users AS U ON E.user_id = U.id
             WHERE E.id = ?"""
    result = db.query(sql, [exam_id])
    return result[0] if result else None


def update_exam(exam_id, subject, topic, year):
    """Update the text fields of an exam."""
    sql = """UPDATE exams SET subject = ?, topic = ?, year = ?
             WHERE id = ?"""
    db.execute(sql, [subject, topic, year, exam_id])


def update_file(exam_id, filename, content_type, data):
    """Replace the file of an exam."""
    sql = """UPDATE exams SET filename = ?, content_type = ?, file = ?
             WHERE id = ?"""
    db.execute(sql, [filename, content_type, data, exam_id])


def get_file(exam_id):
    """Return the file of an exam, or None."""
    sql = "SELECT filename, content_type, file FROM exams WHERE id = ?"
    result = db.query(sql, [exam_id])
    return result[0] if result else None


def remove_exam(exam_id):
    """Remove an exam together with its comments and favorites."""
    db.execute("DELETE FROM comments WHERE exam_id = ?", [exam_id])
    db.execute("DELETE FROM favorites WHERE exam_id = ?", [exam_id])
    db.execute("DELETE FROM exams WHERE id = ?", [exam_id])
