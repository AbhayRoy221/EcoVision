# models/notification_service.py - UPDATED VERSION WITH REAL EMAIL CAPABILITY
import threading
from flask import current_app
from datetime import datetime
import requests
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class NotificationService:
    def __init__(self):
        self.app = None
        self.aqi_thresholds = {
            'good': 50,
            'moderate': 100,      # Alert level 1
            'unhealthy_sensitive': 150,  # Alert level 2
            'unhealthy': 200,     # Alert level 3
            'hazardous': 300      # Alert level 4
        }
    
    def init_app(self, app):
        self.app = app
    
    def get_real_aqi_data(self, lat, lon):
        """Get real AQI data from your environmental APIs"""
        try:
            # Use your existing recommendation API to get real AQI
            with current_app.app_context():
                from models.forecasting import get_forecast_with_actions
                forecast, _ = get_forecast_with_actions(lat=lat, lon=lon)
                return forecast.get('AQI', 50)  # Default to 50 if not available
        except:
            # Fallback: Use OpenWeatherMap or other real API
            try:
                # Example with OpenWeatherMap (you'd need an API key)
                # response = requests.get(f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid=YOUR_API_KEY")
                # return response.json()['list'][0]['main']['aqi'] * 20  # Convert to US AQI scale
                return 65  # Fallback demo value
            except:
                return 65  # Final fallback
    
    def check_aqi_and_alert(self, user_email, lat, lon, location_name):
        """Check real AQI and send alert if above threshold"""
        real_aqi = self.get_real_aqi_data(lat, lon)
        
        print(f"🔍 Checking AQI for {location_name}: {real_aqi}")
        
        # Determine alert level based on real AQI
        if real_aqi >= self.aqi_thresholds['hazardous']:
            self.send_aqi_alert(user_email, lat, lon, location_name, real_aqi, 'Hazardous', 'emergency')
        elif real_aqi >= self.aqi_thresholds['unhealthy']:
            self.send_aqi_alert(user_email, lat, lon, location_name, real_aqi, 'Unhealthy', 'high')
        elif real_aqi >= self.aqi_thresholds['unhealthy_sensitive']:
            self.send_aqi_alert(user_email, lat, lon, location_name, real_aqi, 'Unhealthy for Sensitive Groups', 'medium')
        elif real_aqi >= self.aqi_thresholds['moderate']:
            self.send_aqi_alert(user_email, lat, lon, location_name, real_aqi, 'Moderate', 'low')
        
        return real_aqi
    
    def send_aqi_alert(self, user_email, lat, lon, location_name, aqi_value, level, severity):
        """Send real AQI alert email"""
        
        # Determine recommendations based on AQI level
        if severity == 'emergency':
            actions = [
                "Avoid all outdoor activities",
                "Keep windows and doors closed",
                "Use air purifiers on high",
                "Wear N95 mask if going outside is necessary",
                "Consider relocating if symptoms worsen"
            ]
        elif severity == 'high':
            actions = [
                "Avoid prolonged outdoor exertion",
                "Keep windows closed",
                "Use air purifiers",
                "Sensitive groups should stay indoors",
                "Wear mask if outside for long"
            ]
        elif severity == 'medium':
            actions = [
                "Sensitive groups should reduce outdoor activities",
                "Keep windows closed during peak hours",
                "Consider using air purifier",
                "Take breaks if doing outdoor activities"
            ]
        else:  # low
            actions = [
                "Air quality is acceptable",
                "Unusually sensitive people should consider reducing outdoor activity",
                "Generally good conditions for outdoor activities"
            ]
        
        alert_data = {
            'alert_type': 'Air Quality Alert',
            'severity': severity,
            'level': level,
            'aqi_value': aqi_value,
            'message': f'Air Quality Index has reached {aqi_value} ({level}) in your monitored area at {location_name}.',
            'lat': lat,
            'lon': lon,
            'location_name': location_name,
            'actions': actions,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Send the actual email
        self.send_email_async(user_email, 
                            f"🌍 EcoVision Alert: AQI {aqi_value} - {level}", 
                            self.create_aqi_alert_html(alert_data))
        
        print(f"🚨 AQI ALERT SENT: {location_name} - AQI {aqi_value} ({level})")
    
    def create_aqi_alert_html(self, alert_data):
        """Create HTML email for AQI alert"""
        return f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 10px; overflow: hidden;">
            <div style="background: linear-gradient(135deg, #ff6b6b, #ff8e8e); color: white; padding: 25px; text-align: center;">
                <h1 style="margin: 0; font-size: 24px;">🌫️ Air Quality Alert</h1>
                <p style="margin: 10px 0 0 0; opacity: 0.9;">EcoVision Environmental Monitoring</p>
            </div>
            
            <div style="padding: 25px;">
                <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 20px; margin-bottom: 20px; border-radius: 5px;">
                    <h2 style="color: #856404; margin-top: 0; font-size: 20px;">{alert_data['level']} Air Quality</h2>
                    <div style="display: flex; align-items: center; gap: 15px; margin: 15px 0;">
                        <div style="font-size: 32px; font-weight: bold; color: #dc3545;">AQI {alert_data['aqi_value']}</div>
                        <div style="padding: 8px 15px; background: #dc3545; color: white; border-radius: 20px; font-weight: bold;">
                            {alert_data['severity'].upper()} LEVEL
                        </div>
                    </div>
                    <p style="margin: 0; color: #856404; font-size: 16px;">{alert_data['message']}</p>
                </div>
                
                <div style="background: #e3f2fd; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
                    <h3 style="margin-top: 0; color: #1976d2;">📍 Monitored Location</h3>
                    <p style="margin: 8px 0;"><strong>Area:</strong> {alert_data['location_name']}</p>
                    <p style="margin: 8px 0;"><strong>Coordinates:</strong> {alert_data['lat']:.4f}, {alert_data['lon']:.4f}</p>
                    <p style="margin: 8px 0;"><strong>Time Detected:</strong> {alert_data['timestamp']}</p>
                </div>
                
                <div style="background: #d4edda; padding: 20px; border-radius: 8px;">
                    <h3 style="margin-top: 0; color: #155724;">🛡️ Recommended Actions</h3>
                    <ul style="margin: 15px 0; padding-left: 20px;">
                        {''.join([f'<li style="margin-bottom: 8px; font-size: 14px;">{action}</li>' for action in alert_data['actions']])}
                    </ul>
                </div>
            </div>
            
            <div style="background: #f8f9fa; padding: 20px; text-align: center; color: #6c757d; border-top: 1px solid #e9ecef;">
                <p style="margin: 0 0 10px 0;">You received this alert because you're monitoring this location in EcoVision</p>
                <p style="margin: 0;">
                    <a href="http://localhost:5000" style="color: #28a745; text-decoration: none; font-weight: bold;">Manage Your Alert Preferences</a>
                </p>
            </div>
        </div>
        """

    def send_email_async(self, recipient_email, subject, message):
        """Send REAL email using SMTP"""
        try:
            # Uncomment and configure these with real email credentials
            email_config = {
                'smtp_server': 'smtp.gmail.com',
                'smtp_port': 587,
                'sender_email': 'ecovision07@gmail.com',  # Your real Gmail
                'sender_password': 'setu xssq ildj wskd'        # Gmail App Password
            }
            
            print(f"📧 SENDING REAL EMAIL TO: {recipient_email}")
            print(f"📧 SUBJECT: {subject}")
            
            # Uncomment this to send real emails:
            thread = threading.Thread(
                target=self._send_real_email, 
                args=(recipient_email, subject, message, email_config)
            )
            thread.start()
            
            # For now, just log it
            return True
            
        except Exception as e:
            print(f"❌ Email error: {e}")
            return False

    def _send_real_email(self, recipient_email, subject, message, email_config):
        """Actual email sending implementation"""
        try:
            msg = MIMEMultipart()
            msg['From'] = email_config['sender_email']
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(message, 'html'))
            
            server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
            server.starttls()
            server.login(email_config['sender_email'], email_config['sender_password'])
            server.send_message(msg)
            server.quit()
            
            print(f"✅ REAL EMAIL SENT TO: {recipient_email}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to send email: {e}")
            return False
    
def monitor_all_locations(self):
    """
    Monitor predefined locations for AQI alerts
    Returns number of alerts triggered
    """
    try:
        print("🌫️ Starting AQI monitoring for all locations...")
        
        # Define some test locations (in production, these would come from user preferences)
        test_locations = [
            {'lat': 18.5204, 'lon': 73.8567, 'name': 'Pune, India'},
            {'lat': 19.0760, 'lon': 72.8777, 'name': 'Mumbai, India'}
        ]
        
        alerts_triggered = 0
        
        for location in test_locations:
            # Get simulated AQI data (in production, use real API)
            simulated_aqi = self.get_real_aqi_data(location['lat'], location['lon'])
            
            # Check if alert should be sent
            if simulated_aqi >= self.aqi_thresholds['moderate']:
                print(f"🚨 AQI Alert for {location['name']}: {simulated_aqi}")
                
                # Send alert email
                self.send_aqi_alert(
                    'crowd9476@gmail.com',  # Your test email
                    location['lat'],
                    location['lon'],
                    location['name'],
                    simulated_aqi,
                    self.get_aqi_level(simulated_aqi),
                    self.get_aqi_severity(simulated_aqi)
                )
                alerts_triggered += 1
            else:
                print(f"✅ {location['name']}: AQI {simulated_aqi} (Safe)")
        
        print(f"📊 Monitoring complete: {alerts_triggered} alerts triggered")
        return alerts_triggered
        
    except Exception as e:
        print(f"❌ Monitoring error: {e}")
        return 0
    
def get_demo_users(self):
    """Fallback demo users if database not available"""
    return [
        type('DemoUser', (), {
            'email': 'user@example.com',
            'username': 'demo_user',
            'get_monitored_locations': lambda: [
                {'lat': 18.5204, 'lon': 73.8567, 'name': 'Pune City Center'},
                {'lat': 18.4088, 'lon': 76.5604, 'name': 'Sample Location 2'}
            ]
        })()
    ]

def get_aqi_level(self, aqi):
    """Convert AQI value to level name"""
    if aqi >= self.aqi_thresholds['hazardous']:
        return 'Hazardous'
    elif aqi >= self.aqi_thresholds['unhealthy']:
        return 'Unhealthy'
    elif aqi >= self.aqi_thresholds['unhealthy_sensitive']:
        return 'Unhealthy for Sensitive Groups'
    elif aqi >= self.aqi_thresholds['moderate']:
        return 'Moderate'
    else:
        return 'Good'

def get_aqi_severity(self, aqi):
    """Convert AQI value to severity"""
    if aqi >= self.aqi_thresholds['hazardous']:
        return 'emergency'
    elif aqi >= self.aqi_thresholds['unhealthy']:
        return 'high'
    elif aqi >= self.aqi_thresholds['unhealthy_sensitive']:
        return 'medium'
    elif aqi >= self.aqi_thresholds['moderate']:
        return 'low'
    else:
        return 'none'

# Global instance
notification_service = NotificationService()