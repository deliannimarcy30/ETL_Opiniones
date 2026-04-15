import requests
import pandas as pd 

class ApiExtractor:

    def __init__(self, url):
        self.url = url

    def extract(self):
        print("Consumiento API...")
        response = requests.get(self.url)
        data = response.json()
        return pd.DataFrame(data)