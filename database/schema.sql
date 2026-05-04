CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) DEFAULT 'owner',
    email_verified BOOLEAN DEFAULT FALSE,
    verification_token VARCHAR(120),
    reset_token VARCHAR(120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT,
    doc_type VARCHAR(40) DEFAULT 'rich_text',
    file_path VARCHAR(500),
    original_hash VARCHAR(128),
    current_hash VARCHAR(128),
    authenticity_status VARCHAR(30) DEFAULT 'VERIFIED',
    is_deleted BOOLEAN DEFAULT FALSE,
    unlock_at TIMESTAMP,
    expires_at TIMESTAMP,
    self_destruct_on_access BOOLEAN DEFAULT FALSE,
    creator_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE versions (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id),
    editor_id INTEGER REFERENCES users(id),
    content TEXT,
    content_hash VARCHAR(128),
    note VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE permissions (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id),
    user_id INTEGER REFERENCES users(id),
    role VARCHAR(30) DEFAULT 'viewer',
    unlock_at TIMESTAMP,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    message VARCHAR(500) NOT NULL,
    category VARCHAR(50) DEFAULT 'info',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE qr_codes (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id),
    token VARCHAR(120) UNIQUE NOT NULL,
    image_path VARCHAR(500) NOT NULL,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE ai_summaries (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id),
    mode VARCHAR(40),
    summary TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE activity_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    document_id INTEGER REFERENCES documents(id),
    action VARCHAR(120) NOT NULL,
    detail VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE security_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    document_id INTEGER REFERENCES documents(id),
    event_type VARCHAR(120) NOT NULL,
    ip_address VARCHAR(80),
    severity VARCHAR(30) DEFAULT 'low',
    detail VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
