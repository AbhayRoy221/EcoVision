from flask import Blueprint, jsonify, request, render_template_string
from flask_cors import CORS
from models.eco_bot import EcoBot  
from flask import current_app, url_for
from models.forecasting import get_forecast_with_actions
import os
from .services import (
    get_historical_data, 
    calculate_sandbox_impact, 
    get_future_prediction, 
    get_timelapse_data,
    run_flood_stress_test
)

api_blueprint = Blueprint('api', __name__)
CORS(api_blueprint)

@api_blueprint.route('/historical-weather', methods=['GET'])
def get_weather_data():
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    if not all([lat, lon]): 
        return jsonify({"error": "Please provide 'lat' and 'lon'."}), 400
    data = get_historical_data(lat, lon)
    if "error" in data: 
        return jsonify(data), 500
    return jsonify(data)

@api_blueprint.route('/sandbox/simulate', methods=['POST'])
def sandbox_simulation():
    interventions = request.get_json()
    if not interventions: 
        return jsonify({"error": "Invalid request."}), 400
    impact_data = calculate_sandbox_impact(interventions)
    return jsonify(impact_data)

@api_blueprint.route('/predict/rainfall/<int:year>', methods=['GET'])
def predict_rainfall(year):
    interventions = {"trees": request.args.get('trees', default=0, type=int)}
    prediction = get_future_prediction(year, interventions)
    if "error" in prediction: 
        return jsonify(prediction), 500
    return jsonify(prediction)

@api_blueprint.route('/stress-test/flood', methods=['POST'])
def flood_test():
    data = request.get_json()
    rainfall = data.get('rainfall_mm')
    if rainfall is None: 
        return jsonify({"error": "Please provide 'rainfall_mm'."}), 400
    result = run_flood_stress_test(float(rainfall))
    return jsonify(result)

@api_blueprint.route('/timelapse-data', methods=['GET'])
def timelapse_data():
    bbox = request.args.get('bbox')
    if not bbox:
        return jsonify({"error": "Missing 'bbox' parameter."}), 400
    data = get_timelapse_data(bbox)
    return jsonify(data)

@api_blueprint.route('/future-image', methods=['GET'])
def future_image():
    """Serve the AI-generated future image (if exists)."""
    image_path = os.path.join(current_app.static_folder, "future_image.jpeg")
    if not os.path.exists(image_path):
        return jsonify({"error": "Image not found"}), 404

    image_url = url_for("static_files", filename="future_image.jpeg", _external=True)
    return jsonify({"imageUrl": image_url})

@api_blueprint.route('/now-image', methods=['GET'])
def now_image():
    """Serve the current map/image snapshot."""
    image_path = os.path.join(current_app.static_folder, "now_image.png")
    if not os.path.exists(image_path):
        return jsonify({"error": "Image not found"}), 404

    image_url = url_for("static_files", filename="now_image.png", _external=True)
    return jsonify({"imageUrl": image_url})

@api_blueprint.route('/recommendations', methods=['GET'])
def recommendations_api():
    try:
        # Get location parameters
        lat = request.args.get('lat', type=float)
        lon = request.args.get('lon', type=float)
        
        print(f"📍 API Called with - lat: {lat}, lon: {lon}")
        
        forecast, actions = get_forecast_with_actions(lat=lat, lon=lon)
        
        from datetime import datetime
        forecast['last_updated'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        forecast['is_live_data'] = True
        
        # Check if data is from API or simulation
        if forecast.get('data_source', '').lower().find('api') != -1:
            data_source = "Real Weather API"
        else:
            data_source = "AI Simulation"
        
        return jsonify({
            "forecast": forecast,
            "recommendations": actions,
            "metadata": {
                "timestamp": forecast['last_updated'],
                "source": data_source,
                "is_live": forecast['is_live_data'],
                "location": f"Lat: {lat}, Lon: {lon}" if lat and lon else "Pune Region"
            }
        })
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({"error": "Unable to fetch data"}), 500

# FIXED: This route was incorrectly indented inside recommendations_api
@api_blueprint.route('/eco-bot/chat', methods=['POST', 'GET'])
def eco_bot_chat():
    print("🟢 EcoBot blueprint route called!")
    try:
        # Handle both GET (for testing) and POST requests
        if request.method == 'GET':
            return jsonify({
                "message": "EcoBot blueprint is running! Send a POST request with {'message': 'your question'}",
                "status": "active"
            })
        
        # Handle POST request
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        user_message = data.get('message', '')
        lat = data.get('lat')
        lon = data.get('lon')
        
        print(f"🤖 EcoBot received: {user_message}")
        
        # Convert lat/lon to float if they exist
        lat_float = float(lat) if lat else None
        lon_float = float(lon) if lon else None
        
        bot = EcoBot()
        response_data = bot.get_response(user_message, lat=lat_float, lon=lon_float)
        
        # Ensure we always return a valid response
        if not response_data or response_data == "undefined":
            response_data = "🌿 Hi! I'm EcoBot. I can help with climate questions about AQI, rainfall, temperature, and environmental tips. What would you like to know?"
        
        return jsonify({
            "response": response_data,
            "source": "EcoBot Assistant",
            "success": True
        })
        
    except Exception as e:
        print(f"❌ EcoBot error: {e}")
        return jsonify({
            "response": "🌿 Hi! I'm EcoBot. I can help you understand climate data. Try asking about AQI, rainfall, or temperature!",
            "source": "EcoBot",
            "success": False
        }), 500