import pandas as pd
import numpy as np
import uuid
import random
from datetime import datetime, timedelta

print("Initializing Synthetic Data Generation...")

# Core Parameters
num_students = 200
num_normal_tx = 8000
categories = ["Hot Meal", "Snack", "Beverage", "Dessert", "Coffee"]
terminals = ["T01", "T02", "T03", "T04", "T05"]

# Generate Anonymised Student IDs
student_ids = [f"STU{i:04d}" for i in range(1, num_students + 1)]

data = []
start_date = datetime(2026, 5, 1, 8, 0, 0)

# 1. GENERATE NORMATIVE BASELINE
print("Generating normal spending behaviour...")
for _ in range(num_normal_tx):
    student = random.choice(student_ids)
    
    # Simulate peak cafeteria hours (e.g., lunch rush around 13:00)
    hour_offset = int(np.random.normal(13, 2)) 
    hour_offset = max(8, min(18, hour_offset)) # Keep within 8am - 6pm
    
    tx_time = start_date + timedelta(days=random.randint(0, 30), hours=hour_offset, minutes=random.randint(0, 59))
    amount = round(np.random.normal(1500, 500), 2) # Average meal cost around 1500
    amount = max(200, amount) # No transaction below 200
    
    data.append({
        "transaction_id": str(uuid.uuid4()),
        "student_id": student,
        "transaction_timestamp": tx_time.isoformat(),
        "amount": amount,
        "category": random.choice(categories),
        "pos_terminal_id": random.choice(terminals),
        "is_anomaly": 0 # Ground truth flag (0 = normal)
    })

# 2. INJECT VOLUME ANOMALIES (Extreme Purchases)
print("Injecting volume anomalies...")
for _ in range(50):
    tx_time = start_date + timedelta(days=random.randint(0, 30), hours=random.randint(8, 18))
    data.append({
        "transaction_id": str(uuid.uuid4()),
        "student_id": random.choice(student_ids),
        "transaction_timestamp": tx_time.isoformat(),
        "amount": round(np.random.uniform(15000, 35000), 2), # Massively expensive purchase
        "category": "Hot Meal",
        "pos_terminal_id": random.choice(terminals),
        "is_anomaly": 1 # Ground truth flag (1 = anomaly)
    })

# 3. INJECT VELOCITY ANOMALIES (Card theft simulation - Transaction Bursts)
print("Injecting velocity anomalies...")
for _ in range(5): # 5 different students get their cards "stolen"
    victim_student = random.choice(student_ids)
    burst_time = start_date + timedelta(days=random.randint(1, 29), hours=random.randint(9, 17))
    
    for i in range(12): # 12 transactions executed in under 6 minutes
        data.append({
            "transaction_id": str(uuid.uuid4()),
            "student_id": victim_student,
            "transaction_timestamp": (burst_time + timedelta(seconds=i*30)).isoformat(),
            "amount": round(np.random.uniform(500, 1500), 2),
            "category": "Snack",
            "pos_terminal_id": random.choice(terminals),
            "is_anomaly": 1
        })

# Compile, sort chronologically, and export
print("Compiling dataset...")
df = pd.DataFrame(data)
df = df.sort_values(by="transaction_timestamp").reset_index(drop=True)

# Export to JSON (This simulates the exact JSON payloads our API will ingest later)
df.to_json("simulated_transactions.json", orient="records", indent=4)

print(f"Success! {len(df)} transactions have been generated and saved to 'simulated_transactions.json'.")