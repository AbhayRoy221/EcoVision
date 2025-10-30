import xarray as xr
import pandas as pd
import requests
import os
from models.forecasting import load_model_and_predict
from config import TOMTOM_API_KEY, HF_API_KEY
import numpy as np

# --- File Paths ---
RAINFALL_FILE = 'data_download/rainfall_2000_2024.nc'
TEMPERATURE_FILE = 'data_download/temperature_max_2000_2024.nc'
AQI_FILE = 'data_download/PNQ_AQI.csv'


def generate_future_image(prompt):
    API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0"
    headers = {
        "Authorization": f"Bearer {HF_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {"inputs": prompt, "options": {"wait_for_model": True}}

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        if response.status_code == 200:
            output_path = "static/future_image.jpeg"
            with open(output_path, "wb") as f:
                f.write(response.content)
            print("✅ AI image saved at", output_path)
            return "/static/future_image.jpeg"  # important: use slash prefix
        else:
            print(f"AI Error ({response.status_code}): {response.text}")
            return "/static/placeholder.png"
    except Exception as e:
        print(f"Request failed: {e}")
        return "/static/placeholder.png"



# In api/services.py

def get_timelapse_data(bbox, interventions=None):
    """
    Generates images for current map, future without interventions (A),
    and future with interventions (B).
    bbox: "minLon,minLat,maxLon,maxLat"
    """
    try:
        if not os.path.exists('static'):
            os.makedirs('static')

        minLon, minLat, maxLon, maxLat = map(float, bbox.split(','))
        centerLat = (minLat + maxLat) / 2
        centerLon = (minLon + maxLon) / 2

        # --- Current Image (TomTom) ---
        now_image_url = (
            f"https://api.tomtom.com/map/1/staticimage"
            f"?key={TOMTOM_API_KEY}"
            f"&zoom=15"
            f"&center={centerLon},{centerLat}"
            f"&width=800&height=600"
            f"&layer=basic"
            f"&style=main"
            f"&view=Unified"
            f"&format=png"
        )
        response = requests.get(now_image_url)
        now_image_path = "/static/now_image.png"
        if response.status_code == 200:
            with open(now_image_path.lstrip('/'), "wb") as f:
                f.write(response.content)
        else:
            print("Error fetching current map:", response.status_code)
            now_image_path = "/static/placeholder.png"

        # --- Future Scenarios ---
        prompt_a = "A satellite photo of the same area in 2035 with urban growth and more concrete surfaces, fewer green areas."
        prompt_b = "A satellite photo of the same area in 2035 transformed into a futuristic sustainable city with dense greenery, solar roofs, and clean air."

        # Scenario A — No interventions
        scenario_a_path = generate_future_image(prompt_a) or "/static/placeholder.png"

        # Scenario B — With interventions
        scenario_b_path = generate_future_image(prompt_b) or "/static/placeholder.png"

        return [
            {"label": "Now", "imageUrl": now_image_path},
            {"label": "Scenario A – No Change", "imageUrl": scenario_a_path},
            {"label": "Scenario B – With Interventions", "imageUrl": scenario_b_path}
        ]

    except Exception as e:
        print(f"Error generating timelapse: {e}")
        return [
            {"label": "Now", "imageUrl": "/static/placeholder.png"},
            {"label": "Scenario A", "imageUrl": "/static/placeholder.png"},
            {"label": "Scenario B", "imageUrl": "/static/placeholder.png"}
        ]



def get_historical_data(lat, lon):
    try:
        rain_ds = xr.open_dataset(RAINFALL_FILE)
        rain_timeseries = rain_ds['rain'].sel(lat=lat, lon=lon, method='nearest')
        df_rain = rain_timeseries.to_dataframe(name='rain').reset_index()
        df_rain['time'] = df_rain['time'].dt.strftime('%Y-%m-%d')

        temp_ds = xr.open_dataset(TEMPERATURE_FILE)
        temp_timeseries = temp_ds['tmax'].sel(lat=lat, lon=lon, method='nearest')
        latest_temp = temp_timeseries.isel(time=-1).values

        aqi_df = pd.read_csv(AQI_FILE)
        latest_aqi = aqi_df['AQI'].iloc[-1] if not aqi_df.empty else 'N/A'

        return {
            "coordinates": {"requested_lat": lat, "requested_lon": lon, "found_lat": float(rain_timeseries.lat.values), "found_lon": float(rain_timeseries.lon.values)},
            "latest_temperature_celsius": round(float(latest_temp), 2),
            "latest_aqi": int(latest_aqi),
            "historical_rainfall": df_rain.to_dict(orient='records')
        }
    except Exception as e:
        print(f"Error processing data: {e}")
        return {"error": "Could not process data files."}

def calculate_sandbox_impact(interventions):
    num_trees = interventions.get("add_trees", 0)
    solar_sqm = interventions.get("add_solar_sqm", 0)
    
    co2_reduced_by_trees = num_trees * 22
    co2_reduced_by_solar = solar_sqm * 230
    total_co2_reduction_kg = co2_reduced_by_trees + co2_reduced_by_solar
    energy_savings_kwh = solar_sqm * 200

    return {
        "inputs": {"trees_added": num_trees, "solar_panel_sqm": solar_sqm},
        "impact": {
            "total_co2_reduction_kg_per_year": round(total_co2_reduction_kg, 2),
            "equivalent_cars_off_road": round(total_co2_reduction_kg / 4600, 2),
            "energy_savings_kwh_per_year": round(energy_savings_kwh, 2)
        }
    }

def get_future_prediction(year, interventions):
    try:
        # Get location from interventions
        lat = interventions.get("lat", 18.52)
        lon = interventions.get("lon", 73.85)
        trees = interventions.get("trees", 0)
        
        # FIXED: Now using location data
        baseline_prediction = load_model_and_predict(year, lat, lon)
        
        # Calculate tree impact
        reduction_factor = (trees / 1000) * 0.05
        intervention_prediction = baseline_prediction * (1 - reduction_factor)
        
        return {
            "requested_year": year,
            "baseline_prediction_mm": round(baseline_prediction, 2),
            "intervention_prediction_mm": round(intervention_prediction, 2),
            "location_used": f"Lat: {lat}, Lon: {lon}"
        }
    except Exception as e:
        print(f"Error making prediction: {e}")
        return {"error": "Could not generate prediction."}

def run_flood_stress_test(rainfall_mm):
    risk_level, impact, color_code = "Low", "Normal runoff.", "#5cb85c"
    if 50 <= rainfall_mm < 100: risk_level, impact, color_code = "Medium", "Minor waterlogging.", "#f0ad4e"
    elif 100 <= rainfall_mm < 200: risk_level, impact, color_code = "High", "Significant flooding.", "#d9534f"
    elif rainfall_mm >= 200: risk_level, impact, color_code = "Severe", "Widespread, severe flooding.", "#800080"
    return {"simulation_type": "Flood Stress Test", "input_daily_rainfall_mm": rainfall_mm, "risk_level": risk_level, "impact_description": impact, "map_color_code": color_code}


def generate_recommendations(prediction_data):
    """
    Generate AI-driven action recommendations based on current model outputs.
    prediction_data: dict containing keys like 'rainfall', 'temperature', 'aqi', 'trees', 'solar_panels'
    """

    recs = []

    rainfall = prediction_data.get("rainfall", 0)
    temp = prediction_data.get("temperature", 0)
    aqi = prediction_data.get("aqi", 0)
    trees = prediction_data.get("trees", 0)
    solar = prediction_data.get("solar_panels", 0)

    # 1️⃣ Flood control suggestions
    if rainfall > 300:
        recs.append("High rainfall detected — plant more trees in low-lying areas to absorb excess water.")
    elif rainfall < 100:
        recs.append("Rainfall is low — consider installing rainwater harvesting systems.")

    # 2️⃣ Heat management
    if temp > 35:
        recs.append("Temperature is high — increasing tree cover by 10% can reduce heat islands by 3°C.")

    # 3️⃣ Air quality improvement
    if aqi > 100:
        recs.append("Poor air quality — add green buffers near roads or use more solar power sources.")
    else:
        recs.append("Air quality is acceptable — maintain greenery and sustainable transport.")

    # 4️⃣ Solar energy utilization
    if solar < 200:
        recs.append("Solar panel count is low — expand solar capacity for cleaner energy.")
    else:
        recs.append("Solar infrastructure looks strong — consider community solar programs.")

    # 5️⃣ Eco summary (optional metric)
    eco_score = int(np.clip((trees/500)*100 - (aqi/10), 0, 100))
    recs.append(f"Estimated Eco Score: {eco_score}/100")

    return {"recommendations": recs, "eco_score": eco_score}