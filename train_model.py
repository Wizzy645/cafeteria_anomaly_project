import pandas as pd
import psycopg2
from sklearn.ensemble import IsolationForest
import warnings
warnings.filterwarnings('ignore')

print("Connecting to database to extract historical transactions...")

# Database connection parameters
DB_USER = "postgres"
DB_PASSWORD = "Godisgood1." 
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "postgres"

def get_db_connection():
    return psycopg2.connect(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT)

conn = get_db_connection()

# Extract the data directly from our PostgreSQL ledger
query = "SELECT transaction_id, student_id, transaction_timestamp, amount, category FROM cafeteria_transactions;"
df = pd.read_sql(query, conn)

print(f"Successfully extracted {len(df)} transactions. Commencing feature engineering...")

# Feature Engineering: Convert timestamps and extract the hour of the transaction
df['transaction_timestamp'] = pd.to_datetime(df['transaction_timestamp'])
df['hour'] = df['transaction_timestamp'].dt.hour

# For this engine, we will analyze the monetary amount and the hour of the transaction
features = df[['amount', 'hour']]

print("Training the Scikit-Learn Isolation Forest model...")
# Initialize the model with 100 trees and an expected anomaly contamination rate of 1%
iso_forest = IsolationForest(n_estimators=100, contamination=0.01, random_state=42)

# FIX: We must fit (train) the model before making predictions
iso_forest.fit(features)

# Now we can safely calculate anomaly scores and classify them
df['anomaly_score'] = iso_forest.decision_function(features)
# The algorithm returns -1 for anomalies and 1 for normal transactions
df['is_anomaly'] = iso_forest.predict(features) 

# Filter out only the anomalous transactions
anomalies = df[df['is_anomaly'] == -1]
print(f"Algorithm computation complete. Isolated {len(anomalies)} abnormal transactions.")

print("Writing alerts to the anomaly_alerts database table...")
cursor = conn.cursor()
insert_query = """
    INSERT INTO anomaly_alerts (transaction_id, anomaly_score, algorithmic_explanation)
    VALUES (%s, %s, %s);
"""

# Loop through the detected anomalies and insert them into the database
for _, row in anomalies.iterrows():
    explanation = f"Algorithmic Flag: Abnormal spending behaviour detected. Amount: NGN {row['amount']} at hour {row['hour']}. Score: {row['anomaly_score']:.3f}"
    cursor.execute(insert_query, (str(row['transaction_id']), float(row['anomaly_score']), explanation))
    
conn.commit()
cursor.close()
conn.close()

print("Sprint 4 Complete! Anomaly alerts have been successfully logged to the database.")