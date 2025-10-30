from flask import Blueprint, jsonify, request, render_template_string, session
from flask_cors import CORS
from models.eco_bot import EcoBot  
from flask import current_app, url_for
from models.user import User, db
from models.notification_service import notification_service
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
    # Get ALL required parameters
    trees = request.args.get('trees', default=0, type=int)
    lat = request.args.get('lat', default=18.52, type=float)
    lon = request.args.get('lon', default=73.85, type=float)
    
    interventions = {"trees": trees, "lat": lat, "lon": lon}
    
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

    image_url = url_for("static", filename="future_image.jpeg", _external=True)
    return jsonify({"imageUrl": image_url})

@api_blueprint.route('/now-image', methods=['GET'])
def now_image():
    """Serve the current map/image snapshot."""
    image_path = os.path.join(current_app.static_folder, "now_image.png")
    if not os.path.exists(image_path):
        return jsonify({"error": "Image not found"}), 404

    image_url = url_for("static", filename="now_image.png", _external=True)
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

# FIXED: User authentication routes
@api_blueprint.route('/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        # Check if user already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return jsonify({'error': 'Username already exists'}), 400
            
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            return jsonify({'error': 'Email already registered'}), 400
        
        # Create new user
        new_user = User(
            username=username,
            email=email,
            password_hash=password  # In production, hash this!
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        # Set session
        session['user_id'] = new_user.id
        
        return jsonify({
            'message': 'User created successfully',
            'user': {
                'id': new_user.id,
                'username': new_user.username,
                'email': new_user.email
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_blueprint.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        # Find user
        user = User.query.filter_by(username=username).first()
        if not user or user.password_hash != password:  # In production, use proper hashing!
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Set session
        session['user_id'] = user.id
        
        return jsonify({
            'message': 'Login successful',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_blueprint.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Logout successful'})

@api_blueprint.route('/admin/users')
def admin_users():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    users = User.query.all()
    users_data = [{
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'created_at': user.created_at
    } for user in users]
    
    return jsonify({'users': users_data})

# FIXED: Notification routes - CORRECT ENDPOINT PATHS
@api_blueprint.route('/user/locations', methods=['GET', 'POST'])
def manage_user_locations():
    """Get or add user's monitored locations"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    if request.method == 'GET':
        return jsonify({
            'locations': user.get_monitored_locations()
        })
    
    elif request.method == 'POST':
        data = request.json
        user.add_monitored_location(
            lat=data['lat'],
            lon=data['lon'],
            location_name=data.get('name', 'Selected Area'),
            bbox=data.get('bbox')
        )
        db.session.commit()
        
        return jsonify({
            'message': 'Location added for monitoring',
            'locations': user.get_monitored_locations()
        })

@api_blueprint.route('/user/notifications/preferences', methods=['GET', 'PUT'])
def manage_notification_preferences():
    """Get or update user notification preferences"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    if request.method == 'GET':
        return jsonify({
            'preferences': user.get_notification_preferences()
        })
    
    elif request.method == 'PUT':
        data = request.json
        current_prefs = user.get_notification_preferences()
        updated_prefs = {**current_prefs, **data}
        user.set_notification_preferences(updated_prefs)
        db.session.commit()
        
        return jsonify({
            'message': 'Preferences updated',
            'preferences': updated_prefs
        })

# Background alert checking endpoint
@api_blueprint.route('/admin/check-alerts', methods=['POST'])
def check_alerts():
    """Admin endpoint to trigger alert checks"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    # In production, this would be called by a scheduler
    notification_service.check_and_send_alerts()
    return jsonify({'message': 'Alert check completed'})