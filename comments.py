"""Database functions for comments."""

import db


def add_comment(exam_id, user_id, content, visible_to_author):
    """Add a comment to an exam."""
    sql = """INSERT INTO comments (exam_id, user_id, content,
                                   visible_to_author)
             VALUES (?, ?, ?, ?)"""
    db.execute(sql, [exam_id, user_id, content, int(visible_to_author)])


def get_comments(exam_id, viewer_id, is_owner):
    """Return the comments of an exam that the viewer is allowed to see.

    A user always sees their own comments. The author of the exam also
    sees comments that were marked visible to the author.
    """
    sql = """SELECT C.id,
                    C.user_id,
                    C.content,
                    C.visible_to_author,
                    strftime('%d.%m.%Y %H:%M', C.sent_at, 'localtime')
                        AS sent_at,
                    U.username
             FROM comments AS C
             JOIN users AS U ON C.user_id = U.id
             WHERE C.exam_id = ? AND
                   (C.user_id = ? OR (C.visible_to_author = 1 AND ? = 1))
             ORDER BY C.id"""
    return db.query(sql, [exam_id, viewer_id, int(is_owner)])
