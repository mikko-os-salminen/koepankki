CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT
);

CREATE TABLE exams (
    id INTEGER PRIMARY KEY,
    topic TEXT,
    filename TEXT,
    content_type TEXT,
    file BLOB,
    user_id INTEGER REFERENCES users
);

CREATE TABLE comments (
    id INTEGER PRIMARY KEY,
    exam_id INTEGER REFERENCES exams,
    user_id INTEGER REFERENCES users,
    content TEXT,
    visible_to_author INTEGER DEFAULT 0,
    sent_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE favorites (
    user_id INTEGER REFERENCES users,
    exam_id INTEGER REFERENCES exams,
    PRIMARY KEY (user_id, exam_id)
);

CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    title TEXT,
    value TEXT,
    UNIQUE (title, value)
);

CREATE TABLE exam_classes (
    exam_id INTEGER REFERENCES exams,
    class_id INTEGER REFERENCES classes,
    PRIMARY KEY (exam_id, class_id)
);
