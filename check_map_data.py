
from app import get_db_connection

conn = get_db_connection()
cur = conn.cursor()

cur.execute("""
SELECT complaint_id, category, location,
       latitude, longitude
FROM complaints
ORDER BY complaint_id DESC
LIMIT 5;
""")

rows = cur.fetchall()

for row in rows:
    print(row)

cur.close()
conn.close()

