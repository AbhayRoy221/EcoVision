# models/real_time_data.py
import requests
import json
from datetime import datetime, timedelta
import random

class RealTimeDataService:
    def __init__(self):
        self.weather_url = "https://api.open-meteo.com/v1/forecast"
        self.aqi_url = "https://api.waqi.info/feed/geo:"
        self.aqi_token = "demo"  # Free token
    
    def get_dashboard_data(self, lat=18.52, lon=73.85):
        """Get real-time data for dashboard - separate from existing APIs"""
        try:
            # Get real weather data
            weather_data = self._fetch_weather_data(lat, lon)
            
            # Get real AQI data
            aqi_data = self._fetch_aqi_data(lat, lon)
            
            # Process for dashboard
            return self._process_dashboard_data(weather_data, aqi_data, lat, lon)
            
        except Exception as e:
            print(f"Real-time data error: {e}")
            return self._get_simulated_data(lat, lon)
    
    def _fetch_weather_data(self, lat, lon):
        """Fetch real weather data from Open-Meteo"""
        params = {
            'latitude': lat,
            'longitude': lon,
            'current': 'temperature_2m,relative_humidity_2m,precipitation,rain',
            'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum',
            'timezone': 'auto',
            'past_days': 7
        }
        response = requests.get(self.weather_url, params=params, timeout=10)
        return response.json()
    
    def _fetch_aqi_data(self, lat, lon):
        """Fetch real AQI data"""
        try:
            url = f"{self.aqi_url}{lat};{lon}/?token={self.aqi_token}"
            response = requests.get(url, timeout=10)
            return response.json()
        except:
            return {"data": {"aqi": 50}}  # Fallback
    
    def _process_dashboard_data(self, weather_data, aqi_data, lat, lon):
        """Process data for dashboard display"""
        current = weather_data.get('current', {})
        daily = weather_data.get('daily', {})
        
        # Calculate metrics
        temp_change = self._calculate_temp_change(daily)
        rainfall_anomaly = self._calculate_rainfall_anomaly(daily)
        energy_saved = self._calculate_energy_saved()
        
        return {
            'location': {'lat': lat, 'lon': lon},
            'timestamp': datetime.now().isoformat(),
            'kpis': {
                'temperature': {
                    'current': current.get('temperature_2m', 25),
                    'change': temp_change,
                    'trend': 'up' if temp_change > 0 else 'down',
                    'unit': '°C'
                },
                'aqi': {
                    'current': aqi_data.get('data', {}).get('aqi', 50),
                    'status': self._get_aqi_status(aqi_data.get('data', {}).get('aqi', 50)),
                    'trend': 'improving',
                    'unit': 'AQI'
                },
                'rainfall': {
                    'current': current.get('precipitation', 0),
                    'anomaly': rainfall_anomaly,
                    'trend': 'above' if rainfall_anomaly > 0 else 'below',
                    'unit': 'mm'
                },
                'energy': {
                    'saved': energy_saved,
                    'trend': 'up',
                    'unit': 'MWh'
                }
            },
            'charts': {
                'temperature_trend': self._generate_temp_trend(daily),
                'aqi_trend': self._generate_aqi_trend(),
                'rainfall_pattern': self._generate_rainfall_pattern(daily),
                'energy_generation': self._generate_energy_data()
            }
        }
    
    def _calculate_temp_change(self, daily_data):
        """Calculate temperature change from average"""
        temps = daily_data.get('temperature_2m_max', [20, 22, 24, 23, 25, 26, 24])
        avg_temp = sum(temps) / len(temps)
        current_temp = temps[-1] if temps else 25
        return round(current_temp - avg_temp, 1)
    
    def _calculate_rainfall_anomaly(self, daily_data):
        """Calculate rainfall anomaly"""
        rainfall = daily_data.get('precipitation_sum', [0, 0, 5, 2, 8, 1, 3])
        avg_rainfall = sum(rainfall) / len(rainfall)
        current_rainfall = rainfall[-1] if rainfall else 0
        if avg_rainfall > 0:
            return round(((current_rainfall - avg_rainfall) / avg_rainfall) * 100, 1)
        return 0
    
    def _calculate_energy_saved(self):
        """Calculate energy saved from solar (simulated)"""
        return random.randint(200, 300)
    
    def _get_aqi_status(self, aqi):
        if aqi <= 50: return 'Good'
        elif aqi <= 100: return 'Moderate'
        elif aqi <= 150: return 'Unhealthy for Sensitive'
        else: return 'Unhealthy'
    
    def _generate_temp_trend(self, daily_data):
        """Generate temperature trend data"""
        temps = daily_data.get('temperature_2m_max', [22, 23, 25, 26, 28, 27, 29])
        return {
            'labels': ['-6d', '-5d', '-4d', '-3d', '-2d', '-1d', 'Today'],
            'data': temps,
            'average': [24, 24, 24, 24, 24, 24, 24]  # Baseline
        }
    
    def _generate_aqi_trend(self):
        """Generate AQI trend data"""
        return {
            'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            'data': [65, 58, 72, 68, 55, 62, 59]
        }
    
    def _generate_rainfall_pattern(self, daily_data):
        """Generate rainfall pattern data"""
        rainfall = daily_data.get('precipitation_sum', [0, 0, 5, 2, 8, 1, 3])
        return {
            'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            'data': rainfall,
            'average': [2, 2, 2, 2, 2, 2, 2]  # Baseline
        }
    
    def _generate_energy_data(self):
        """Generate energy data"""
        return {
            'labels': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
            'solar': [120, 135, 158, 182, 210, 245],
            'cumulative': [120, 255, 413, 595, 805, 1050]
        }
    
    def _get_simulated_data(self, lat, lon):
        """Fallback simulated data"""
        return {
            'location': {'lat': lat, 'lon': lon},
            'timestamp': datetime.now().isoformat(),
            'kpis': {
                'temperature': {'current': 26.5, 'change': +2.3, 'trend': 'up', 'unit': '°C'},
                'aqi': {'current': 65, 'status': 'Moderate', 'trend': 'improving', 'unit': 'AQI'},
                'rainfall': {'current': 2.5, 'anomaly': +18.0, 'trend': 'above', 'unit': 'mm'},
                'energy': {'saved': 245, 'trend': 'up', 'unit': 'MWh'}
            },
            'charts': {
                'temperature_trend': {
                    'labels': ['-6d', '-5d', '-4d', '-3d', '-2d', '-1d', 'Today'],
                    'data': [22, 23, 25, 26, 28, 27, 29],
                    'average': [24, 24, 24, 24, 24, 24, 24]
                },
                'aqi_trend': {
                    'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    'data': [65, 58, 72, 68, 55, 62, 59]
                },
                'rainfall_pattern': {
                    'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    'data': [0, 0, 5, 2, 8, 1, 3],
                    'average': [2, 2, 2, 2, 2, 2, 2]
                },
                'energy_generation': {
                    'labels': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    'solar': [120, 135, 158, 182, 210, 245],
                    'cumulative': [120, 255, 413, 595, 805, 1050]
                }
            }
        }