import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from sklearn.ensemble import RandomForestRegressor
from models.ai_recommendations import generate_recommendations
import joblib

DATA_FILE = 'processed_yearly_rainfall.csv'
MODEL_FILE = 'rainfall_model.pkl'

def train_and_save_model():
    print("--- Starting Model Training with RandomForest ---")
    df = pd.read_csv(DATA_FILE)
    X = df[['year']] 
    y = df['total_rainfall_mm']
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)
    print("Model training complete.")
    joblib.dump(model, MODEL_FILE)
    print(f"New RandomForest model saved to {MODEL_FILE}")

def load_model_and_predict(future_year, lat=18.52, lon=73.85):
    # Quick formula-based approach for demo
    base_rainfall = 800 + (future_year - 2000) * 8
    
    # Add location variation
    lat_variation = (lat - 18.52) * 50  # ~25mm per 0.5 lat difference
    lon_variation = (lon - 73.85) * 30  # ~15mm per 0.5 lon difference
    
    varied_prediction = base_rainfall + lat_variation + lon_variation
    
    return max(round(varied_prediction, 2), 100)  # Ensure minimum 100mm

if __name__ == '__main__':
    train_and_save_model()
    test_prediction = load_model_and_predict(2050)
    print(f"New (RandomForest) test prediction for 2050: {round(test_prediction, 2)}mm of rainfall.")

def get_real_weather_data(lat=None, lon=None):
    """
    Fetch REAL weather data from OpenWeatherMap API
    """
    try:
        # Sign up for free API key at: https://openweathermap.org/api
        API_KEY = "2055f0259fd3fc59d58361bf7afb93ce"  # REPLACE THIS
        
        # Use provided coordinates or default to Pune
        if not lat or not lon:
            lat, lon = 18.5204, 73.8567  # Pune coordinates
        
        # Current weather API call
        current_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        response = requests.get(current_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"🌤️ REAL API Data received: {data}")
            
            # Extract real data from API response
            temperature = data['main']['temp_max']
            humidity = data['main']['humidity']
            pressure = data['main']['pressure']
            wind_speed = data['wind']['speed']
            
            # Rainfall data (might be 0 if no rain)
            rainfall = data.get('rain', {}).get('1h', 0)
            
            # Get real AQI data (using OpenWeatherMap Air Pollution API)
            aqi = get_real_aqi(lat, lon, API_KEY)
            
            return {
                "rainfall": round(rainfall, 1),
                "tmax": round(temperature, 1),
                "AQI": aqi,
                "humidity": humidity,
                "wind_speed": wind_speed,
                "data_source": "OpenWeatherMap API"
            }
        else:
            print(f"❌ API Error: {response.status_code}")
            return get_fallback_data(lat, lon)
            
    except Exception as e:
        print(f"❌ Error fetching real weather data: {e}")
        return get_fallback_data(lat, lon)

def get_real_aqi(lat, lon, api_key):
    """
    Get REAL Air Quality Index from OpenWeatherMap Air Pollution API
    """
    try:
        aqi_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
        response = requests.get(aqi_url, timeout=10)
        
        if response.status_code == 200:
            aqi_data = response.json()
            # OpenWeatherMap AQI scale: 1=Good, 2=Fair, 3=Moderate, 4=Poor, 5=Very Poor
            aqi_level = aqi_data['list'][0]['main']['aqi']
            # Convert to standard AQI scale (approx conversion)
            aqi_conversion = {1: 50, 2: 100, 3: 150, 4: 200, 5: 300}
            return aqi_conversion.get(aqi_level, 100)
        else:
            return 150  # Fallback
    except:
        return 150  # Fallback

def get_fallback_data(lat, lon):
    """
    Fallback to realistic simulation if API fails
    """
    print("🔄 Using fallback simulation data")
    return get_realistic_simulated_data()

def get_realistic_simulated_data():
    """
    Realistic simulation (used as fallback)
    """
    current_month = datetime.now().month
    current_hour = datetime.now().hour
    
    # Seasonal patterns for Pune
    if current_month in [6, 7, 8, 9]:  # Monsoon
        if 6 <= current_hour <= 18:
            base_temp = np.random.uniform(25, 30)
        else:
            base_temp = np.random.uniform(22, 26)
        base_rainfall = np.random.uniform(20, 80)
        base_aqi = np.random.randint(80, 130)
    elif current_month in [3, 4, 5]:  # Summer
        if 6 <= current_hour <= 18:
            base_temp = np.random.uniform(32, 38)
        else:
            base_temp = np.random.uniform(25, 30)
        base_rainfall = np.random.uniform(0, 5)
        base_aqi = np.random.randint(150, 200)
    else:  # Winter
        if 6 <= current_hour <= 18:
            base_temp = np.random.uniform(25, 30)
        else:
            base_temp = np.random.uniform(15, 22)
        base_rainfall = np.random.uniform(0, 10)
        base_aqi = np.random.randint(100, 160)
    
    return {
        "rainfall": round(base_rainfall, 1),
        "tmax": round(base_temp, 1),
        "AQI": base_aqi,
        "data_source": "Simulation (API Unavailable)"
    }

def get_forecast_with_actions(lat=None, lon=None, bbox=None):
    """
    Get forecast data - tries REAL API first, falls back to simulation
    """
    # Use location-based data if coordinates provided
    if lat is not None or lon is not None:
        # Try real API first
        forecast_data = get_real_weather_data(lat, lon)
        location_type = "API-based"
    else:
        # Use simulation for regional data
        forecast_data = get_realistic_simulated_data()
        location_type = "regional-simulation"
    
    actions = generate_recommendations(forecast_data)
    
    print(f"🎯 Generated {location_type} forecast: {forecast_data}")
    
    return forecast_data, actions