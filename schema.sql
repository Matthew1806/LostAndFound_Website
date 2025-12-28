-- BatStateU Campus Lost & Found Management System
-- PostgreSQL Database Schema
-- Run this script to create all tables and indexes

-- =====================================================
-- USERS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    student_id VARCHAR(50) UNIQUE,
    role VARCHAR(20) DEFAULT 'student' NOT NULL CHECK (role IN ('student', 'admin')),
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_student_id ON users(student_id);

-- =====================================================
-- LOST ITEMS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS lost_items (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    category VARCHAR(50) NOT NULL,
    color VARCHAR(100),
    description TEXT,
    location VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'reported' NOT NULL,
    image_filename VARCHAR(255),
    date_lost TIMESTAMP NOT NULL,
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_lost_items_user_id ON lost_items(user_id);
CREATE INDEX idx_lost_items_category ON lost_items(category);
CREATE INDEX idx_lost_items_status ON lost_items(status);
CREATE INDEX idx_lost_items_reported_at ON lost_items(reported_at);
CREATE INDEX idx_lost_items_expires_at ON lost_items(expires_at);

-- =====================================================
-- FOUND ITEMS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS found_items (
    id VARCHAR(36) PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    color VARCHAR(100),
    description TEXT,
    location_found VARCHAR(200) NOT NULL,
    status VARCHAR(20) DEFAULT 'found' NOT NULL,
    image_filename VARCHAR(255),
    date_found TIMESTAMP NOT NULL,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    item_tag_number VARCHAR(50) UNIQUE,
    storage_location VARCHAR(200),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_found_items_category ON found_items(category);
CREATE INDEX idx_found_items_status ON found_items(status);
CREATE INDEX idx_found_items_date_found ON found_items(date_found);
CREATE INDEX idx_found_items_logged_at ON found_items(logged_at);
CREATE INDEX idx_found_items_expires_at ON found_items(expires_at);

-- =====================================================
-- ITEM MATCHES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS item_matches (
    id VARCHAR(36) PRIMARY KEY,
    lost_item_id VARCHAR(36) NOT NULL,
    found_item_id VARCHAR(36) NOT NULL,
    confidence_score INTEGER DEFAULT 0 CHECK (confidence_score >= 0 AND confidence_score <= 100),
    match_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    admin_verified BOOLEAN DEFAULT FALSE,
    verified_by VARCHAR(36),
    verified_at TIMESTAMP,
    FOREIGN KEY (lost_item_id) REFERENCES lost_items(id) ON DELETE CASCADE,
    FOREIGN KEY (found_item_id) REFERENCES found_items(id) ON DELETE CASCADE,
    FOREIGN KEY (verified_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX idx_item_matches_lost_item_id ON item_matches(lost_item_id);
CREATE INDEX idx_item_matches_found_item_id ON item_matches(found_item_id);
CREATE INDEX idx_item_matches_confidence_score ON item_matches(confidence_score);
CREATE INDEX idx_item_matches_created_at ON item_matches(created_at);

-- =====================================================
-- CLAIMS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS claims (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    lost_item_id VARCHAR(36) NOT NULL,
    found_item_id VARCHAR(36),
    status VARCHAR(20) DEFAULT 'pending' NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'completed')),
    description TEXT,
    claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    verified_at TIMESTAMP,
    completed_at TIMESTAMP,
    pickup_instructions TEXT,
    rejection_reason TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lost_item_id) REFERENCES lost_items(id) ON DELETE CASCADE,
    FOREIGN KEY (found_item_id) REFERENCES found_items(id) ON DELETE SET NULL
);

CREATE INDEX idx_claims_user_id ON claims(user_id);
CREATE INDEX idx_claims_lost_item_id ON claims(lost_item_id);
CREATE INDEX idx_claims_found_item_id ON claims(found_item_id);
CREATE INDEX idx_claims_status ON claims(status);
CREATE INDEX idx_claims_claimed_at ON claims(claimed_at);

-- =====================================================
-- NOTIFICATIONS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS notifications (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    notification_type VARCHAR(50) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    related_item_id VARCHAR(36),
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP,
    delivery_status VARCHAR(20) DEFAULT 'sent' NOT NULL CHECK (delivery_status IN ('sent', 'failed', 'pending')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_sent_at ON notifications(sent_at);
CREATE INDEX idx_notifications_read_at ON notifications(read_at);
CREATE INDEX idx_notifications_delivery_status ON notifications(delivery_status);

-- =====================================================
-- VIEWS FOR REPORTING
-- =====================================================

-- Active items (not expired)
CREATE OR REPLACE VIEW active_lost_items AS
SELECT * FROM lost_items
WHERE expires_at > CURRENT_TIMESTAMP AND status IN ('reported', 'matched');

CREATE OR REPLACE VIEW active_found_items AS
SELECT * FROM found_items
WHERE expires_at > CURRENT_TIMESTAMP AND status IN ('found', 'matched');

-- Statistics views
CREATE OR REPLACE VIEW daily_statistics AS
SELECT 
    CURRENT_DATE as report_date,
    (SELECT COUNT(*) FROM found_items WHERE DATE(date_found) = CURRENT_DATE) as items_found_today,
    (SELECT COUNT(*) FROM lost_items WHERE DATE(reported_at) = CURRENT_DATE) as items_reported_today,
    (SELECT COUNT(*) FROM claims WHERE status = 'pending') as pending_claims,
    (SELECT COUNT(*) FROM claims WHERE status = 'approved' AND DATE(verified_at) = CURRENT_DATE) as claims_approved_today;

-- =====================================================
-- SAMPLE DATA (OPTIONAL - for testing)
-- =====================================================

-- Uncomment to insert sample admin and student users

-- INSERT INTO users (id, email, password_hash, first_name, last_name, phone, role, is_verified)
-- VALUES 
-- ('admin-001', 'admin@batstateU.edu', 'pbkdf2:sha256:...', 'Admin', 'User', '+63 9000 000 000', 'admin', true),
-- ('student-001', 'student1@batstateU.edu', 'pbkdf2:sha256:...', 'Maria', 'Dela Cruz', '+63 9123 456 789', 'student', true),
-- ('student-002', 'student2@batstateU.edu', 'pbkdf2:sha256:...', 'Juan', 'Santos', '+63 9987 654 321', 'student', true);

-- =====================================================
-- PERMISSIONS (Optional - for production)
-- =====================================================

-- Create application user (if not using admin)
-- CREATE USER lost_found_app WITH PASSWORD 'secure_password';
-- GRANT CONNECT ON DATABASE lost_and_found TO lost_found_app;
-- GRANT USAGE ON SCHEMA public TO lost_found_app;
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO lost_found_app;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO lost_found_app;

-- =====================================================
-- END OF SCHEMA
-- =====================================================
