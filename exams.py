"""Database functions for exams."""

import db

_FROM = """FROM exams AS E
           JOIN users AS U ON E.user_id = U.id
           LEFT JOIN classes AS S
                  ON S.title = 'Aine' AND S.id IN (
                      SELECT class_id FROM exam_classes
                      WHERE exam_id = E.id)
           LEFT JOIN classes AS Y
                  ON Y.title = 'Vuosi' AND Y.id IN (
                      SELECT class_id FROM exam_classes
                      WHERE exam_id = E.id)"""

_COLUMNS = """E.id,
              S.value AS subject,
              E.topic,
              Y.value AS year,
              (SELECT GROUP_CONCAT(G.value, ', ')
               FROM exam_classes AS EG
               JOIN classes AS G ON G.id = EG.class_id
               WHERE EG.exam_id = E.id
                 AND G.title = 'Vuosiluokka') AS grades,
              E.user_id,
              U.username"""


def _filters(subjects, query):
    """Build the WHERE clause and its parameters."""
    conditions = []
    params = []

    if subjects:
        placeholders = ", ".join("?" * len(subjects))
        conditions.append(f"S.value IN ({placeholders})")
        params.extend(subjects)

    if query:
        conditions.append(
            "(U.username LIKE ? OR E.topic LIKE ? OR Y.value LIKE ?)"
        )
        like = "%" + query + "%"
        params.extend([like, like, like])

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return where, params


def get_all_classes():
    """Return all class options as {title: [values]} in insertion order."""
    sql = "SELECT title, value FROM classes ORDER BY id"
    classes = {}
    for row in db.query(sql):
        classes.setdefault(row["title"], []).append(row["value"])
    return classes


def get_classes(exam_id):
    """Return the classes chosen for an exam."""
    sql = """SELECT C.title, C.value
             FROM exam_classes AS EC
             JOIN classes AS C ON C.id = EC.class_id
             WHERE EC.exam_id = ?
             ORDER BY C.id"""
    return db.query(sql, [exam_id])


def _add_classes(exam_id, classes):
    """Link an exam to the classes given as (title, value) pairs."""
    sql = """INSERT INTO exam_classes (exam_id, class_id)
             SELECT ?, id FROM classes WHERE title = ? AND value = ?"""
    for title, value in classes:
        db.execute(sql, [exam_id, title, value])


def add_exam(topic, file_info, user_id, classes):
    """Add an exam together with its file and classes.

    file_info is a (filename, content_type, data) tuple and classes
    a list of (title, value) pairs.
    """
    filename, content_type, data = file_info
    sql = """INSERT INTO exams (topic, filename, content_type, file, user_id)
             VALUES (?, ?, ?, ?, ?)"""
    db.execute(sql, [topic, filename, content_type, data, user_id])
    exam_id = db.last_insert_id()
    _add_classes(exam_id, classes)
    return exam_id


def count_exams(subjects=None, query=None):
    """Return the number of exams matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"SELECT COUNT(*) AS count {_FROM}{where}"
    return db.query(sql, params)[0]["count"]


def get_exams(subjects=None, query=None, page=1, page_size=20):
    """Return one page of exams matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"""SELECT {_COLUMNS}
              {_FROM}{where}
              ORDER BY S.value, E.topic, E.id
              LIMIT ? OFFSET ?"""
    params.extend([page_size, (page - 1) * page_size])
    return db.query(sql, params)


def get_exam(exam_id):
    """Return an exam without its file, or None if it does not exist."""
    sql = f"""SELECT {_COLUMNS},
                     E.filename
              {_FROM}
              WHERE E.id = ?"""
    result = db.query(sql, [exam_id])
    return result[0] if result else None


def update_exam(exam_id, topic, classes):
    """Update the topic and replace the classes of an exam."""
    db.execute("UPDATE exams SET topic = ? WHERE id = ?", [topic, exam_id])
    db.execute("DELETE FROM exam_classes WHERE exam_id = ?", [exam_id])
    _add_classes(exam_id, classes)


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
    """Remove an exam together with its classes, comments and favorites."""
    db.execute("DELETE FROM exam_classes WHERE exam_id = ?", [exam_id])
    db.execute("DELETE FROM comments WHERE exam_id = ?", [exam_id])
    db.execute("DELETE FROM favorites WHERE exam_id = ?", [exam_id])
    db.execute("DELETE FROM exams WHERE id = ?", [exam_id])