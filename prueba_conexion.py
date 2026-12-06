import os
import psycopg
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine, text

url = make_url(os.environ["DATABASE_URL"])
password = os.environ["POSTGRES_PASSWORD"]

print("¿Contraseña URL coincide con POSTGRES_PASSWORD?:", url.password == password)

try:
    conn = psycopg.connect(
        host=url.host,
        port=url.port,
        dbname=url.database,
        user=url.username,
        password=password,
    )
    print("CONEXION DIRECTA EXITOSA")
    conn.close()
except Exception as error:
    print("ERROR CONEXION DIRECTA:", error)

try:
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as conn:
        print("CONEXION DATABASE_URL EXITOSA:", conn.execute(
            text("SELECT current_database(), current_user")
        ).one())
    engine.dispose()
except Exception as error:
    print("ERROR DATABASE_URL:", error)
