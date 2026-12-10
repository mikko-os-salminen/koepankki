"""Database functions for users."""

import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

import db

def create_user(username, password):
    """Create a user. Returns False if the username is already taken."""
    password_hash = generate_password_hash(password)
    sql = "INSERT INTO users (username, password_hash) VALUES (?, ?)"
    try:
        db.execute(sql, [username, password_hash])
    except sqlite3.IntegrityError:
        return False
    return True

def check_login(username, password):
    """Return the user's id if the login is correct, otherwise None."""
    sql = "SELECT id, password_hash FROM users WHERE username = ?"
    result = db.query(sql, [username])
    if not result:
        return None

    user = result[0]
    if check_password_hash(user["password_hash"], password):
        return user["id"]
    return None


def get_user(user_id):
    """Return the user with the given id, or None."""
    sql = "SELECT id, username FROM users WHERE id = ?"
    result = db.query(sql, [user_id])
    return result[0] if result else None


def count_user_exams(user_id):
    """Return the number of exams added by the user."""
    sql = "SELECT COUNT(*) AS count FROM exams WHERE user_id = ?"
    return db.query(sql, [user_id])[0]["count"]


def user_exams(user_id, page=1, page_size=10):
    """Return one page of the exams added by the user."""
    sql = """SELECT E.id,
                    S.value AS subject,
                    E.topic,
                    Y.value AS year,
                    (SELECT GROUP_CONCAT(G.value, ', ')
                     FROM exam_classes AS EG
                     JOIN classes AS G ON G.id = EG.class_id
                     WHERE EG.exam_id = E.id
                       AND G.title = 'Vuosiluokka') AS grades
             FROM exams AS E
             LEFT JOIN classes AS S
                    ON S.title = 'Aine' AND S.id IN (
                        SELECT class_id FROM exam_classes
                        WHERE exam_id = E.id)
             LEFT JOIN classes AS Y
                    ON Y.title = 'Vuosi' AND Y.id IN (
                        SELECT class_id FROM exam_classes
                        WHERE exam_id = E.id)
             WHERE E.user_id = ?
             ORDER BY S.value, E.topic, E.id
             LIMIT ? OFFSET ?"""
    return db.query(sql, [user_id, page_size, (page - 1) * page_size])