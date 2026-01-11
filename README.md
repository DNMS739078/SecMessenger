# s3cMessenger

A secure SMTP server designed for offline/online environments, providing reliable email communication with enhanced security features.

## Features

- **User Authentication**: Secure login, registration, and password management
- **Email Management**: Send, receive, and organize emails with folders (inbox, sent, draft, trash, spam)
- **Contact Management**: Add, edit, and manage contacts with blacklist support
- **Security Features**: Account locking, login attempt tracking, and spam filtering
- **Attachment Support**: Send and receive emails with attachments
- **Web Interface**: User-friendly web interface for managing emails and settings
- **Admin Dashboard**: Comprehensive admin panel for user management and security monitoring
- **Containerized Deployment**: Easy deployment with Docker and Docker Compose
- **Logging**: Detailed logging for security auditing and troubleshooting

## System Requirements

### Hardware Requirements
- Minimum: 4-core CPU, 4GB RAM, 500GB storage
- Recommended: 8-core CPU, 16GB RAM, 1TB storage
- Best: 16-core CPU, 32GB RAM, 5TB storage

### Software Requirements
- Docker 20.10+
- Docker Compose 2.0+

## Installation

### Option 1: Docker Compose (Recommended)

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/s3cMessenger.git
   cd s3cMessenger
   ```

2. Create a `.env` file with your configuration:
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. Start the services using Docker Compose:
   ```bash
   docker-compose up -d
   ```

4. Access the application:
   - Web Interface: http://localhost:8888
   - Admin Dashboard: http://localhost:8888/admin
   - SMTP Server: localhost:25

### Option 2: Manual Installation

1. Install Python 3.9 or higher
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure the application in `app/config/config.yaml`
4. Create the database schema:
   ```bash
   python -c "from app.utils.db import db; db.create_tables()"
   ```
5. Start the application:
   ```bash
   python app/main.py
   ```

## Usage

### First Login

- Default Admin Account:
  - Username: `admin`
  - Password: `admin123`
  - Email: `admin@example.com`

**Note**: Please change the default password immediately after first login!

### User Features

- **Send Emails**: Compose and send emails to one or multiple recipients
- **Manage Emails**: Organize emails into folders (inbox, sent, draft, trash, spam)
- **Contact Management**: Add, edit, and manage contacts
- **Security Settings**: Update password, enable/disable login notifications
- **Email Preferences**: Set email signatures, auto-reply, and display preferences

### Admin Features

- **User Management**: Add, edit, and delete users
- **Security Monitoring**: View login attempts, security logs, and system events
- **Email Analysis**: Review email statistics and spam reports
- **System Settings**: Configure SMTP settings, security policies, and backup schedules

## Project Structure

```
s3cMessenger/
├── app/
│   ├── config/           # Configuration files
│   ├── controllers/      # HTTP request handlers
│   ├── models/           # Database models
│   ├── services/         # Business logic layer
│   ├── utils/            # Utility functions
│   ├── static/           # Static assets (CSS, JavaScript, images)
│   ├── templates/        # HTML templates
│   ├── logs/             # Log files
│   ├── __init__.py       # Package initialization
│   └── main.py           # Application entry point
├── docker/               # Docker-related files
│   └── mysql/            # MySQL initialization scripts
├── test/                 # Test files
├── Dockerfile            # Docker image definition
├── docker-compose.yml    # Docker Compose configuration
├── requirements.txt      # Python dependencies
├── setup.py              # Package setup
└── README.md             # This file
```

## Configuration

The application can be configured using the `app/config/config.yaml` file. Key configuration sections include:

- **app**: Application settings (port, host, debug mode)
- **db**: Database connection settings
- **redis**: Redis configuration for caching
- **smtp**: SMTP server settings for outgoing emails
- **security**: Security-related settings (password hashing, session timeout)
- **logging**: Logging configuration

## Security Features

- **Password Hashing**: Uses bcrypt with 12 salt rounds for secure password storage
- **Account Locking**: Automatically locks accounts after 5 failed login attempts
- **Session Management**: Secure cookies with configurable timeout
- **CSRF Protection**: Built-in CSRF protection for web forms
- **Spam Filtering**: Basic spam detection and filtering
- **Attachment Security**: Attachment scanning and validation
- **Logging**: Comprehensive logging for security auditing

## API Documentation

### Authentication APIs
- `GET /login` - Login page
- `POST /login` - Authenticate user
- `GET /logout` - Logout user
- `GET /register` - Registration page
- `POST /register` - Register new user

### Email APIs
- `GET /email/inbox` - Get inbox emails
- `GET /email/sent` - Get sent emails
- `GET /email/draft` - Get draft emails
- `GET /email/trash` - Get trash emails
- `GET /email/spam` - Get spam emails
- `GET /email/compose` - Compose email page
- `POST /email/compose` - Send or save email
- `GET /email/view/{id}` - View email details
- `POST /email/delete/{id}` - Delete email
- `POST /email/mark-as-read/{id}` - Mark email as read

### Admin APIs
- `GET /admin` - Admin dashboard
- `GET /admin/users` - User management
- `GET /admin/users/edit/{id}` - Edit user page
- `POST /admin/users/edit/{id}` - Update user
- `POST /admin/users/delete/{id}` - Delete user
- `GET /admin/logs` - View system logs
- `GET /admin/security` - Security settings

## Testing

Run the test suite using:

```bash
python -m pytest test/
```

## Development

### Code Style

The project follows PEP 8 guidelines. Use `flake8` to check code style:

```bash
flake8 app/
```

### Database Migrations

Use SQLAlchemy's migration tools for database schema changes:

```bash
# Create migration
alembic revision --autogenerate -m "Description of changes"

# Apply migration
alembic upgrade head
```

## Backup and Recovery

The application automatically backs up the database on a daily basis (configurable). Backup files are stored in the `backups/` directory.

To restore a backup:

```bash
# Stop the application
docker-compose down

# Restore from backup
mysql -u root -p smtp_server < backups/backup_YYYY-MM-DD.sql

# Start the application
docker-compose up -d
```

## Troubleshooting

### Common Issues

1. **Application cannot connect to database**: Check the database configuration in `app/config/config.yaml` and ensure MySQL is running.

2. **SMTP server connection issues**: Verify SMTP settings in `app/config/config.yaml` and ensure the SMTP server is accessible.

3. **Account locked**: Wait 5 minutes for the account to automatically unlock, or use the admin dashboard to unlock it manually.

4. **Emails marked as spam**: Check your email content and ensure it doesn't contain spam keywords. Adjust spam filter settings in the admin dashboard.

### Logs

Check the application logs for error messages:

```bash
# View app logs
docker logs smtp-server-app

# View database logs
docker logs smtp-server-db
```

## Contributing

We welcome contributions to the project! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write tests for your changes
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.

## Contact

For questions or support, please contact:

- Email: admin@example.com
- Project URL: https://github.com/yourusername/s3cMessenger

## Acknowledgments

- [Tornado Web Framework](https://www.tornadoweb.org/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Docker](https://www.docker.com/)
- [MySQL](https://www.mysql.com/)
- [Redis](https://redis.io/)