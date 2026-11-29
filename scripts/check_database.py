"""Check that DATABASE_URL points to a reachable database."""
from app.database import DATABASE_URL, check_database_connection

if __name__ == "__main__":
    check_database_connection()
    print("Database connection OK")
    print("Driver:", DATABASE_URL.split(":", 1)[0])
