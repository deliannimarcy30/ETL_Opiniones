import pandas as pd
import pyodbc

class DatabaseExtractor:

    def __init__(self, connection_string, query):
        self.connection_string = connection_string
        self.query = query

    def extract(self):
        print("Leyendo BD...")
        conn = pyodbc.connect(self.connection_string)
        df = pd.read_sql(self.query, conn)
        conn.close()
        return df