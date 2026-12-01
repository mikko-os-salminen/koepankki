import db


def add_favorite(user_id, test_id):
    sql = "INSERT OR IGNORE INTO favorites (user_id, test_id) VALUES (?, ?)"
    db.execute(sql, [user_id, test_id])


def remove_favorite(user_id, test_id):
    sql = "DELETE FROM favorites WHERE user_id = ? AND test_id = ?"
    db.execute(sql, [user_id, test_id])


def is_favorite(user_id, test_id):
    sql = "SELECT 1 FROM favorites WHERE user_id = ? AND test_id = ?"
    return bool(db.query(sql, [user_id, test_id]))


def get_favorites(user_id):
    sql = """SELECT T.id, T.aine, T.aihe, T.vuosi, U.username
             FROM favorites AS F
             JOIN tests AS T ON F.test_id = T.id
             JOIN users AS U ON T.user_id = U.id
             WHERE F.user_id = ?
             ORDER BY T.aine, T.aihe"""
    return db.query(sql, [user_id])