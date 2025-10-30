import sqlite3
from datetime import datetime
import hashlib
import json
import os
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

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
    


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Notification fields
    notification_preferences = db.Column(db.Text, default='{}')
    monitored_locations = db.Column(db.Text, default='[]')
    
    def get_notification_preferences(self):
        """Get notification preferences as dict"""
        try:
            return json.loads(self.notification_preferences)
        except:
            return {
                'alerts_enabled': True,
                'email_notifications': True,
                'alert_types': ['flood', 'aqi', 'rainfall'],
                'severity_levels': ['high', 'severe']
            }
    
    def set_notification_preferences(self, preferences):
        """Set notification preferences"""
        self.notification_preferences = json.dumps(preferences)
    
    def get_monitored_locations(self):
        """Get monitored locations as list"""
        try:
            return json.loads(self.monitored_locations)
        except:
            return []
    
    def set_monitored_locations(self, locations):
        """Set monitored locations"""
        self.monitored_locations = json.dumps(locations)
    
    def add_monitored_location(self, lat, lon, location_name, bbox=None):
        """Add a location for monitoring"""
        locations = self.get_monitored_locations()
        
        location = {
            'lat': float(lat),
            'lon': float(lon),
            'name': location_name,
            'bbox': bbox,
            'added_at': datetime.utcnow().isoformat()
        }
        
        # Avoid duplicates
        existing = next((loc for loc in locations 
                        if loc['lat'] == location['lat'] and loc['lon'] == location['lon']), None)
        if not existing:
            locations.append(location)
            self.set_monitored_locations(locations)