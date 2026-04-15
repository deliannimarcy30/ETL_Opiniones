import os
import json
import pandas as pd
import pyodbc
import requests

print(" INICIANDO EXTRACCIÓN...")

# =========================
# CONFIG
# =========================
with open("config.json") as f:
    config = json.load(f)

conn_str = config["database"]["connection_string"]
staging = config["files"]["staging_path"]
csv_path = config["files"]["csv_path"]
api_url = config["api"]["url"]

os.makedirs(staging, exist_ok=True)

# =========================
# 🔌 CONEXIÓN BD
# =========================
conn = pyodbc.connect(conn_str)

try:
    # =========================
    #  1. RESEÑAS WEB (CON JOIN)
    # =========================
    print("Leyendo BD - ReseñasWeb...")

    query_reviews = """
    SELECT 
        r.IdReview,
        r.Comentario,
        r.Fecha,
        c.Nombre AS NombreCliente,
        p.Nombre AS NombreProducto
    FROM ReseñasWeb r
    INNER JOIN Clientes c ON r.IdCliente = c.IdCliente
    INNER JOIN Productos p ON r.IdProducto = p.IdProducto
    """

    df_reviews = pd.read_sql(query_reviews, conn)
    df_reviews.to_csv(f"{staging}/reseñas_web.csv", index=False)

    print(" ReseñasWeb extraídas")

    # =========================
    #  2. OPINIONES ENCUESTAS
    # =========================
    print("Leyendo BD - OpinionesEncuestas...")

    query_encuestas = """
    SELECT 
        o.IdOpinion,
        o.Comentario,
        o.Fecha,
        c.Nombre AS NombreCliente,
        p.Nombre AS NombreProducto
    FROM OpinionesEncuestas o
    INNER JOIN Clientes c ON o.IdCliente = c.IdCliente
    INNER JOIN Productos p ON o.IdProducto = p.IdProducto
    """

    df_encuestas = pd.read_sql(query_encuestas, conn)
    df_encuestas.to_csv(f"{staging}/opiniones_encuestas.csv", index=False)

    print(" OpinionesEncuestas extraídas")

    # =========================
    #  3. COMENTARIOS SOCIALES
    # =========================
    print("Leyendo BD - ComentariosSociales...")

    query_social = """
    SELECT 
        s.IdComment,
        s.Comentario,
        s.Fecha,
        c.Nombre AS NombreCliente,
        p.Nombre AS NombreProducto
    FROM ComentariosSociales s
    INNER JOIN Clientes c ON s.IdCliente = c.IdCliente
    INNER JOIN Productos p ON s.IdProducto = p.IdProducto
    """

    df_social = pd.read_sql(query_social, conn)
    df_social.to_csv(f"{staging}/comentarios_sociales.csv", index=False)

    print(" ComentariosSociales extraídos")

    # =========================
    #  4. CSV
    # =========================
    print("Leyendo CSV...")

    if os.path.exists(csv_path):
        df_csv = pd.read_csv(csv_path)
        df_csv.to_csv(f"{staging}/csv_encuestas.csv", index=False)
        print(" CSV extraído")
    else:
        print(" CSV no encontrado")

    # =========================
    #  5. API
    # =========================
    print("Consumiento API...")

    try:
        response = requests.get(api_url)
        data = response.json()

        df_api = pd.DataFrame(data)
        df_api.to_csv(f"{staging}/api_data.csv", index=False)

        print(" API extraída")

    except Exception as e:
        print("Error con API:", e)

    print("EXTRACCIÓN COMPLETA")

except Exception as e:
    print(" ERROR:", e)

finally:
    conn.close()