from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st

SCRIPT_DIR = Path(__file__).resolve().parent
DB_PATH = SCRIPT_DIR / "food_wastage.db"

QUERIES = [
    {
        "id": "providers_receivers_by_city",
        "title": "Providers and receivers by city",
        "sql": """
            SELECT City AS city,
                   SUM(Providers) AS provider_count,
                   SUM(Receivers) AS receiver_count
            FROM (
                SELECT City, COUNT(*) AS Providers, 0 AS Receivers
                FROM providers
                GROUP BY City
                UNION ALL
                SELECT City, 0 AS Providers, COUNT(*) AS Receivers
                FROM receivers
                GROUP BY City
            )
            GROUP BY City
            ORDER BY City;
            """,
    },
    {
        "id": "top_food_providers",
        "title": "Top food-providing organizations",
        "sql": """
            SELECT p.Provider_ID,
                   p.Name AS Provider_Name,
                   SUM(f.Quantity) AS total_food
            FROM providers p
            JOIN food_listings f ON p.Provider_ID = f.Provider_ID
            GROUP BY p.Provider_ID, p.Name
            ORDER BY total_food DESC;
            """,
    },
    {
        "id": "providers_in_delhi",
        "title": "Provider contact information in Delhi",
        "sql": """
            SELECT Name, Contact, City
            FROM providers
            WHERE City = 'Delhi';
            """,
    },
    {
        "id": "receiver_with_most_claims",
        "title": "Receiver with the most claims",
        "sql": """
            SELECT r.Name,
                   COUNT(c.Claim_ID) AS total_claims
            FROM claims c
            JOIN receivers r ON c.Receiver_ID = r.Receiver_ID
            GROUP BY r.Name
            ORDER BY total_claims DESC
            LIMIT 1;
            """,
    },
    {
        "id": "total_food_available",
        "title": "Total quantity of food available",
        "sql": """
            SELECT SUM(Quantity) AS total_food_available
            FROM food_listings;
            """,
    },
    {
        "id": "city_with_most_listings",
        "title": "City with the highest number of food listings",
        "sql": """
            SELECT p.City,
                   COUNT(*) AS total_listing
            FROM food_listings f
            JOIN providers p ON f.Provider_ID = p.Provider_ID
            GROUP BY p.City
            ORDER BY total_listing DESC;
            """,
    },
    {
        "id": "most_common_food_types",
        "title": "Most common food types",
        "sql": """
            SELECT Food_Type,
                   COUNT(*) AS frequency
            FROM food_listings
            GROUP BY Food_Type
            ORDER BY frequency DESC;
            """,
    },
    {
        "id": "food_claims_per_item",
        "title": "Food claims per item",
        "sql": """
            SELECT f.Food_Name,
                   COUNT(c.Claim_ID) AS total_claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            GROUP BY f.Food_Name;
            """,
    },
    {
        "id": "top_successful_providers",
        "title": "Provider with most successful claims",
        "sql": """
            SELECT p.Name,
                   COUNT(c.Claim_ID) AS successful_claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            JOIN providers p ON f.Provider_ID = p.Provider_ID
            WHERE c.Status = 'Completed'
            GROUP BY p.Name
            ORDER BY successful_claims DESC;
            """,
    },
    {
        "id": "claim_status_distribution",
        "title": "Food claims status distribution",
        "sql": """
            SELECT Status,
                   ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM claims), 2) AS percentage
            FROM claims
            GROUP BY Status;
            """,
    },
    {
        "id": "avg_quantity_by_receiver",
        "title": "Average food quantity claimed per receiver",
        "sql": """
            SELECT r.Name,
                   AVG(f.Quantity) AS avg_quantity
            FROM claims c
            JOIN receivers r ON c.Receiver_ID = r.Receiver_ID
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            GROUP BY r.Name;
            """,
    },
    {
        "id": "most_claimed_meal_types",
        "title": "Most claimed meal types",
        "sql": """
            SELECT f.Meal_Type,
                   COUNT(c.Claim_ID) AS total_claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            GROUP BY f.Meal_Type
            ORDER BY total_claims DESC;
            """,
    },
    {
        "id": "donated_quantity_by_provider",
        "title": "Total donated quantity by provider",
        "sql": """
            SELECT p.Name,
                   SUM(f.Quantity) AS total_donated
            FROM providers p
            JOIN food_listings f ON p.Provider_ID = f.Provider_ID
            GROUP BY p.Name;
            """,
    },
]


def run_query(sql: str) -> pd.DataFrame:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database file not found at {DB_PATH}.")
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)


def get_query(query_id: str):
    for query in QUERIES:
        if query["id"] == query_id:
            return query
    return None


def get_database_summary() -> dict:
    summary = {}
    if not DB_PATH.exists():
        return summary
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM providers")
        summary["Providers"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM receivers")
        summary["Receivers"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM food_listings")
        summary["Food listings"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM claims")
        summary["Claims"] = cursor.fetchone()[0]
        cursor.execute("SELECT COALESCE(SUM(Quantity), 0) FROM food_listings")
        summary["Total food quantity"] = cursor.fetchone()[0]
    return summary


st.set_page_config(
    page_title="Food Wastage Dashboard",
    page_icon="🥗",
    layout="wide",
)

st.title("Food Wastage Dashboard")
st.markdown(
    "Explore your local `food_wastage.db` dataset with interactive visualizations and query results."
)

if not DB_PATH.exists():
    st.error(f"Database file not found at {DB_PATH}. Please place `food_wastage.db` in this folder.")
    st.stop()

summary = get_database_summary()
with st.container():
    cols = st.columns(5)
    for idx, (label, value) in enumerate(summary.items()):
        cols[idx].metric(label, value)

st.sidebar.header("Select a report")
selection = st.sidebar.selectbox(
    "Report",
    [query["title"] for query in QUERIES],
    index=0,
)

selected_query = next(q for q in QUERIES if q["title"] == selection)

st.subheader(selected_query["title"])

with st.expander("SQL query", expanded=False):
    st.code(selected_query["sql"].strip(), language="sql")

try:
    df = run_query(selected_query["sql"])
    if df.empty:
        st.info("No rows returned for this query.")
    else:
        st.dataframe(df, use_container_width=True)
except Exception as e:
    st.error(f"Error running query: {e}")
