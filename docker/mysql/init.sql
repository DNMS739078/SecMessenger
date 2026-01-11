-- SMTP Server Database Initialization Script

-- Create database (this is already handled by MYSQL_DATABASE env var, but included for completeness)
CREATE DATABASE IF NOT EXISTS smtp_server CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Create user and grant privileges
CREATE USER IF NOT EXISTS 'smtp_user'@'%' IDENTIFIED BY 'smtp_password';
GRANT ALL PRIVILEGES ON smtp_server.* TO 'smtp_user'@'%';

-- Flush privileges to apply changes
FLUSH PRIVILEGES;

-- Use the smtp_server database
USE smtp_server;

-- Note: Tables are created automatically by SQLAlchemy when the application starts
-- This script is primarily for database setup and user creation
-- Initial data will be inserted by the application during first run