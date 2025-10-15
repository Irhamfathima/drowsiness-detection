import cv2
import numpy as np
import time
import os
import sys
from ultralytics import YOLO
from .alert_system import AlertSystem
from .location_tracker import LocationTracker


class DrowsinessDetector:
    """Main class that handles drowsiness detection using YOLOv8"""

    def __init__(self):
        """Initialize the drowsiness detection system"""
        print("🔧 Setting up drowsiness detector...")

        # Load your trained model
        model_path = "models/best.pt"
        try:
            self.model = YOLO(model_path)
            print(f"✅ Model loaded: {model_path}")
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            sys.exit(1)

        # Initialize camera
        print("📹 Connecting to camera...")
        self.cap = cv2.VideoCapture(0)  # Try camera 0 first

        if not self.cap.isOpened():
            # Try camera 1 if camera 0 doesn't work
            self.cap = cv2.VideoCapture(1)
            if not self.cap.isOpened():
                print("❌ Error: Could not connect to camera!")
                print("💡 Make sure your webcam is connected and not being used by another app")
                sys.exit(1)

        # Set camera properties for better performance
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        print("✅ Camera connected successfully!")

        # Detection parameters (you can adjust these)
        self.drowsy_threshold = 30       # How many drowsy frames before alert
        self.confidence_threshold = 0.6  # How confident the AI should be
        self.drowsy_counter = 0          # Count of consecutive drowsy detections
        self.alert_active = False        # Is alert currently playing?

        # Initialize alert and location systems
        self.alert_system = AlertSystem()
        self.location_tracker = LocationTracker()

        # Timing variables
        self.drowsy_start_time = None
        self.last_alert_time = 0
        self.alert_cooldown = 10         # Seconds between alerts

        print("✅ Drowsiness detector ready!")

    def detect_drowsiness(self, frame):
        """
        Use the trained AI model to detect drowsiness in the frame
        Returns: (is_drowsy, detections_list)
        """

        # Run YOLOv8 model on the frame
        results = self.model(frame, verbose=False)

        drowsy_detected = False
        detections = []

        # Process each detection result
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Get detection information
                    cls = int(box.cls)            # Class index
                    conf = float(box.conf)        # Confidence score
                    class_name = self.model.names[cls]  # Class name

                    # Check if confidence is high enough
                    if conf > self.confidence_threshold:

                        # Check if this detection indicates drowsiness
                        # These names depend on how your model was trained
                        drowsy_keywords = ['drowsy', 'sleepy', 'closed', 'yawn', 'tired']
                        if any(keyword in class_name.lower() for keyword in drowsy_keywords):
                            drowsy_detected = True

                        coords = box.xyxy.tolist()
                        if isinstance(coords[0], list):
                            x1, y1, x2, y2 = map(int, coords[0])
                        else:
                            x1, y1, x2, y2 = map(int, coords)

                        # Store detection information
                        detections.append({
                            'class': class_name,
                            'confidence': conf,
                            'bbox': (x1, y1, x2, y2),
                            'is_drowsy': any(keyword in class_name.lower() for keyword in drowsy_keywords)
                        })

        return drowsy_detected, detections

    def draw_detections(self, frame, detections, is_drowsy):
        """Draw detection results on the frame"""

        # Draw each detection
        for detection in detections:
            bbox = detection['bbox']
            class_name = detection['class']
            confidence = detection['confidence']
            is_drowsy_detection = detection['is_drowsy']

            # Choose colors
            if is_drowsy_detection:
                color = (0, 0, 255)  # Red for drowsy
                text_color = (255, 255, 255)  # White text
            else:
                color = (0, 255, 0)  # Green for awake
                text_color = (0, 0, 0)  # Black text

            # Draw bounding box
            cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)

            # Draw label background
            label = f"{class_name}: {confidence:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
            cv2.rectangle(frame, (bbox[0], bbox[1]-label_size[1]-10),
                          (bbox[0]+label_size[0], bbox[1]), color, -1)

            # Draw label text
            cv2.putText(frame, label, (bbox[0], bbox[1]-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, text_color, 2)

        # Draw main status
        if is_drowsy:
            status = "🚨 DROWSY - WAKE UP! 🚨"
            status_color = (0, 0, 255)  # Red
        else:
            status = "✅ AWAKE"
            status_color = (0, 255, 0)  # Green

        # Draw status background
        status_size, _ = cv2.getTextSize(status, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)
        cv2.rectangle(frame, (10, 10), (10 + status_size[0] + 10, 50), (0, 0, 0), -1)
        cv2.putText(frame, status, (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

        # Draw counter
        counter_text = f"Drowsy Count: {self.drowsy_counter}/{self.drowsy_threshold}"
        cv2.putText(frame, counter_text, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # Draw alert status
        if self.alert_active:
            alert_text = "🔊 ALERT ACTIVE! 🔊"
            cv2.putText(frame, alert_text, (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

        # Draw instructions
        instruction = "Press 'q' to quit"
        cv2.putText(frame, instruction, (10, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)

    def run_detection(self):
        """Main detection loop - this runs continuously"""

        print("🎯 Detection started! Look at your camera...")
        print("📹 Window will open showing live detection")
        print("🔑 Press 'q' to quit")

        frame_count = 0

        while True:
            # Read frame from camera
            ret, frame = self.cap.read()
            if not ret:
                print("❌ Error: Could not read from camera")
                break

            # Flip frame horizontally for mirror effect (more natural)
            frame = cv2.flip(frame, 1)

            # Only process every 3rd frame for better performance
            if frame_count % 3 == 0:
                # Detect drowsiness
                is_drowsy, detections = self.detect_drowsiness(frame)

                # Update drowsiness counter
                if is_drowsy:
                    self.drowsy_counter += 1

                    # Start timing when drowsiness first detected
                    if self.drowsy_start_time is None:
                        self.drowsy_start_time = time.time()
                        print("⚠️ Drowsiness detected - monitoring...")

                else:
                    # Gradually decrease counter when person becomes alert
                    if self.drowsy_counter > 0:
                        self.drowsy_counter = max(0, self.drowsy_counter - 2)

                    # Reset timing if person is awake
                    if self.drowsy_counter == 0:
                        if self.drowsy_start_time is not None:
                            print("✅ Person is alert again")
                        self.drowsy_start_time = None
                        self.alert_active = False

                # Check if we should trigger an alert
                current_time = time.time()
                if (self.drowsy_counter >= self.drowsy_threshold and
                    not self.alert_active and
                    current_time - self.last_alert_time > self.alert_cooldown):

                    self.trigger_alert()
                    self.last_alert_time = current_time

            # Always draw the current detections (even if we didn't process this frame)
            if 'detections' in locals():
                self.draw_detections(frame, detections, is_drowsy)

            # Show the frame
            cv2.imshow('Drowsiness Detection System', frame)

            # Check for quit key
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("👋 Quitting application...")
                break

            frame_count += 1

        # Clean up
        self.cleanup()

    def trigger_alert(self):
        """Trigger drowsiness alert with sound and logging"""

        self.alert_active = True
        print("\n" + "🚨" * 20)
        print("DROWSINESS ALERT TRIGGERED!")
        print("🚨" * 20)

        # Play alert sound
        self.alert_system.play_alert()

        # Get location and calculate duration
        location = self.location_tracker.get_current_location()
        duration = time.time() - self.drowsy_start_time if self.drowsy_start_time else 0

        # Send notification (save to file)
        self.location_tracker.send_notification(location, duration)

        # Print alert details
        if location:
            print(f"📍 Location: {location['address']}")
            print(f"📊 Coordinates: {location['latitude']:.4f}, {location['longitude']:.4f}")
        print(f"⏱️ Duration: {duration:.1f} seconds")
        print("🚨" * 20 + "\n")

    def cleanup(self):
        """Clean up resources when shutting down"""

        print("🔧 Cleaning up...")

        # Release camera
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()
            print("📹 Camera released")

        # Close windows
        cv2.destroyAllWindows()
        print("🖼️ Windows closed")

        # Stop alert system
        if hasattr(self, 'alert_system'):
            self.alert_system.stop()
            print("🔊 Alert system stopped")

        print("✅ Cleanup complete")
