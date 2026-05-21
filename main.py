from fastapi import FastAPI
from pydantic import BaseModel
import pandas as pd

# =========================================================
# LOAD DATASETS
# =========================================================

cities_df = pd.read_csv("uk_cities.csv")
areas_df = pd.read_csv("uk_areas.csv")
schools_df = pd.read_csv("uk_schools.csv")
living_df = pd.read_csv("living_costs.csv")

# =========================================================
# FASTAPI APP
# =========================================================

app = FastAPI()

# =========================================================
# USER INPUT MODEL
# =========================================================

class UserPreferences(BaseModel):

    budget: int

    safety_priority: int
    student_priority: int
    family_priority: int
    nightlife_priority: int
    transport_priority: int
    job_priority: int

    purpose: str

# =========================================================
# CITY AI ENGINE
# =========================================================

def calculate_city_score(row, user):

    score = 0

    if row["avg_rent"] <= user.budget:
        score += 25
    else:
        score -= 10

    score += row["safety_score"] * user.safety_priority
    score += row["student_score"] * user.student_priority
    score += row["family_score"] * user.family_priority
    score += row["nightlife_score"] * user.nightlife_priority
    score += row["transport_score"] * user.transport_priority
    score += row["job_opportunities"] * user.job_priority

    return score

# =========================================================
# AREA AI ENGINE
# =========================================================

def calculate_area_score(row, user):

    score = 0

    if row["avg_rent"] <= user.budget:
        score += 20

    score += row["school_rating"] * 3
    score += row["transport_rating"] * user.transport_priority
    score += row["family_friendly"] * user.family_priority
    score += row["student_friendly"] * user.student_priority
    score += (10 - row["crime_rate"]) * 4

    return score

# =========================================================
# MAIN API ROUTE
# =========================================================

@app.get("/")
def home():

    return {
        "message": "HPIP AI Backend Running Successfully"
    }

@app.post("/recommend")

def recommend(user: UserPreferences):

    # =========================================
    # CITY RECOMMENDATIONS
    # =========================================

    cities_df["ai_score"] = cities_df.apply(
        lambda row: calculate_city_score(row, user),
        axis=1
    )

    recommended_cities = cities_df.sort_values(
        by="ai_score",
        ascending=False
    )

    best_city = recommended_cities.iloc[0]["city"]

    # =========================================
    # AREA RECOMMENDATIONS
    # =========================================

    city_areas = areas_df[
        areas_df["city"] == best_city
    ].copy()

    city_areas["area_score"] = city_areas.apply(
        lambda row: calculate_area_score(row, user),
        axis=1
    )

    recommended_areas = city_areas.sort_values(
        by="area_score",
        ascending=False
    )

    best_area = recommended_areas.iloc[0]["area"]

    # =========================================
    # SCHOOLS
    # =========================================

    schools = schools_df[
        (schools_df["city"] == best_city) &
        (schools_df["area"] == best_area)
    ]

    school_list = schools.to_dict(
        orient="records"
    )

    # =========================================
    # EXPENSES
    # =========================================

    expense = living_df[
        living_df["city"] == best_city
    ]

    monthly_cost = None

    if len(expense) > 0:

        monthly_cost = int(
            expense.iloc[0]["single_monthly_cost"]
        )

    # =========================================
    # FINAL RESPONSE
    # =========================================

    return {

        "recommended_city": best_city,

        "recommended_area": best_area,

        "monthly_cost": monthly_cost,

        "top_cities":
            recommended_cities.head(5).to_dict(
                orient="records"
            ),

        "top_areas":
            recommended_areas.head(5).to_dict(
                orient="records"
            ),

        "schools":
            school_list
    }