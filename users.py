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