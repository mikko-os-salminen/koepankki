CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT
);

CREATE TABLE tests (
    id INTEGER PRIMARY KEY,
    aine TEXT,
    aihe TEXT,
    vuosi INTEGER,
    filename TEXT,
    content_type TEXT,
    file BLOB,
    user_id INTEGER REFERENCES users
);

CREATE TABLE comments (
    id INTEGER PRIMARY KEY,
    test_id INTEGER REFERENCES tests,
    user_id INTEGER REFERENCES users,
    content TEXT,
    visible_to_author INTEGER DEFAULT 0,
    sent_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE favorites (
    user_id INTEGER REFERENCES users,
    test_id INTEGER REFERENCES tests,
    PRIMARY KEY (user_id, test_id)
);
