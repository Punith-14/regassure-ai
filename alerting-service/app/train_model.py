# alerting-service/app/train_model.py
# This script handles the offline model training process as described in the technical plan.
# For the Phase 2 MVP, we use Scikit-learn's IsolationForest model, which is computationally
# efficient and effective at identifying statistical outliers.

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest


def train_and_save_model():
    """
    Trains a dummy Isolation Forest model on sample 'normal' data and saves it to a file.
    In a real-world scenario, this script would pull historical data from TimescaleDB
    to train a much more robust model.
    """
    print("Training Isolation Forest model...")

    # Step 1: Generate sample 'normal' trading data.
    # We create a dataset representing typical trades (e.g., quantity and price).
    # This establishes a baseline of normal behavior for the model to learn.
    np.random.seed(42)  # for reproducibility
    # 500 trades, qty up to 1000, price up to 5000
    normal_data = np.random.rand(500, 2) * np.array([1000, 5000])

    # Step 2: Initialize and train the Isolation Forest model.
    # 'contamination' is the expected proportion of anomalies in the dataset.
    # This is a key hyperparameter for this model.
    model = IsolationForest(
        n_estimators=100, contamination=0.05, random_state=42)
    model.fit(normal_data)
    print("Model training complete.")

    # Step 3: Save the trained model to a file using joblib.
    # The consumer service will load this file to make predictions on live data.
    model_filename = 'isolation_forest_model.joblib'
    joblib.dump(model, model_filename)
    print(f"Model saved to {model_filename}")


if __name__ == '__main__':
    train_and_save_model()
