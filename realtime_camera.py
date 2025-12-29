"""
📸 Real-time Camera Module
Real-time camera for face recognition
"""

import cv2
import time
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT,
    DETECTION_INTERVAL, TOLERANCE, MIN_CONFIDENCE,
    KNOWN_FACES_DIR
)
from utils.face_detection import (
    load_known_faces, detect_faces_in_frame, recognize_face
)
from utils.excel_handler import (
    record_attendance, is_already_recorded, get_student_name
)


class RealtimeAttendance:
    """Real-time Attendance Class"""
    
    def __init__(self):
        self.known_encodings = []
        self.known_ids = []
        self.camera = None
        self.last_detection_time = 0
        self.recorded_today = set()  # Students recorded today
        
    def load_data(self):
        """Load face data"""
        print("[INFO] Loading face data...")
        self.known_encodings, self.known_ids = load_known_faces(KNOWN_FACES_DIR)
        print(f"[OK] Loaded {len(self.known_ids)} faces")
        
    def start_camera(self):
        """Start the camera"""
        self.camera = cv2.VideoCapture(CAMERA_INDEX)
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        
        if not self.camera.isOpened():
            print("[ERROR] Cannot open camera!")
            return False
        
        print("[OK] Camera started")
        return True
        
    def stop_camera(self):
        """Stop the camera"""
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()
        print("[OK] Camera stopped")
        
    def process_frame(self, frame):
        """
        Process a single frame
        
        Returns:
            frame: Frame with bounding boxes
            detections: List of detected students
        """
        detections = []
        current_time = time.time()
        
        # Recognition at intervals only (for speed)
        if current_time - self.last_detection_time < DETECTION_INTERVAL:
            return frame, detections
        
        self.last_detection_time = current_time
        
        # Detect faces
        faces = detect_faces_in_frame(frame)
        
        for face in faces:
            location = face["location"]
            encoding = face["encoding"]
            
            top, right, bottom, left = location
            
            # Recognize face
            student_id, confidence = recognize_face(
                encoding, self.known_encodings, self.known_ids, TOLERANCE
            )
            
            if student_id != "Unknown" and confidence >= MIN_CONFIDENCE:
                # Get student name
                name = get_student_name(student_id)
                
                if name is None:
                    name = student_id
                
                # Check if student is not already recorded
                if student_id not in self.recorded_today:
                    # Record attendance
                    success, message, _ = record_attendance(student_id)
                    
                    if success:
                        self.recorded_today.add(student_id)
                        color = (0, 255, 0)  # Green
                        status = "Recorded"
                    else:
                        color = (0, 255, 255)  # Yellow
                        status = "Already Recorded"
                else:
                    color = (0, 255, 255)  # Yellow
                    status = "Recorded"
                
                detections.append({
                    "id": student_id,
                    "name": name,
                    "confidence": confidence,
                    "status": status
                })
                
            else:
                name = "Unknown"
                color = (0, 0, 255)  # Red
                status = "Unknown"
                confidence = 0
            
            # Draw rectangle
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            # Write name
            label = f"{name} ({confidence:.0f}%)"
            cv2.putText(frame, label, (left, top - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Write status
            cv2.putText(frame, status, (left, bottom + 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        return frame, detections
    
    def run(self):
        """Run real-time camera (for testing)"""
        self.load_data()
        
        if not self.start_camera():
            return
        
        print("[INFO] Press 'q' to quit")
        
        while True:
            ret, frame = self.camera.read()
            
            if not ret:
                print("[ERROR] Cannot read frame!")
                break
            
            # Process the frame
            processed_frame, detections = self.process_frame(frame)
            
            # Display the frame
            cv2.imshow("Attendance System", processed_frame)
            
            # Print detections
            for det in detections:
                print(f"[DETECTED] {det['name']} - {det['status']}")
            
            # Exit by pressing 'q'
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        self.stop_camera()


# For testing
if __name__ == "__main__":
    system = RealtimeAttendance()
    system.run()