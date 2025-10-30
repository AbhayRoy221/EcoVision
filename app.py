from flask import Flask, send_from_directory, render_template_string, jsonify, request, render_template
from api.routes import api_blueprint
from flask_cors import CORS
from models.dynamic_insights import DynamicInsights
from dotenv import load_dotenv
load_dotenv() 
import os
import sqlite3
import hashlib

load_dotenv()

app = Flask(__name__)
CORS(app)

# Initialize insights service FIRST
insights_service = DynamicInsights()

# Register blueprint with API prefix
app.register_blueprint(api_blueprint, url_prefix='/api')

# ======== USER AUTHENTICATION ========
class UserManager:
    def __init__(self, db_path='users.db'):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, username, email, password):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            password_hash = self.hash_password(password)
            cursor.execute('''
                INSERT INTO users (username, email, password_hash)
                VALUES (?, ?, ?)
            ''', (username, email, password_hash))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False  # User already exists
        finally:
            conn.close()
    
    def verify_user(self, username, password):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT password_hash FROM users WHERE username = ?
        ''', (username,))
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0] == self.hash_password(password):
            return True
        return False
    
    def user_exists(self, username):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
        result = cursor.fetchone()
        conn.close()
        return result is not None

user_manager = UserManager()

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if user_manager.create_user(username, email, password):
            # Return HTML that automatically closes and redirects
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Signup Successful</title>
                <script>
                    // Send success message to parent window
                    window.opener.postMessage({{
                        type: 'LOGIN_SUCCESS',
                        username: '{username}'
                    }}, '*');
                    
                    // Close this window after a short delay
                    setTimeout(function() {{
                        window.close();
                    }}, 1000);
                </script>
            </head>
            <body>
                <div style="text-align: center; padding: 50px; font-family: Arial;">
                    <h2 style="color: #28a745;">✅ Account Created!</h2>
                    <p>Welcome to EcoVision, {username}!</p>
                    <p>Closing window...</p>
                </div>
            </body>
            </html>
            '''
        else:
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Signup Failed</title>
            </head>
            <body>
                <div style="text-align: center; padding: 50px; font-family: Arial;">
                    <h2 style="color: #dc3545;">❌ Signup Failed</h2>
                    <p>Username or email already exists</p>
                    <button onclick="window.history.back()">Try Again</button>
                </div>
            </body>
            </html>
            '''
    
    # Return signup form HTML (keep your existing form)
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sign Up - EcoVision</title>
        <style>
            body { font-family: Arial; max-width: 400px; margin: 100px auto; padding: 20px; background: linear-gradient(135deg, #f0f8f0, #e6f3e6); }
            .form-container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 15px; }
            input { width: 100%; padding: 12px; margin: 5px 0; border: 1px solid #ddd; border-radius: 5px; }
            button { background: #28a745; color: white; padding: 12px 20px; border: none; border-radius: 5px; cursor: pointer; width: 100%; font-size: 16px; }
            button:hover { background: #218838; }
            a { color: #28a745; text-decoration: none; }
        </style>
    </head>
    <body>
        <div class="form-container">
            <h2>🌿 EcoVision - Sign Up</h2>
            <form method="POST">
                <div class="form-group">
                    <input type="text" name="username" placeholder="Username" required>
                </div>
                <div class="form-group">
                    <input type="email" name="email" placeholder="Email" required>
                </div>
                <div class="form-group">
                    <input type="password" name="password" placeholder="Password" required>
                </div>
                <button type="submit">Create Account</button>
            </form>
            <p style="text-align: center; margin-top: 15px;">Already have an account? <a href="/login">Login here</a></p>
        </div>
    </body>
    </html>
    '''

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if user_manager.verify_user(username, password):
            # Return HTML that automatically closes and redirects
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Login Successful</title>
                <script>
                    // Send success message to parent window
                    window.opener.postMessage({{
                        type: 'LOGIN_SUCCESS',
                        username: '{username}'
                    }}, '*');
                    
                    // Close this window after a short delay
                    setTimeout(function() {{
                        window.close();
                    }}, 1000);
                </script>
            </head>
            <body>
                <div style="text-align: center; padding: 50px; font-family: Arial;">
                    <h2 style="color: #28a745;">✅ Login Successful!</h2>
                    <p>Welcome back, {username}!</p>
                    <p>Closing window...</p>
                </div>
            </body>
            </html>
            '''
        else:
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Login Failed</title>
            </head>
            <body>
                <div style="text-align: center; padding: 50px; font-family: Arial;">
                    <h2 style="color: #dc3545;">❌ Login Failed</h2>
                    <p>Invalid username or password</p>
                    <button onclick="window.history.back()">Try Again</button>
                </div>
            </body>
            </html>
            '''
    
    # Return login form HTML (keep your existing form)
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login - EcoVision</title>
        <style>
            body { font-family: Arial; max-width: 400px; margin: 100px auto; padding: 20px; background: linear-gradient(135deg, #f0f8f0, #e6f3e6); }
            .form-container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 15px; }
            input { width: 100%; padding: 12px; margin: 5px 0; border: 1px solid #ddd; border-radius: 5px; }
            button { background: #007bff; color: white; padding: 12px 20px; border: none; border-radius: 5px; cursor: pointer; width: 100%; font-size: 16px; }
            button:hover { background: #0056b3; }
            a { color: #007bff; text-decoration: none; }
        </style>
    </head>
    <body>
        <div class="form-container">
            <h2>🌿 EcoVision - Login</h2>
            <form method="POST">
                <div class="form-group">
                    <input type="text" name="username" placeholder="Username" required>
                </div>
                <div class="form-group">
                    <input type="password" name="password" placeholder="Password" required>
                </div>
                <button type="submit">Login</button>
            </form>
            <p style="text-align: center; margin-top: 15px;">Don't have an account? <a href="/signup">Sign up here</a></p>
        </div>
    </body>
    </html>
    '''

@app.route('/admin/users')
def admin_users():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email, created_at FROM users')
    users = cursor.fetchall()
    conn.close()
    
    users_html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>User Management - EcoVision</title>
        <style>
            body { font-family: Arial; margin: 20px; background: #f5f5f5; }
            .container { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            th { background: #28a745; color: white; }
            tr:hover { background: #f5f5f5; }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>👥 User Management - EcoVision</h2>
            <table border="1">
                <tr><th>ID</th><th>Username</th><th>Email</th><th>Created</th></tr>
    '''
    for user in users:
        users_html += f'<tr><td>{user[0]}</td><td>{user[1]}</td><td>{user[2]}</td><td>{user[3]}</td></tr>'
    users_html += '''
            </table>
            <p style="margin-top: 20px;"><a href="/">← Back to Main App</a></p>
        </div>
    </body>
    </html>
    '''
    
    return users_html

# ======== INSIGHTS ROUTES ========
@app.route('/insights-dashboard')
def insights_dashboard():
    """New route for insights dashboard"""
    return render_template('insights_dashboard.html')

@app.route('/api/insights-data')
def get_insights_data():
    """API endpoint for insights data"""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    
    print(f"📍 Coordinates: lat={lat}, lon={lon}")
    
    try:
        # Get the original data
        original_data = insights_service.get_insights_dashboard(lat, lon)
        print("📊 Original data structure received")
        
        # Transform data to match frontend expectations
        transformed_data = transform_insights_data(original_data)
        return jsonify(transformed_data)
        
    except Exception as e:
        print(f"❌ Service error: {e}")
        # Return properly structured fallback data
        return jsonify(create_fallback_data())

def transform_insights_data(original_data):
    """Transform the data structure to match frontend expectations"""
    
    charts = original_data.get('charts', {})
    
    # Extract trend data from charts
    aqi_trend = charts.get('aqi_trend', {}).get('data', [])
    temperature_trend = charts.get('temperature_trend', {}).get('data', [])
    rainfall_trend = charts.get('rainfall_trend', {}).get('data', [])
    energy_trend = charts.get('energy_trend', {}).get('data', [])
    
    # Calculate current values (average of trend or first/last value)
    current_temp = sum(temperature_trend) / len(temperature_trend) if temperature_trend else 25.6
    current_aqi = sum(aqi_trend) / len(aqi_trend) if aqi_trend else 53
    current_rainfall = sum(rainfall_trend) / len(rainfall_trend) if rainfall_trend else 0.7
    current_energy = sum(energy_trend) / len(energy_trend) if energy_trend else 202
    
    return {
        "temperature": {
            "current": round(current_temp, 1),
            "trend": [round(temp, 1) for temp in temperature_trend] or [24, 25, 26, 25, 24, 23, 22]
        },
        "aqi": {
            "current": round(current_aqi),
            "trend": aqi_trend or [50, 52, 53, 55, 54, 53, 52]
        },
        "rainfall": {
            "current": round(current_rainfall, 1),
            "trend": [round(rain, 1) for rain in rainfall_trend] or [0.5, 0.6, 0.7, 0.8, 0.7, 0.6, 0.5]
        },
        "energy": {
            "saved": round(current_energy, 1),
            "generation": [round(energy, 1) for energy in energy_trend] or [190, 195, 202, 198, 205, 200, 195]
        }
    }

def create_fallback_data():
    """Create fallback data with proper structure"""
    return {
        "temperature": {
            "current": 25.6,
            "trend": [24, 25, 26, 25, 24, 23, 22, 21, 22, 23, 24, 25]
        },
        "aqi": {
            "current": 53,
            "trend": [50, 52, 53, 55, 54, 53, 52, 51, 50, 49, 48, 47]
        },
        "rainfall": {
            "current": 0.7,
            "trend": [0.5, 0.6, 0.7, 0.8, 0.7, 0.6, 0.5, 0.4, 0.5, 0.6, 0.7, 0.6]
        },
        "energy": {
            "saved": 202,
            "generation": [190, 195, 202, 198, 205, 200, 195, 190, 195, 200, 205, 202]
        }
    }

@app.route('/dynamic-insights')
def dynamic_insights_page():
    """Dedicated page for dynamic insights dashboard"""
    # Read the HTML file directly from the main folder
    with open("insights_dashboard.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return render_template_string(html_content)

@app.route('/api/update-insights')
def update_insights():
    """Update insights data"""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    
    data = insights_service.get_insights_dashboard(lat, lon)
    return jsonify(data)


@app.route('/test-real-data')
def test_real_data():
    """Test real data integration"""
    lat, lon = 18.52, 73.85  # Pune coordinates
    
    try:
        data = insights_service.get_insights_dashboard(lat, lon)
        return jsonify({
            "status": "SUCCESS - REAL DATA",
            "data": data,
            "coordinates": f"Lat: {lat}, Lon: {lon}"
        })
    except Exception as e:
        return jsonify({
            "status": "ERROR",
            "error": str(e)
        })

# ======== EXISTING ROUTES ========
@app.route('/recommendations')
def recommendations_direct():
    with open("recommendations.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return render_template_string(html_content)

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

@app.route('/')
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return render_template_string(html_content)

@app.route('/api/eco-bot/chat', methods=['POST', 'GET'])
def eco_bot_direct():
    print("🎯 Direct EcoBot route called!")
    try:
        if request.method == 'GET':
            return jsonify({
                "message": "Direct EcoBot route is working!",
                "status": "active",
                "timestamp": "2025-10-18"
            })
        
        data = request.get_json() or {}
        user_message = data.get('message', 'Hello')
        
        return jsonify({
            "response": f"🌿 EcoBot: I received '{user_message}'. I can help with:\n• AQI explanations 🌫️\n• Rainfall measurements 💧\n• Temperature effects 🌡️\n• Flood risk assessment 🌊\n• Eco-friendly tips 🌳",
            "source": "EcoBot Assistant",
            "success": True
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/test-gemini')
def test_gemini():
    try:
        import requests
        import json
        
        gemini_key = os.getenv('GEMINI_API_KEY')
        if not gemini_key:
            return jsonify({"status": "error", "message": "No Gemini API key found"})
        
        # Test the working Gemini 2.0 models
        test_models = [
            ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent", "gemini-2.0-flash"),
            ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-001:generateContent", "gemini-2.0-flash-001"),
            ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite:generateContent", "gemini-2.0-flash-lite"),
            ("https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent", "gemini-flash-latest"),
        ]
        
        results = []
        for endpoint, model_name in test_models:
            url = f"{endpoint}?key={gemini_key}"
            data = {
                "contents": [{
                    "parts": [{"text": "Say 'Gemini 2.0 is working perfectly!' in an excited way."}]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 100,
                }
            }
            
            try:
                response = requests.post(url, headers={'Content-Type': 'application/json'}, data=json.dumps(data), timeout=10)
                if response.status_code == 200:
                    message = response.json()['candidates'][0]['content']['parts'][0]['text']
                    results.append({"model": model_name, "status": "working", "message": message})
                else:
                    error = response.json().get('error', {}).get('message', 'Unknown error')
                    results.append({"model": model_name, "status": "failed", "error": error})
            except Exception as e:
                results.append({"model": model_name, "status": "error", "error": str(e)})
        
        return jsonify({
            "status": "test_complete",
            "model_tests": results
        })
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    print("🚀 Starting Flask server...")
    print("📋 Available routes:")
    for rule in app.url_map.iter_rules():
        if 'static' not in str(rule):
            print(f"   {rule.methods} {rule}")
    app.run(debug=True)