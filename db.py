import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash
from config import Config

def get_db_connection():
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False
    )

def sinkronkan_password_awal():
    password_bawaan = {
        "admin": "admin123",
        "kevin": "kevin123",
        "andi": "andi1234",
    }
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            for username, plain_pw in password_bawaan.items():
                cur.execute("SELECT id, password_hash FROM users WHERE username = %s", (username,))
                row = cur.fetchone()
                if row and row["password_hash"] == "placeholder":
                    cur.execute(
                        "UPDATE users SET password_hash = %s WHERE id = %s",
                        (generate_password_hash(plain_pw), row["id"])
                    )
        conn.commit()
    finally:
        conn.close()