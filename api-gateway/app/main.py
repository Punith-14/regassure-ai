# api-gateway/app/main.py
# This service acts as the Backend-for-Frontend (BFF) and API Gateway[cite: 13, 128].
# It is the single, unified entry point for the React frontend, responsible for
# user authentication, request validation, and orchestrating calls to other services.
# We chose FastAPI for its high performance and native async support[cite: 132, 148].

import json
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from kafka import KafkaProducer

from . import auth, models, database

# Initialize the FastAPI app
app = FastAPI(title="RegAssure AI MVP")

# Configure CORS (Cross-Origin Resource Sharing) to allow our React frontend
# (running on localhost:3000) to communicate with this API (on localhost:8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the Kafka producer. This will be used to send messages to the
# central data backbone for asynchronous processing[cite: 35, 42].
producer = KafkaProducer(
    # Connect to the Kafka service within the Docker network
    bootstrap_servers='kafka:29092',
    # Serialize messages to a JSON string and encode as UTF-8 bytes.
    value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8')
)

# --- Authentication Endpoints ---


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user_in: models.UserCreate):
    """
    Handles new user and tenant registration. It's designed to be idempotent for tenants;
    if a tenant (broker name) already exists, it uses it, otherwise it creates a new one.
    """
    conn = database.get_db_connection()
    with conn.cursor(cursor_factory=database.psycopg2.extras.DictCursor) as cur:
        # Step 1: Find or create the tenant.
        cur.execute("SELECT id FROM tenants WHERE name = %s",
                    (user_in.tenant_name,))
        tenant = cur.fetchone()
        if not tenant:
            cur.execute(
                "INSERT INTO tenants (name) VALUES (%s) RETURNING id", (user_in.tenant_name,))
            tenant_id = cur.fetchone()['id']
        else:
            tenant_id = tenant['id']

        # Step 2: Check if the username is already taken *for this specific tenant*.
        cur.execute("SELECT id FROM users WHERE tenant_id = %s AND username = %s",
                    (tenant_id, user_in.username))
        if cur.fetchone():
            raise HTTPException(
                status_code=400, detail="Username already registered for this tenant")

        # Step 3: Hash the password and create the new user record.
        hashed_password = auth.get_password_hash(user_in.password)
        cur.execute("INSERT INTO users (tenant_id, username, hashed_password) VALUES (%s, %s, %s)",
                    (tenant_id, user_in.username, hashed_password))
        conn.commit()
    conn.close()
    return {"message": "User registered successfully"}


@app.post("/token", response_model=models.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Authenticates a user and returns a JWT (JSON Web Token).
    The JWT contains the user's ID, username, and tenant_id, which will be used
    in subsequent requests to identify the user and enforce data isolation.
    """
    conn = database.get_db_connection()
    with conn.cursor(cursor_factory=database.psycopg2.extras.DictCursor) as cur:
        # Find the user by username (globally, since we don't know the tenant yet).
        cur.execute(
            "SELECT id, tenant_id, hashed_password FROM users WHERE username = %s", (form_data.username,))
        user = cur.fetchone()
        # Verify the user exists and the password is correct.
        if not user or not auth.verify_password(form_data.password, user['hashed_password']):
            raise HTTPException(
                status_code=400, detail="Incorrect username or password")

        # Create a JWT containing the user's identity and tenant affiliation.
        access_token = auth.create_access_token(
            data={"sub": form_data.username,
                  "tenant_id": user['tenant_id'], "user_id": user['id']}
        )
    conn.close()
    return {"access_token": access_token, "token_type": "bearer"}

# --- Core Application Endpoints ---


@app.post("/api/trades", response_model=models.Trade)
def create_trade(trade: models.TradeCreate, current_user: dict = Depends(auth.get_current_user)):
    """
    Endpoint for ingesting trade data. It persists the data to the database
    and forwards it to the Kafka topic for real-time analysis.
    """
    conn = database.get_db_connection()
    with conn.cursor(cursor_factory=database.psycopg2.extras.DictCursor) as cur:
        # CRITICAL: Set the session variable for Row-Level Security.
        # This tells PostgreSQL the tenant_id for the current transaction.
        # All subsequent queries in this transaction will be automatically filtered by this ID.
        cur.execute("SET rls.tenant_id = %s",
                    (str(current_user['tenant_id']),))

        # Insert the trade data. The RLS policy ensures the user can only insert
        # into their own tenant's data scope.
        cur.execute(
            "INSERT INTO trades (tenant_id, user_id, symbol, quantity, price) VALUES (%s, %s, %s, %s, %s) RETURNING id, user_id, timestamp",
            (current_user['tenant_id'], current_user['user_id'],
             trade.symbol, trade.quantity, trade.price)
        )
        new_trade = cur.fetchone()
        conn.commit()

        # Publish the trade data to the 'trades_topic' on Kafka.
        # The alerting-service will consume this message to perform its analysis.
        trade_message = {
            **trade.dict(), "id": new_trade['id'], "tenant_id": current_user['tenant_id']}
        producer.send('trades_topic', trade_message)
        producer.flush()

    conn.close()
    # Return the newly created trade object to the frontend.
    return models.Trade(**trade.dict(), id=new_trade['id'], user_id=new_trade['user_id'], timestamp=new_trade['timestamp'])


@app.get("/api/alerts", response_model=List[models.Alert])
def read_alerts(current_user: dict = Depends(auth.get_current_user)):
    """
    Fetches all compliance alerts for the currently authenticated user's tenant.
    """
    conn = database.get_db_connection()
    alerts = []
    with conn.cursor(cursor_factory=database.psycopg2.extras.DictCursor) as cur:
        # Again, set the RLS session variable to ensure data isolation.
        cur.execute("SET rls.tenant_id = %s",
                    (str(current_user['tenant_id']),))
        # This SELECT query will now only return alerts where tenant_id matches.
        cur.execute(
            "SELECT id, alert_type, details, status, timestamp FROM alerts ORDER BY timestamp DESC")
        for record in cur.fetchall():
            alerts.append(models.Alert(**record))
    conn.close()
    return alerts


@app.get("/api/analytics/summary")
def get_analytics_summary(current_user: dict = Depends(auth.get_current_user)):
    """
    Provides summary data for dashboard visualizations. This endpoint performs
    aggregation queries on the alerts table for the current tenant.
    """
    conn = database.get_db_connection()
    summary_data = {}
    with conn.cursor(cursor_factory=database.psycopg2.extras.DictCursor) as cur:
        # CRITICAL: Set the RLS session variable to ensure data is scoped to the tenant.
        cur.execute("SET rls.tenant_id = %s",
                    (str(current_user['tenant_id']),))

        # Query 1: Count alerts by type (for a bar chart)
        cur.execute("""
            SELECT alert_type, COUNT(*) as count
            FROM alerts
            GROUP BY alert_type
            ORDER BY count DESC;
        """)
        alerts_by_type = cur.fetchall()
        summary_data['alerts_by_type'] = {
            row['alert_type']: row['count'] for row in alerts_by_type}

        # Query 2: Count alerts by status (for a pie chart)
        cur.execute("""
            SELECT status, COUNT(*) as count
            FROM alerts
            GROUP BY status;
        """)
        alerts_by_status = cur.fetchall()
        summary_data['alerts_by_status'] = {
            row['status']: row['count'] for row in alerts_by_status}

    conn.close()
    return summary_data
