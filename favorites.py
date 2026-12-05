"""Database functions for favorites."""

import db


def add_favorite(user_id, exam_id):
    """Mark an exam as a favorite of the user."""
    sql = "INSERT OR IGNORE INTO favorites (user_id, exam_id) VALUES (?, ?)"
    db.execute(sql, [user_id, exam_id])


def remove_favorite(user_id, exam_id):
    """Remove an exam from the favorites of the user."""
    sql = "DELETE FROM favorites WHERE user_id = ? AND exam_id = ?"
    db.execute(sql, [user_id, exam_id])


def is_favorite(user_id, exam_id):
    """Return True if the user has marked the exam as a favorite."""
    sql = "SELECT 1 FROM favorites WHERE user_id = ? AND exam_id = ?"
    return bool(db.query(sql, [user_id, exam_id]))


def get_favorites(user_id):
    """Return the favorite exams of the user."""
    sql = """SELECT E.id,
                    S.value AS subject,
                    E.topic,
                    Y.value AS year,
                    (SELECT GROUP_CONCAT(G.value, ', ')
                     FROM exam_classes AS G
                     WHERE G.exam_id = E.id
                       AND G.title = 'Vuosiluokka') AS grades,
                    E.user_id,
                    U.username
             FROM favorites AS F
             JOIN exams AS E ON F.exam_id = E.id
             JOIN users AS U ON E.user_id = U.id
             LEFT JOIN exam_classes AS S
                    ON S.exam_id = E.id AND S.title = 'Aine'
             LEFT JOIN exam_classes AS Y
                    ON Y.exam_id = E.id AND Y.title = 'Vuosi'
             WHERE F.user_id = ?
             ORDER BY S.value, E.topic"""
    return db.query(sql, [user_id])
