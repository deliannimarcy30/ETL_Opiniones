import pyodbc
import pandas as pd
import os

# Conexión
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=SistemaOpiniones;"
    "Trusted_Connection=yes;"
)

# Crear carpeta staging
os.makedirs("staging", exist_ok=True)

print("INICIANDO EXTRACCIÓN...")

try:
    # =========================
    # 1. RESEÑAS WEB
    # =========================
    query_reviews = "SELECT * FROM ReseñasWeb"
    df_reviews = pd.read_sql(query_reviews, conn)
    df_reviews.to_csv("staging/reseñas_web.csv", index=False)
    print("reseñas_web.csv creado")

    # =========================
    # 2. OPINIONES ENCUESTAS
    # =========================
    query_encuestas = "SELECT * FROM OpinionesEncuestas"
    df_encuestas = pd.read_sql(query_encuestas, conn)
    df_encuestas.to_csv("staging/opiniones_encuestas.csv", index=False)
    print("opiniones_encuestas.csv creado")

    # =========================
    # 3. COMENTARIOS SOCIALES
    # =========================
    query_social = "SELECT * FROM ComentariosSociales"
    df_social = pd.read_sql(query_social, conn)
    df_social.to_csv("staging/comentarios_sociales.csv", index=False)
    print("comentarios_sociales.csv creado")

    print("EXTRACCIÓN COMPLETA")

except Exception as e:
    print("ERROR:", e)

finally:
    conn.close()