from fastapi import FastAPI, HTTPException
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI(title="Local Surveillance Analytics API")
DB_URL = "dbname=analytics user=admin password=localpass host=localhost"


def get_db_connection():
    return psycopg2.connect(DB_URL)


@app.get("/stats")
def get_statistics(zone: str = None, start_time: str = None, end_time: str = None):
    """
    Returns aggregated statistics. Example: /stats?zone=restricted_area_1
    """
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    query = """
            SELECT event_type, object_type, COUNT(*) as count
            FROM events
            WHERE 1=1 \
            """
    params = []

    if zone:
        query += " AND zone_name = %s"
        params.append(zone)

    query += " GROUP BY event_type, object_type"

    try:
        cursor.execute(query, params)
        results = cursor.fetchall()
        return {"status": "success", "data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)