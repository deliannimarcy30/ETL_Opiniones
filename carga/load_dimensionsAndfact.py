import pyodbc
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=DW_SistemaOpiniones;"
    "Trusted_Connection=yes;"
)
cursor = conn.cursor()
logger.info("Conexión exitosa a DW_SistemaOpiniones")

def detectar_sentimiento(comentario):
    if pd.isna(comentario):
        return "Neutro"
    comentario = str(comentario).lower()
    palabras_positivas = ["excelente", "bueno", "recomiendo", "satisfecho",
                          "perfecto", "encanta", "contento", "calidad", "superior",
                          "rapido", "rápido", "funciona", "correcto", "cumple"]
    palabras_negativas = ["malo", "pésimo", "pesimo", "insatisfecho", "dañado",
                          "tardío", "tardio", "no volvería", "no volveria",
                          "decepcionante", "problema", "error", "daño", "mala", "rompió"]
    positivos = sum(1 for p in palabras_positivas if p in comentario)
    negativos = sum(1 for p in palabras_negativas if p in comentario)
    if positivos > negativos:
        return "Positivo"
    elif negativos > positivos:
        return "Negativo"
    else:
        return "Neutro"

def get_id_fecha(fecha_str):
    try:
        return int(pd.to_datetime(str(fecha_str)[:10]).strftime("%Y%m%d"))
    except:
        return None

try:
    # =========================
    # 🧹 PROCESO DE LIMPIEZA
    # =========================
    logger.info("🧹 INICIANDO PROCESO DE LIMPIEZA...")
    cursor.execute("DELETE FROM FactComentarios")
    conn.commit()
    logger.info("✅ FactComentarios limpia")

    # =========================
    # LEER ARCHIVOS
    # =========================
    df_reviews   = pd.read_csv("staging/reseñas_web.csv")
    df_encuestas = pd.read_csv("staging/opiniones_encuestas.csv")
    df_social    = pd.read_csv("staging/comentarios_sociales.csv")

    logger.info(f"Reseñas Web: {len(df_reviews)} filas")
    logger.info(f"Encuestas: {len(df_encuestas)} filas")
    logger.info(f"Redes Sociales: {len(df_social)} filas")

    # =========================
    # DIMCLIENTE
    # =========================
    logger.info("Cargando DimCliente...")
    clientes = set()

    for val in df_reviews["IdCliente"].dropna().unique():
        clientes.add(f"Cliente_{int(val)}")
    for val in df_encuestas["NombreCliente"].dropna().unique():
        clientes.add(str(val))
    for val in df_social["IdCliente"].dropna().unique():
        clientes.add(f"Cliente_{int(val)}")

    for nombre in clientes:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DimCliente WHERE Nombre = ?)
            INSERT INTO DimCliente (Nombre) VALUES (?)
        """, nombre, nombre)
    conn.commit()
    logger.info(f"✅ DimCliente cargada: {len(clientes)} clientes")

    # =========================
    # DIMPRODUCTO
    # =========================
    logger.info("Cargando DimProducto...")
    productos = set()

    for val in df_reviews["IdProducto"].dropna().unique():
        productos.add(f"Producto_{int(val)}")
    for val in df_encuestas["NombreProducto"].dropna().unique():
        productos.add(str(val))
    for val in df_social["IdProducto"].dropna().unique():
        productos.add(f"Producto_{int(val)}")

    for nombre in productos:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DimProducto WHERE NombreProducto = ?)
            INSERT INTO DimProducto (NombreProducto) VALUES (?)
        """, nombre, nombre)
    conn.commit()
    logger.info(f"DimProducto cargada: {len(productos)} productos")

    # =========================
    # DIMFUENTE
    # =========================
    logger.info("Cargando DimFuente...")
    cursor.execute("DELETE FROM DimFuente")
    fuentes = [
        ("Reseñas Web",       "BD_RELACIONAL"),
        ("Encuestas Internas", "CSV"),
        ("Redes Sociales",    "API_REST")
    ]
    for nombre, tipo in fuentes:
        cursor.execute("""
            INSERT INTO DimFuente (NombreFuente, TipoFuente) VALUES (?, ?)
        """, nombre, tipo)
    conn.commit()
    logger.info("DimFuente cargada")

    # =========================
    # DIMSENTIMIENTO
    # =========================
    logger.info("Cargando DimSentimiento...")
    cursor.execute("DELETE FROM DimSentimiento")
    sentimientos = [
        ("Positivo", 0.600, 1.000),
        ("Neutro",   0.400, 0.599),
        ("Negativo", 0.000, 0.399)
    ]
    for tipo, score_min, score_max in sentimientos:
        cursor.execute("""
            INSERT INTO DimSentimiento (TipoSentimiento, ScoreMin, ScoreMax)
            VALUES (?, ?, ?)
        """, tipo, score_min, score_max)
    conn.commit()
    logger.info("DimSentimiento cargada")

    # =========================
    # DIMFECHA
    # =========================
    logger.info("Cargando DimFecha...")
    cursor.execute("DELETE FROM DimFecha")
    fechas = set()
    fechas.update(df_reviews["Fecha"].dropna().astype(str).str[:10].tolist())
    fechas.update(df_encuestas["Fecha"].dropna().astype(str).str[:10].tolist())
    fechas.update(df_social["Fecha"].dropna().astype(str).str[:10].tolist())

    for fecha_str in sorted(fechas):
        try:
            f = pd.to_datetime(fecha_str[:10])
            id_fecha = int(f.strftime("%Y%m%d"))
            cursor.execute("""
                IF NOT EXISTS (SELECT 1 FROM DimFecha WHERE IdFecha = ?)
                INSERT INTO DimFecha (IdFecha, Fecha, Dia, Mes, NombreMes, Trimestre, Anio, Semana, EsFinSemana)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, id_fecha, id_fecha, f.date(), int(f.day), int(f.month),
                str(f.strftime("%B")), int((f.month - 1) // 3 + 1),
                int(f.year), int(f.isocalendar()[1]),
                int(1 if f.weekday() >= 5 else 0))
        except Exception as e:
            logger.warning(f"Fecha inválida {fecha_str}: {e}")
    conn.commit()
    logger.info("✅ DimFecha cargada")

    # =========================
    # MAPAS DE LOOKUP
    # =========================
    cursor.execute("SELECT Nombre, IdCliente FROM DimCliente")
    map_cliente = {r[0]: r[1] for r in cursor.fetchall()}

    cursor.execute("SELECT NombreProducto, IdProducto FROM DimProducto")
    map_producto = {r[0]: r[1] for r in cursor.fetchall()}

    cursor.execute("SELECT NombreFuente, IdFuente FROM DimFuente")
    map_fuente = {r[0]: r[1] for r in cursor.fetchall()}

    cursor.execute("SELECT IdFecha, IdFecha FROM DimFecha")
    map_fecha = {r[0]: r[1] for r in cursor.fetchall()}

    cursor.execute("SELECT TipoSentimiento, IdSentimiento FROM DimSentimiento")
    map_sentimiento = {r[0]: r[1] for r in cursor.fetchall()}

    # =========================
    # FACTCOMENTARIOS
    # =========================
    logger.info("Cargando FactComentarios...")
    insertados = 0
    fallidos   = 0

    sql_fact = """
        INSERT INTO FactComentarios (
            IdCliente, IdProducto, IdFuente, IdFecha, IdSentimiento,
            Comentario, IdExterno
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    # --- Reseñas Web ---
    for _, row in df_reviews.iterrows():
        try:
            nombre_cliente  = f"Cliente_{int(row['IdCliente'])}"  if pd.notna(row['IdCliente'])  else "Desconocido"
            nombre_producto = f"Producto_{int(row['IdProducto'])}" if pd.notna(row['IdProducto']) else "Desconocido"
            id_fecha        = get_id_fecha(row["Fecha"])

        
            id_cliente      = map_cliente.get(nombre_cliente)
            id_producto     = map_producto.get(nombre_producto)
            id_fuente       = map_fuente.get("Reseñas Web")
            id_fecha_val    = map_fecha.get(id_fecha)
            etiqueta        = detectar_sentimiento(row.get("Comentario"))
            id_sentimiento  = map_sentimiento.get(etiqueta)

            if not all([id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento]):
                fallidos += 1
                continue

            cursor.execute(sql_fact, (
                id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento,
                str(row.get("Comentario", "")),
                str(row.get("IdReview", "0"))
            ))
            insertados += 1
        except Exception as e:
            logger.warning(f"Error reseña: {e}")
            fallidos += 1

    # --- Encuestas ---
    for _, row in df_encuestas.iterrows():
        try:
            nombre_cliente  = str(row.get("NombreCliente", "Desconocido"))
            nombre_producto = str(row.get("NombreProducto", "Desconocido"))
            id_fecha        = get_id_fecha(row["Fecha"])

            id_cliente      = map_cliente.get(nombre_cliente)
            id_producto     = map_producto.get(nombre_producto)
            id_fuente       = map_fuente.get("Encuestas Internas")
            id_fecha_val    = map_fecha.get(id_fecha)
            etiqueta        = detectar_sentimiento(row.get("Comentario"))
            id_sentimiento  = map_sentimiento.get(etiqueta)

            if not all([id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento]):
                fallidos += 1
                continue

            cursor.execute(sql_fact, (
                id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento,
                str(row.get("Comentario", "")),
                str(row.get("IdOpinion", "0"))
            ))
            insertados += 1
        except Exception as e:
            logger.warning(f"Error encuesta: {e}")
            fallidos += 1

    # --- Redes Sociales ---
    for _, row in df_social.iterrows():
        try:
            nombre_cliente  = f"Cliente_{int(row['IdCliente'])}"  if pd.notna(row['IdCliente'])  else "Desconocido"
            nombre_producto = f"Producto_{int(row['IdProducto'])}" if pd.notna(row['IdProducto']) else "Desconocido"
            id_fecha        = get_id_fecha(row["Fecha"])

            id_cliente      = map_cliente.get(nombre_cliente)
            id_producto     = map_producto.get(nombre_producto)
            id_fuente       = map_fuente.get("Redes Sociales")
            id_fecha_val    = map_fecha.get(id_fecha)
            etiqueta        = detectar_sentimiento(row.get("Comentario"))
            id_sentimiento  = map_sentimiento.get(etiqueta)

            if not all([id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento]):
                fallidos += 1
                continue

            cursor.execute(sql_fact, (
                id_cliente, id_producto, id_fuente, id_fecha_val, id_sentimiento,
                str(row.get("Comentario", "")),
                str(row.get("IdComment", "0"))
            ))
            insertados += 1
        except Exception as e:
            logger.warning(f"Error social: {e}")
            fallidos += 1

    conn.commit()
    logger.info(f"FactComentarios cargada: {insertados} registros")
    logger.info(f"Fallidos: {fallidos}")

    # =========================
    # RESUMEN FINAL
    # =========================
    logger.info("=" * 50)
    for tabla in ["DimCliente", "DimProducto", "DimFecha", "DimFuente", "DimSentimiento", "FactComentarios"]:
        cursor.execute(f"SELECT COUNT(*) FROM {tabla}")
        n = cursor.fetchone()[0]
        logger.info(f"  {tabla:<25} {n:>6} registros")
    logger.info("=" * 50)

except Exception as e:
    logger.error(f"ERROR GENERAL: {e}")
    conn.rollback()
    raise
finally:
    conn.close()