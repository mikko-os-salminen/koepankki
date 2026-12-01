import db

def add_test(aine, aihe, vuosi, filename, content_type, data, user_id):
    sql = """INSERT INTO tests (aine, aihe, vuosi, filename,
                                content_type, file, user_id)
             VALUES (?, ?, ?, ?, ?, ?, ?)"""
    db.execute(sql, [aine, aihe, vuosi, filename, content_type, data, user_id])


def get_tests(subjects=None):
    """Return all tests, or only those in the given subjects."""
    sql = """SELECT T.id,
                    T.aine,
                    T.aihe,
                    T.vuosi,
                    T.user_id,
                    U.username
             FROM tests AS T
             JOIN users AS U ON T.user_id = U.id"""
    params = []
    if subjects:
        placeholders = ", ".join("?" * len(subjects))
        sql += f" WHERE T.aine IN ({placeholders})"
        params = list(subjects)
    sql += " ORDER BY T.aine"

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

def find_tests(query):
    sql = """SELECT T.id,
                    T.aine, 
                    T.aihe, 
                    T.vuosi,
                    U.username
             FROM tests as T
             JOIN users as U ON T.user_id = U.id
             WHERE T.aine LIKE ?
             ORDER BY aihe"""
    return db.query(sql, ["%" + query + "%"])

def update_file(test_id, filename, content_type, data):
    sql = """UPDATE tests SET filename = ?, content_type = ?, file = ?
             WHERE id = ?"""
    db.execute(sql, [filename, content_type, data, test_id])


def get_file(test_id):
    sql = "SELECT filename, content_type, file FROM tests WHERE id = ?"
    result = db.query(sql, [test_id])
    return result[0] if result else None
