import json
import requests

print("Loading data and sending to API...")
with open("simulated_transactions.json", "r") as file:
    transactions = json.load(file)

response = requests.post("http://127.0.0.1:8000/api/ingest", json=transactions)
print(f"Server Response: {response.json()}")