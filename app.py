from flask import Flask, send_from_directory, render_template_string, jsonify, request
from api.routes import api_blueprint
from flask_cors import CORS
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
CORS(app)

# Register blueprint with API prefix
app.register_blueprint(api_blueprint, url_prefix='/api')

# Add a direct route for recommendations without API prefix
@app.route('/recommendations')
def recommendations_direct():
    with open("recommendations.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return render_template_string(html_content)

# This route allows the browser to access images saved in the 'static' folder
@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

@app.route('/')
def home():
    with open("index.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return render_template_string(html_content)

# Add direct EcoBot route as fallback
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

# Add OpenAI test route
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