import pandas as pd

class CsvExtractor:

    def __init__(self, file_path):
        self.file_path = file_path

    def extract(self):
        print("Leyendo CSV...")
        return pd.read_csv(self.file_path) 