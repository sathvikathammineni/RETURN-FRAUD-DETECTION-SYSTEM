
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Database directory and file
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATABASE_DIR / "fraud.db"


def get_connection():
    """Connect to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    """Create and update the required database tables."""

    conn = get_connection()

    try:
        # Customer and staff login table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Product return requests table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product TEXT NOT NULL,
                price REAL NOT NULL,
                account_age INTEGER NOT NULL,
                previous_returns INTEGER DEFAULT 0,
                reason TEXT NOT NULL,
                expected_weight REAL NOT NULL,
                received_weight REAL NOT NULL,
                banned_devices INTEGER DEFAULT 0,
                new_payment_card INTEGER DEFAULT 0,
                order_date TEXT NOT NULL,
                delivery_date TEXT NOT NULL,
                return_date TEXT NOT NULL,
                risk_score INTEGER DEFAULT 0,
                risk_level TEXT DEFAULT 'Pending',
                status TEXT DEFAULT 'Pending',
                tracking_id TEXT UNIQUE,
                staff_reason TEXT,
                pickup_date TEXT,
                pickup_status TEXT DEFAULT 'Pickup Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Add missing columns to an existing database
        columns = conn.execute(
            "PRAGMA table_info(returns)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        required_columns = {
            "risk_level": "TEXT DEFAULT 'Pending'",
            "status": "TEXT DEFAULT 'Pending'",
            "tracking_id": "TEXT",
            "staff_reason": "TEXT",
            "pickup_date": "TEXT",
            "pickup_status": "TEXT DEFAULT 'Pickup Pending'"
        }

        for column_name, column_type in required_columns.items():
            if column_name not in column_names:
                conn.execute(
                    f"ALTER TABLE returns ADD COLUMN {column_name} {column_type}"
                )

        # Create default staff account
        staff = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            ("staff@demo.com",)
        ).fetchone()

        if staff is None:
            hashed_password = generate_password_hash("staff123")

            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (
                "Staff",
                "staff@demo.com",
                hashed_password
            ))

        conn.commit()

    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
    print("Database created successfully!")
    print("Users and returns tables are ready.")
    print("Estimated pickup date column is ready.")
