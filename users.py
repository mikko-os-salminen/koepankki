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


def user_exams(user_id):
    """Return the exams added by the user."""
    sql = """SELECT id, subject, topic, year
             FROM exams
             WHERE user_id = ?
             ORDER BY subject, topic"""
    return db.query(sql, [user_id])
