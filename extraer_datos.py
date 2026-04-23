import pandas as pd
import pyodbc
import os

os.makedirs("staging", exist_ok=True)

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=SistemaOpiniones;"
    "Trusted_Connection=yes;"
)

print("INICIANDO EXTRACCIÓN...")

# =========================
# 1. RESEÑAS WEB (BD Relacional)
# =========================
df_reviews = pd.read_sql("SELECT * FROM ReseñasWeb", conn)
df_reviews.to_csv("staging/reseñas_web.csv", index=False)
print("reseñas_web.csv:", len(df_reviews), "filas")

# =========================
# 2. OPINIONES ENCUESTAS (CSV)
# =========================
df_encuestas = pd.read_csv("data/surveys_part1.csv")
df_encuestas["NombreCliente"] = "Cliente_" + df_encuestas["IdCliente"].astype(str)
df_encuestas["NombreProducto"] = "Producto_" + df_encuestas["IdProducto"].astype(str)
df_encuestas = df_encuestas[["IdOpinion", "Comentario", "Fecha", "NombreCliente", "NombreProducto"]]
df_encuestas.to_csv("staging/opiniones_encuestas.csv", index=False)
print("opiniones_encuestas.csv:", len(df_encuestas), "filas")

# =========================
# 3. COMENTARIOS SOCIALES (API REST)
# =========================
df_social = pd.read_sql("SELECT * FROM ComentariosSociales", conn)
df_social.to_csv("staging/comentarios_sociales.csv", index=False)
print("comentarios_sociales.csv:", len(df_social), "filas")

conn.close()
print("EXTRACCIÓN COMPLETA") 