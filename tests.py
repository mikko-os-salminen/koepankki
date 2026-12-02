import db

def add_test(aine, aihe, vuosi, filename, content_type, data, user_id):
    sql = """INSERT INTO tests (aine, aihe, vuosi, filename,
                                content_type, file, user_id)
             VALUES (?, ?, ?, ?, ?, ?, ?)"""
    db.execute(sql, [aine, aihe, vuosi, filename, content_type, data, user_id])


def get_tests(subjects=None, query=None, page=1, page_size=20):
    """Return one page of tests matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"""SELECT T.id,
                     T.aine,
                     T.aihe,
                     T.vuosi,
                     T.user_id,
                     U.username
              FROM tests AS T
              JOIN users AS U ON T.user_id = U.id{where}
              ORDER BY T.aine, T.aihe, T.id
              LIMIT ? OFFSET ?"""
    params.extend([page_size, (page - 1) * page_size])
    return db.query(sql, params)

def get_test(test_id):
    sql = """SELECT users.username,
                    users.id user_id,
                    tests.id,
                    tests.aine,
                    tests.aihe,
                    tests.vuosi,
                    tests.filename
            FROM users, tests
            WHERE tests.user_id = users.id AND
                tests.id = ?"""

    result = db.query(sql, [test_id])
    return result[0] if result else None

def update_test(test_id, aine, aihe, vuosi):
    sql = """UPDATE tests SET aine = ?, aihe = ?, vuosi = ?
             WHERE id = ?"""
    db.execute(sql, [aine, aihe, vuosi, test_id])

def remove_test(test_id):
    db.execute("DELETE FROM comments WHERE test_id = ?", [test_id])
    db.execute("DELETE FROM favorites WHERE test_id = ?", [test_id])
    db.execute("DELETE FROM tests WHERE id = ?", [test_id])

def update_file(test_id, filename, content_type, data):
    sql = """UPDATE tests SET filename = ?, content_type = ?, file = ?
             WHERE id = ?"""
    db.execute(sql, [filename, content_type, data, test_id])


def get_file(test_id):
    sql = "SELECT filename, content_type, file FROM tests WHERE id = ?"
    result = db.query(sql, [test_id])
    return result[0] if result else None

def _filters(subjects, query):
    conditions = []
    params = []

    if subjects:
        placeholders = ", ".join("?" * len(subjects))
        conditions.append(f"T.aine IN ({placeholders})")
        params.extend(subjects)

    if query:
        conditions.append(
            "(U.username LIKE ? OR T.aihe LIKE ? "
            "OR CAST(T.vuosi AS TEXT) LIKE ?)"
        )
        like = "%" + query + "%"
        params.extend([like, like, like])

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return where, params

def count_tests(subjects=None, query=None):
    """Return the number of tests matching the filters."""
    where, params = _filters(subjects, query)
    sql = f"""SELECT COUNT(*) AS count
              FROM tests AS T
              JOIN users AS U ON T.user_id = U.id{where}"""
    return db.query(sql, params)[0]["count"]
