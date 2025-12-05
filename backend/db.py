import mysql.connector
from mysql.connector import pooling

from config import settings

connection_pool = pooling.MySQLConnectionPool(
    pool_name="clinicbook_pool",
    pool_size=5,
    host=settings.mysql_host,
    port=settings.mysql_port,
    user=settings.mysql_user,
    password=settings.mysql_password,
    database=settings.mysql_db,
    charset="utf8mb4",
    collation="utf8mb4_unicode_ci",
)


def get_connection():
    return connection_pool.get_connection()


if __name__ == "__main__":
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT DATABASE();")
                row = cur.fetchone()
                print("Conectado ao banco:", row[0])
    except mysql.connector.Error as exc:
        print("Erro ao conectar:", exc)
