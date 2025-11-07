from flask import Flask, send_from_directory, render_template_string, jsonify, request
from api.routes import api_blueprint
from flask_cors import CORS
from models.dynamic_insights import DynamicInsights
from flask_mail import Mail, Message
from dotenv import load_dotenv
import os
import sqlite3
import hashlib
import requests # Import requests for test_gemini
import json # Import json for test_gemini
import datetime # Import datetime to show in email

# Load .env file
load_dotenv() 

app = Flask(__name__)
CORS(app)

# --- Mail Configuration ---
# IMPORTANT: Ensure these are set in your .env file
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = ('EcoVision', os.getenv('MAIL_USERNAME'))

mail = Mail(app)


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
        # Add a new column for last_login if it doesn't exist (for older DBs)
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN last_login TIMESTAMP")
        except sqlite3.OperationalError:
            pass # Column already exists
            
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
        """
        FIXED: This function now returns (True, email) on success
        and (False, None) on failure.
        It also updates the 'last_login' time.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT password_hash, email FROM users WHERE username = ?
        ''', (username,))
        result = cursor.fetchone()
        
        if result:
            password_hash_from_db, email_from_db = result[0], result[1]
            if password_hash_from_db == self.hash_password(password):
                # On success, update last_login time
                try:
                    cursor.execute('''
                        UPDATE users SET last_login = ? WHERE username = ?
                    ''', (datetime.datetime.now(), username))
                    conn.commit()
                except Exception as e:
                    print(f"Error updating last_login: {e}")
                
                conn.close()
                # On success, return (True, email)
                return True, email_from_db
        
        # On failure (user not found or wrong password)
        conn.close()
        return False, None
    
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
            
            # --- START: NEW WELCOME EMAIL ---
            now = datetime.datetime.now()
            created_time = now.strftime("%A, %B %d, %Y at %I:%M %p")

            # This is the attractive HTML message for new signups
            html_message = f"""
            <html lang="en">
            <head>
                <meta charset="UTF-M">
                <style>
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                        margin: 0;
                        padding: 0;
                        background-color: #f8f9fa;
                    }}
                    .container {{
                        width: 90%;
                        max-width: 600px;
                        margin: 20px auto;
                        background-color: #ffffff;
                        border: 1px solid #dee2e6;
                        border-radius: 12px;
                        overflow: hidden;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
                    }}
                    .header {{
                        background-color: #28a745;
                        padding: 40px;
                        text-align: center;
                    }}
                    .header h1 {{
                        color: #ffffff;
                        margin: 0;
                        font-size: 28px;
                        font-weight: 600;
                    }}
                    .content {{
                        padding: 40px;
                        color: #343a40;
                        line-height: 1.6;
                        font-size: 16px;
                    }}
                    .content p {{
                        margin-bottom: 25px;
                    }}
                    .content .username {{
                        font-weight: 600;
                        color: #28a745;
                    }}
                    .details {{
                        background-color: #f1f3f5;
                        padding: 20px;
                        border-radius: 8px;
                        font-size: 14px;
                    }}
                    .details p {{
                        margin: 5px 0;
                        color: #495057;
                    }}
                    .footer {{
                        padding: 40px;
                        text-align: center;
                        font-size: 12px;
                        color: #adb5bd;
                    }}
                    .footer p {{
                        margin: 5px 0;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🌿 Welcome to EcoVision!</h1>
                    </div>
                    <div class="content">
                        <p>Hello <span class="username">{username}</span>,</p>
                        <p>Thank you for creating an account with EcoVision! We are thrilled to have you join our community dedicated to making a positive impact on the environment.</p>
                        
                        <div class="details">
                            <p><strong>Account Details:</strong></p>
                            <p><strong>Username:</strong> {username}</p>
                            <p><strong>Account Created:</strong> {created_time}</p>
                        </div>
                        
                        <p style="margin-top: 25px;">You can now log in to your account and explore all the features. We're excited to see you get started!</p>
                        <p>– The EcoVision Team</p>
                    </div>
                    <div class="footer">
                        <p>&copy; {now.year} EcoVision. All rights reserved.</p>
                        <p>You received this email because you just signed up for an account.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            # This is the plain-text version for email clients that don't support HTML
            text_message = f"""
            Hello {username},
            
            Thank you for creating an account with EcoVision! We are thrilled to have you join our community.
            
            Account Details:
            - Username: {username}
            - Account Created: {created_time}
            
            You can now log in to your account.
            
            – The EcoVision Team
            © {now.year} EcoVision. All rights reserved.
            """

            try:
                # Create the message. We provide BOTH html and body
                msg = Message(
                    subject="🌿 Welcome to EcoVision - Your Account is Ready!",
                    recipients=[email],
                    body=text_message,  # The plain-text fallback
                    html=html_message    # The beautiful HTML version
                )
                mail.send(msg)
                print(f"✅ Welcome Email sent to {email}")
            except Exception as e:
                print(f"❌ Failed to send Welcome email: {e}")
            
            # --- END: NEW WELCOME EMAIL ---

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
                    <p>A confirmation email has been sent to {email}.</p>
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
    
    # Return signup form HTML (GET request)
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sign Up - EcoVision</title>
        <style>
            body { font-family: Arial; max-width: 400px; margin: 100px auto; padding: 20px; background: linear-gradient(135deg, #f0f8f0, #e6f3e6); }
            .form-container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 15px; }
            input { width: 100%; padding: 12px; margin: 5px 0; border: 1px solid #ddd; border-radius: 5px; box-sizing: border-box; }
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

        # verify_user now returns (True, email) or (False, None)
        success, email = user_manager.verify_user(username, password)

        if success:
            
            # --- START: NEW HTML EMAIL ---
            # Get the current time and format it
            now = datetime.datetime.now()
            login_time = now.strftime("%A, %B %d, %Y at %I:%M %p")

            # This is the attractive HTML message
            html_message = f"""
            <html lang="en">
            <head>
                <meta charset="UTF-M">
                <style>
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                        margin: 0;
                        padding: 0;
                        background-color: #f8f9fa;
                    }}
                    .container {{
                        width: 90%;
                        max-width: 600px;
                        margin: 20px auto;
                        background-color: #ffffff;
                        border: 1px solid #dee2e6;
                        border-radius: 12px;
                        overflow: hidden;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
                    }}
                    .header {{
                        background-color: #28a745;
                        padding: 40px;
                        text-align: center;
                    }}
                    .header h1 {{
                        color: #ffffff;
                        margin: 0;
                        font-size: 28px;
                        font-weight: 600;
                    }}
                    .content {{
                        padding: 40px;
                        color: #343a40;
                        line-height: 1.6;
                        font-size: 16px;
                    }}
                    .content p {{
                        margin-bottom: 25px;
                    }}
                    .content .username {{
                        font-weight: 600;
                        color: #28a745;
                    }}
                    .details {{
                        background-color: #f1f3f5;
                        padding: 20px;
                        border-radius: 8px;
                        font-size: 14px;
                    }}
                    .details p {{
                        margin: 5px 0;
                        color: #495057;
                    }}
                    .footer {{
                        padding: 40px;
                        text-align: center;
                        font-size: 12px;
                        color: #adb5bd;
                    }}
                    .footer p {{
                        margin: 5px 0;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h1>🌿 Welcome Back to EcoVision!</h1>
                    </div>
                    <div class="content">
                        <p>Hello <span class="username">{username}</span>,</p>
                        <p>Thank you for logging in to your EcoVision account. We're excited to see you join our community in making a positive impact on the environment!</p>
                        
                        <div class="details">
                            <p><strong>Login Details:</strong></p>
                            <p><strong>Time:</strong> {login_time}</p>
                            <p><strong>IP Address:</strong> {request.remote_addr}</p>
                        </div>
                        
                        <p style="margin-top: 25px;">If this login was not you, please secure your account or contact us immediately.</p>
                        <p>– The EcoVision Team</p>
                    </div>
                    <div class="footer">
                        <p>&copy; {now.year} EcoVision. All rights reserved.</p>
                        <p>You received this email because you logged into your account.</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            # This is the plain-text version for email clients that don't support HTML
            text_message = f"""
            Hello {username},
            
            Thank you for logging in to your EcoVision account! We're glad to have you back.
            
            Login Details:
            - Time: {login_time}
            - IP Address: {request.remote_addr}
            
            If this login was not you, please secure your account immediately.
            
            – The EcoVision Team
            © {now.year} EcoVision. All rights reserved.
            """

            try:
                # Create the message. We provide BOTH html and body
                # The email client will choose which one to show.
                msg = Message(
                    subject="🌿 Thank You for Logging in to EcoVision!",
                    recipients=[email],
                    body=text_message,  # The plain-text fallback
                    html=html_message    # The beautiful HTML version
                )
                mail.send(msg)
                print(f"✅ HTML Email sent to {email}")
            except Exception as e:
                print(f"❌ Failed to send HTML email: {e}")
            
            # --- END: NEW HTML EMAIL ---

            # The rest of the function (success page) is the same
            return f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Login Successful</title>
                <script>
                    window.opener.postMessage({{
                        type: 'LOGIN_SUCCESS',
                        username: '{username}'
                    }}, '*');
                    setTimeout(function() {{
                        window.close();
                    }}, 1000);
                </script>
            </head>
            <body>
                <div style="text-align: center; padding: 50px; font-family: Arial;">
                    <h2 style="color: #28a745;">✅ Login Successful!</h2>
                    <p>Welcome back, {username}!</p>
                    <p>A thank-you email has been sent to {email}.</p>
                    <p>Closing window...</p>
                </div>
            </body>
            </html>
            '''
        else:
            # Invalid login page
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

    # Login form (GET request)
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login - EcoVision</title>
        <style>
            body { font-family: Arial; max-width: 400px; margin: 100px auto; padding: 20px; background: linear-gradient(135deg, #f0f8f0, #e6f3e6); }
            .form-container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 15px; }
            input { width: 100%; padding: 12px; margin: 5px 0; border: 1px solid #ddd; border-radius: 5px; box-sizing: border-box; }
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
    # Also select the last_login time
    cursor.execute('SELECT id, username, email, created_at, last_login FROM users')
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
                <tr><th>ID</th><th>Username</th><th>Email</th><th>Created</th><th>Last Login</th></tr>
    '''
    for user in users:
        # Handle None type for last_login if user has never logged in
        last_login_str = user[4] if user[4] else "Never"
        users_html += f'<tr><td>{user[0]}</td><td>{user[1]}</td><td>{user[2]}</td><td>{user[3]}</td><td>{last_login_str}</td></tr>'
    users_html += '''
            </table>
            <p style="margin-top: 20px;"><a href="/">← Back to Main App</a></p>
        </div>
    </body>
    </html>
    '''
    
    return users_html

# ======== INSIGHTS ROUTES ========
# (No changes to these routes, keeping them as they are)

@app.route('/api/insights-data')
def get_insights_data():
    """API endpoint for insights data"""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    
    print(f"📍 Coordinates: lat={lat}, lon={lon}")
    
    try:
        # Get the original data from the (placeholder) service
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
    try:
        with open("insights_dashboard.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        return render_template_string(html_content)
    except FileNotFoundError:
        return "Error: insights_dashboard.html not found.", 404

@app.route('/api/update-insights')
def update_insights():
    """Update insights data"""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    
    data = insights_service.get_insights_dashboard(lat, lon)
    return jsonify(data)


@app.route('/test-real-data')
def test_real_data():
    """Test real data integration (using the placeholder service)"""
    lat, lon = 18.52, 73.85  # Pune coordinates
    
    try:
        data = insights_service.get_insights_dashboard(lat, lon)
        return jsonify({
            "status": "SUCCESS - MOCK DATA (from placeholder service)",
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
    try:
        with open("recommendations.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        return render_template_string(html_content)
    except FileNotFoundError:
        return "Error: recommendations.html not found.", 404


@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

@app.route('/')
def home():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        return render_template_string(html_content)
    except FileNotFoundError:
        return "Error: index.html not found. This is the main page.", 404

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
    """
    FIXED: This route now tests a single, valid, modern Gemini model.
    Ensure GEMINI_API_KEY is in your .env file.
    """
    try:
        gemini_key = os.getenv('GEMINI_API_KEY')
        if not gemini_key:
            return jsonify({"status": "error", "message": "No GEMINI_API_KEY found in .env file"})
        
        # Use the correct, modern model
        model_name = "gemini-2.5-flash-preview-09-2025"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key}"
        
        data = {
            "contents": [{
                "parts": [{"text": "Say 'Gemini is working perfectly!' in an excited way."}]
            }],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 100,
            }
        }
        
        response = requests.post(url, headers={'Content-Type': 'application/json'}, data=json.dumps(data), timeout=10)
        
        if response.status_code == 200:
            message = response.json()['candidates'][0]['content']['parts'][0]['text']
            result = {"model": model_name, "status": "working", "message": message}
        else:
            error = response.json().get('error', {}).get('message', 'Unknown error')
            result = {"model": model_name, "status": "failed", "error": error, "response_code": response.status_code}
            
        return jsonify({
            "status": "test_complete",
            "model_test": result
        })
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    if not os.getenv('MAIL_USERNAME') or not os.getenv('MAIL_PASSWORD'):
        print("⚠️ WARNING: MAIL_USERNAME or MAIL_PASSWORD not set in .env file. Email sending will fail.")
    if not os.getenv('GEMINI_API_KEY'):
        print("⚠️ WARNING: GEMINI_API_KEY not set in .env file. /test-gemini route will fail.")
        
    print("🚀 Starting Flask server...")
    print("📋 Available routes:")
    for rule in app.url_map.iter_rules():
        if 'static' not in str(rule):
            print(f"   {str(rule.methods):<25} {rule}")
    app.run(debug=True)