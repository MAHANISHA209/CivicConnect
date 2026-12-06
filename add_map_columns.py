
import psycopg2

conn = psycopg2.connect(
    host="localhost",
    database="civicconnect_db",
    user="postgres",
     password="Maha@Civic2026"
)

cur = conn.cursor()

cur.execute("""
ALTER TABLE complaints
ADD COLUMN IF NOT EXISTS latitude DOUBLE PRECISION,
ADD COLUMN IF NOT EXISTS longitude DOUBLE PRECISION;
""")

conn.commit()

print("Map columns added successfully!")

cur.close()
conn.close()
