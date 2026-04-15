import pyodbc
import pandas as pd

print("INICIANDO CARGA DE DIMENSIONES...")

# Conexión al Data Warehouse
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=DW_SistemaOpiniones;"
    "Trusted_Connection=yes;"
)

cursor = conn.cursor()

try:
    # =========================
    # LEER DATOS DESDE STAGING
    # =========================
    df_reviews = pd.read_csv("staging/reseñas_web.csv")

    # =========================
    # DIMCLIENTE
    # =========================
    print("Cargando DimCliente...")

    clientes = df_reviews["NombreCliente"].dropna().unique()

    for nombre in clientes:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DimCliente WHERE Nombre = ?)
            INSERT INTO DimCliente (Nombre)
            VALUES (?)
        """, nombre, nombre)

    conn.commit()
    print(" DimCliente cargada")

    # =========================
    # DIMPRODUCTO
    # =========================
    print("Cargando DimProducto...")

    productos = df_reviews["NombreProducto"].dropna().unique()

    for producto in productos:
        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DimProducto WHERE NombreProducto = ?)
            INSERT INTO DimProducto (NombreProducto)
            VALUES (?)
        """, producto, producto)

    conn.commit()
    print("DimProducto cargada")

    # =========================
    # DIMFUENTE
    # =========================
    print("Verificando DimFuente...")

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM DimFuente WHERE NombreFuente = 'Reseñas Web')
        INSERT INTO DimFuente (NombreFuente, TipoFuente)
        VALUES ('Reseñas Web', 'BD_RELACIONAL')
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM DimFuente WHERE NombreFuente = 'Encuestas')
        INSERT INTO DimFuente (NombreFuente, TipoFuente)
        VALUES ('Encuestas', 'CSV')
    """)

    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM DimFuente WHERE NombreFuente = 'API Comentarios')
        INSERT INTO DimFuente (NombreFuente, TipoFuente)
        VALUES ('API Comentarios', 'API_REST')
    """)

    conn.commit()
    print(" DimFuente lista")

    # =========================
    # DIMFECHA
    # =========================
    print("Cargando DimFecha...")

    df_reviews["Fecha"] = pd.to_datetime(df_reviews["Fecha"], errors="coerce")

    fechas = df_reviews["Fecha"].dropna().unique()

    for fecha in fechas:
        f = pd.to_datetime(fecha)

        id_fecha = int(f.strftime("%Y%m%d"))

        cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM DimFecha WHERE IdFecha = ?)
            INSERT INTO DimFecha (
                IdFecha, Fecha, Dia, Mes, NombreMes, Trimestre, Anio, Semana, EsFinSemana
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        id_fecha,
        id_fecha,
        f,
        f.day,
        f.month,
        f.strftime("%B"),
        (f.month - 1) // 3 + 1,
        f.year,
        f.isocalendar()[1],
        1 if f.weekday() >= 5 else 0
        )

    conn.commit()
    print(" DimFecha cargada")

    print("TODAS LAS DIMENSIONES CARGADAS")

except Exception as e:
    print(" ERROR:", e)

finally:
    conn.close()