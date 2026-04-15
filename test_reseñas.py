import pyodbc
import pandas as pd
import os

# 🔌 Conexión
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=SistemaOpiniones;"
    "Trusted_Connection=yes;"
)

# 🧠 Query
query = "SELECT * FROM ReseñasWeb"

# Ejecutar consulta
df = pd.read_sql(query, conn)

# Crear carpeta staging si no existe
os.makedirs("staging", exist_ok=True)

# Guardar archivo CSV
ruta = "staging/reseñas_web.csv"
df.to_csv(ruta, index=False)

print("✅ CSV creado en:", ruta)

# Cerrar conexión
conn.close()