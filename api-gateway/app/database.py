import os
import psycopg2
from psycopg2.extras import DictCursor


def get_db_connection():
    conn = psycopg2.connect(
        host='db',
        dbname=os.environ['POSTGRES_DB'],
        user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD']
    )
    return conn
