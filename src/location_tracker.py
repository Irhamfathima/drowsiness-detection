import os
import requests
import json
import time
from datetime import datetime

class LocationTracker:
    """Handles location tracking and logging of drowsiness events"""
    
    def __init__(self):
        """Initialize location tracker"""
        
        print("📍 Setting up location tracker...")
        self.last_location = None
        print("✅ Location tracker ready")
    
    def get_current_location(self):
        """Get current location using IP-based geolocation"""
        
        try:
            print("📍 Getting current location...")
            
            # Use free IP geolocation service
            response = requests.get('http://ip-api.com/json/', timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data['status'] == 'success':
                    location = {
                        'latitude': data.get('lat', 0),
                        'longitude': data.get('lon', 0),
                        'city': data.get('city', 'Unknown'),
                        'region': data.get('regionName', 'Unknown'),
                        'country': data.get('country', 'Unknown'),
                        'isp': data.get('isp', 'Unknown'),
                        'address': f"{data.get('city', 'Unknown')}, {data.get('regionName', 'Unknown')}, {data.get('country', 'Unknown')}"
                    }
                    
                    self.last_location = location
                    print(f"✅ Location found: {location['address']}")
                    return location
                else:
                    print(f"⚠️ Location service error: {data.get('message', 'Unknown error')}")
            else:
                print(f"⚠️ Location service responded with code: {response.status_code}")
                
        except requests.exceptions.Timeout:
            print("⚠️ Location request timed out")
        except requests.exceptions.ConnectionError:
            print("⚠️ No internet connection for location")
        except Exception as e:
            print(f"⚠️ Location error: {e}")
        
        # Return last known location or default
        if self.last_location:
            print("📍 Using last known location")
            return self.last_location
        else:
            print("📍 Using default location")
            return {
                'latitude': 0.0, 
                'longitude': 0.0,
                'address': 'Location unavailable (no internet connection)'
            }
    
    def send_notification(self, location, duration):
        """Log drowsiness event with location and time details"""
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Create notification record
        notification = {
            'timestamp': timestamp,
            'location': location['address'] if location else 'Unknown',
            'coordinates': {
                'latitude': location['latitude'] if location else 0,
                'longitude': location['longitude'] if location else 0
            },
            'duration_seconds': round(duration, 1),
            'alert_type': 'Drowsiness Detected',
            'severity': self._calculate_severity(duration)
        }
        
        # Save to log file
        self.save_to_log(notification)
        
        # Print notification summary
        print("\n📋 DROWSINESS EVENT LOGGED:")
        print(f"⏰ Time: {notification['timestamp']}")
        print(f"📍 Location: {notification['location']}")
        if location and location.get('latitude'):
            print(f"🗺️ Coordinates: {location['latitude']:.4f}, {location['longitude']:.4f}")
        print(f"⏱️ Duration: {notification['duration_seconds']} seconds")
        print(f"🚨 Severity: {notification['severity']}")
        print("📁 Event saved to drowsiness_log.json")
        
        # You could extend this to send emails, SMS, etc.
        # For now, we just log to file
    
    def _calculate_severity(self, duration):
        """Calculate severity based on drowsiness duration"""
        
        if duration < 5:
            return "Low"
        elif duration < 15:
            return "Medium"
        elif duration < 30:
            return "High"
        else:
            return "Critical"
    
    def save_to_log(self, notification):
        """Save notification to JSON log file"""
        
        log_file = 'drowsiness_log.json'
        
        try:
            # Try to read existing log
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    log_data = json.load(f)
            else:
                log_data = {'events': []}
            
            # Add new event
            log_data['events'].append(notification)
            
            # Keep only last 100 events to prevent file from getting too large
            if len(log_data['events']) > 100:
                log_data['events'] = log_data['events'][-100:]
            
            # Save updated log
            with open(log_file, 'w') as f:
                json.dump(log_data, f, indent=2)
                
            print("✅ Event logged successfully")
            
        except Exception as e:
            # Fallback to simple text log if JSON fails
            try:
                with open('drowsiness_log.txt', 'a') as f:
                    f.write(f"{json.dumps(notification)}\n")
                print("✅ Event logged to text file")
            except Exception as e2:
                print(f"❌ Could not save log: {e2}")
    
    def get_log_summary(self):
        """Get summary of logged events"""
        
        log_file = 'drowsiness_log.json'
        
        try:
            if os.path.exists(log_file):
                with open(log_file, 'r') as f:
                    log_data = json.load(f)
                
                events = log_data.get('events', [])
                
                if events:
                    total_events = len(events)
                    total_duration = sum(event['duration_seconds'] for event in events)
                    avg_duration = total_duration / total_events
                    
                    severities = {}
                    for event in events:
                        sev = event['severity']
                        severities[sev] = severities.get(sev, 0) + 1
                    
                    print("\n📊 DROWSINESS LOG SUMMARY:")
                    print(f"📈 Total Events: {total_events}")
                    print(f"⏱️ Total Duration: {total_duration:.1f} seconds")
                    print(f"📊 Average Duration: {avg_duration:.1f} seconds")
                    print("🚨 Severity Breakdown:")
                    for severity, count in severities.items():
                        print(f"   {severity}: {count} events")
                else:
                    print("📊 No drowsiness events logged yet")
            else:
                print("📊 No log file found")
                
        except Exception as e:
            print(f"❌ Could not read log: {e}")
