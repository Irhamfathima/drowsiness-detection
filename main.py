import sys
import os
from src.drowsiness_detector import DrowsinessDetector

def main():
    """Main function that starts the drowsiness detection system"""
    
    print("="*60)
    print("🚗 DRIVER DROWSINESS DETECTION SYSTEM 🚗")
    print("="*60)
    print("📋 Instructions:")
    print("   • Make sure your webcam is connected")
    print("   • Sit in front of your camera with good lighting")
    print("   • Keep your face visible to the camera")
    print("   • Press 'q' to quit the application")
    print("="*60)
    
    # Check if model file exists
    model_path = "models/best.pt"
    if not os.path.exists(model_path):
        print("❌ ERROR: Model file not found!")
        print(f"   Please place your trained model file at: {model_path}")
        print("   You should have downloaded this from Google Colab")
        input("Press Enter to exit...")
        return
    
    try:
        # Create and start the detector
        print("🚀 Starting drowsiness detection system...")
        detector = DrowsinessDetector()
        detector.run_detection()
        
    except KeyboardInterrupt:
        print("\n System interrupted by user")
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        print("💡 Check your webcam connection and try again")
    finally:
        print("👋 Thank you for using the drowsiness detection system!")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()


   