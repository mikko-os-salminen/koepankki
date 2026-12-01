import db


def add_comment(test_id, user_id, content, visible_to_author):
    sql = """INSERT INTO comments (test_id, user_id, content,
                                   visible_to_author)
             VALUES (?, ?, ?, ?)"""
    db.execute(sql, [test_id, user_id, content, int(visible_to_author)])


def get_comments(test_id, viewer_id, is_owner):
    sql = """SELECT C.id,
                    C.user_id,
                    C.content,
                    C.visible_to_author,
                    strftime('%d.%m.%Y %H:%M', C.sent_at, 'localtime')
                        AS sent_at,
                    U.username
             FROM comments AS C
             JOIN users AS U ON C.user_id = U.id
             WHERE C.test_id = ? AND
                   (C.user_id = ? OR (C.visible_to_author = 1 AND ? = 1))
             ORDER BY C.id"""
    return db.query(sql, [test_id, viewer_id, int(is_owner)])