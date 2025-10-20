# models/eco_bot.py
import os
import requests
import json

class EcoBot:
    def __init__(self):
        print("🤖 EcoBot initialized!")
        
        # Only use Gemini - no fallback
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        self.use_gemini = self.gemini_api_key and self.gemini_api_key.startswith('AIza')
        
        if self.use_gemini:
            print("🚀 EcoBot: Google Gemini 2.0 Enabled - Pure AI responses!")
        else:
            print("❌ EcoBot: No Gemini API key found")
            print("💡 Get free key: https://makersuite.google.com/app/apikey")
    
    def get_response(self, user_message, lat=None, lon=None):
        try:
            # Get current weather context
            weather_context = self.get_weather_context(lat, lon)
            
            # ALWAYS try Gemini first
            if self.use_gemini:
                print("🚀 Generating pure Gemini AI response...")
                return self.get_gemini_response(user_message, weather_context)
            else:
                # If no Gemini key, return simple message
                return "🌿 Hi! I'm EcoBot. Please add a Gemini API key to enable AI responses."
            
        except Exception as e:
            print(f"❌ EcoBot error: {e}")
            import traceback
            traceback.print_exc()
            return "🌿 I'm having technical difficulties. Please try again later."
    
    def get_gemini_response(self, user_message, weather_context):
        """Get AI-powered response from Google Gemini 2.0"""
        try:
            # Use the working Gemini 2.0 models from your available list
            endpoints = [
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent", "gemini-2.0-flash"),
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-001:generateContent", "gemini-2.0-flash-001"),
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite:generateContent", "gemini-2.0-flash-lite"),
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite-001:generateContent", "gemini-2.0-flash-lite-001"),
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent", "gemini-flash-latest"),
                ("https://generativelanguage.googleapis.com/v1beta/models/gemini-pro-latest:generateContent", "gemini-pro-latest"),
            ]
            
            prompt = f"""
            You are EcoBot, a friendly and expert climate AI assistant. 
            
            CURRENT WEATHER DATA:
            {weather_context}
            
            USER QUESTION: {user_message}
            
            Provide a helpful, engaging response that:
            - Uses the current weather data provided
            - Gives practical, actionable advice
            - Uses emojis to make it engaging
            - Is concise but informative (2-3 paragraphs)
            - Focuses on climate science and environmental insights
            
            Be conversational and helpful!
            """
            
            headers = {'Content-Type': 'application/json'}
            data = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "topK": 40,
                    "topP": 0.95,
                    "maxOutputTokens": 512,
                }
            }
            
            # Try each endpoint until one works
            for endpoint, model_name in endpoints:
                url = f"{endpoint}?key={self.gemini_api_key}"
                print(f"📡 Trying Gemini model: {model_name}")
                
                try:
                    response = requests.post(url, headers=headers, data=json.dumps(data), timeout=15)
                    response_data = response.json()
                    
                    if response.status_code == 200:
                        ai_response = response_data['candidates'][0]['content']['parts'][0]['text']
                        print(f"✅ Gemini response received from {model_name}!")
                        return f"{weather_context}{ai_response}"
                    else:
                        error_msg = response_data.get('error', {}).get('message', 'Unknown error')
                        print(f"❌ Model {model_name} failed: {error_msg}")
                        continue
                        
                except Exception as e:
                    print(f"❌ Model {model_name} error: {e}")
                    continue
            
            # If all endpoints fail
            return f"{weather_context}🌿 I cannot connect to Gemini AI right now. Please try again later."
                
        except Exception as e:
            print(f"❌ Gemini API overall error: {e}")
            return f"{weather_context}🌿 Technical error: {str(e)}"
    
    def get_weather_context(self, lat, lon):
        """Get weather data for context"""
        try:
            from models.forecasting import get_forecast_with_actions
            
            if lat and lon:
                forecast, _ = get_forecast_with_actions(lat=lat, lon=lon)
                
                context = f"📍 **Location:** {lat:.4f}, {lon:.4f}\n"
                context += f"🌦️ **Current Conditions:**\n"
                context += f"• 🌡️ Temperature: {forecast.get('tmax', 'N/A')}°C\n"
                context += f"• 💧 Rainfall: {forecast.get('rainfall', 'N/A')}mm\n"
                context += f"• 🌫️ AQI: {forecast.get('AQI', 'N/A')}\n"
                
                if forecast.get('humidity'):
                    context += f"• 💨 Humidity: {forecast['humidity']}%\n"
                if forecast.get('wind_speed'):
                    context += f"• 🌬️ Wind: {forecast['wind_speed']} m/s\n"
                if forecast.get('data_source'):
                    context += f"• 📡 Source: {forecast['data_source']}\n"
                
                return context + "\n"
            else:
                return "📍 **Location:** Pune Region\n🌦️ **Using regional climate data**\n\n"
                
        except Exception as e:
            print(f"Error getting weather context: {e}")
            return "📍 **Location:** Regional Data\n🌦️ **Weather data unavailable**\n\n"