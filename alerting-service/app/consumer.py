# alerting-service/app/consumer.py
# This is the updated implementation for the "AI-Powered Sentinel".
# The simple rule-based logic has been replaced with a call to a pre-trained
# Scikit-learn model, fulfilling the primary objective of this phase.

import json
import os
import time
import psycopg2
import joblib
import numpy as np
from kafka import KafkaConsumer

print("Alerting service (Phase 2: ML-Powered) starting...")

# --- Model Loading ---
# Load the pre-trained Isolation Forest model that was created during the Docker build.
# This aligns with the plan to serve trained models for real-time inference.
try:
    model = joblib.load('/code/app/isolation_forest_model.joblib')
    print("Successfully loaded pre-trained Isolation Forest model.")
except FileNotFoundError:
    print("FATAL: Model file not found. Ensure train_model.py ran successfully.")
    exit(1)  # Exit if the model isn't available

# Delay to allow Kafka to initialize.
time.sleep(20)


def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    return psycopg2.connect(
        host='db',
        dbname=os.environ['POSTGRES_DB'],
        user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD']
    )


# Kafka Consumer setup (remains the same as Phase 1)
consumer = KafkaConsumer(
    'trades_topic',
    bootstrap_servers='kafka:2902',
    auto_offset_reset='earliest',
    group_id='alerting_group_ml',  # Changed group_id to re-process topic from start
    value_deserializer=lambda x: json.loads(x.decode('utf-8'))
)

print("Kafka consumer connected. Waiting for trades...")

for message in consumer:
    trade = message.value
    print(f"Processing trade: {trade}")

    # --- Phase 2: Machine Learning Anomaly Detection ---
    alert_triggered = False

    # Step 1: Feature Extraction.
    # Prepare the incoming trade data into a format the model can understand (a numpy array).
    # The features must be in the same order as the training data (quantity, price).
    features = np.array([[trade['quantity'], trade['price']]])

    # Step 2: Model Inference.
    # Use the loaded model to predict if the data point is an anomaly.
    # The model returns '-1' for an anomaly (outlier) and '1' for normal (inlier).
    prediction = model.predict(features)

    # Step 3: Alert Generation.
    # If the model flags the trade as an anomaly, create an alert.
    if prediction[0] == -1:
        alert_triggered = True
        alert_type = "ML Anomaly Detected (Isolation Forest)"
        alert_details = (f"Trade for {trade['symbol']} with quantity {trade['quantity']} "
                         f"and price {trade['price']} was flagged as a statistical outlier by the AI Sentinel.")

    if alert_triggered:
        print(f"ALERT: {alert_type} for Tenant ID {trade['tenant_id']}.")
        try:
            conn = get_db_connection()
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO alerts (tenant_id, trade_id, alert_type, details) VALUES (%s, %s, %s, %s)",
                    (trade['tenant_id'], trade['id'],
                     alert_type, alert_details)
                )
                conn.commit()
            conn.close()
            print("ML-generated alert successfully saved to database.")
        except Exception as e:
            print(f"Error saving alert to database: {e}")
