import pyodbc

connection_string = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=SistemaOpiniones;"
    "Trusted_Connection=yes;"
)

try:
    conn = pyodbc.connect(connection_string)
    print(" CONECTÓ POR FIN ")

except Exception as e:
    print(" ERROR:", e)