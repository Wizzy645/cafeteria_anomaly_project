from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
from psycopg2.extras import execute_values
from typing import List

print("Initializing FastAPI Backend...")

app = FastAPI(title="Cafeteria Anomaly Detection API")

# Add CORS middleware to allow the browser dashboard to access the API safely
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database connection parameters (Update with your actual PostgreSQL password)
DB_USER = "postgres"
DB_PASSWORD = "Godisgood1."
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "postgres"  # Default database where we created the tables

# Pydantic schema for strict payload validation
class Transaction(BaseModel):
    transaction_id: str
    student_id: str
    transaction_timestamp: str
    amount: float
    category: str
    pos_terminal_id: str
    is_anomaly: int

def get_db_connection():
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

@app.post("/api/ingest")
def ingest_transactions(transactions: List[Transaction]):
    """Ingests an array of JSON transactions and saves them to PostgreSQL."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Prepare data for bulk insertion
    insert_query = """
        INSERT INTO cafeteria_transactions
        (transaction_id, student_id, transaction_timestamp, amount, category, pos_terminal_id)
        VALUES %s ON CONFLICT (transaction_id) DO NOTHING;
    """

    data_to_insert = [
        (t.transaction_id, t.student_id, t.transaction_timestamp, t.amount, t.category, t.pos_terminal_id)
        for t in transactions
    ]

    try:
        # execute_values is highly optimized for inserting thousands of rows instantly
        execute_values(cursor, insert_query, data_to_insert)
        conn.commit()
        return {"status": "success", "message": f"Successfully ingested {len(data_to_insert)} transactions into the database."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.get("/api/alerts")
def get_alerts():
    """Fetches flagged anomalies for the administrative dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT a.alert_timestamp, a.anomaly_score, a.algorithmic_explanation,
               t.student_id, t.amount, t.category
        FROM anomaly_alerts a
        JOIN cafeteria_transactions t ON a.transaction_id = t.transaction_id
        ORDER BY a.anomaly_score ASC;
    """

    try:
        cursor.execute(query)
        alerts_rows = cursor.fetchall()

        result = []
        for row in alerts_rows:
            result.append({
                "alert_timestamp": str(row[0]),
                "anomaly_score": round(float(row[1]), 3),
                "explanation": row[2],
                "student_id": row[3],
                "amount": float(row[4]),
                "category": row[5],
            })

        return {"status": "success", "total_alerts": len(result), "alerts": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
