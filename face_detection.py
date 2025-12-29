"""
Face Detection Module
كل دوال التعرف على الوجه
"""

import os
import sys

# اضافة المجلد الاب للمسار لاستيراد config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import face_recognition
import numpy as np
from config import KNOWN_FACES_DIR


def load_known_faces(known_faces_dir):
    """
    تحميل الوجوه المعروفة من مجلد
    
    Args:
        known_faces_dir: مسار مجلد الصور
        
    Returns:
        known_encodings: قائمة بترميزات الوجوه
        known_names: قائمة بالاسماء
    """
    known_encodings = []
    known_names = []

    # التاكد من وجود المجلد
    if not os.path.exists(known_faces_dir):
        print(f"[ERROR] Directory not found: {known_faces_dir}")
        return known_encodings, known_names

    # المرور على كل مجلد شخص
    for person_name in os.listdir(known_faces_dir):
        person_folder = os.path.join(known_faces_dir, person_name)
        
        # التاكد انه مجلد وليس ملف
        if not os.path.isdir(person_folder):
            continue
            
        # المرور على كل صورة في المجلد
        for filename in os.listdir(person_folder):
            # التاكد انه ملف صورة
            if not filename.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                continue
                
            image_path = os.path.join(person_folder, filename)
            
            try:
                # تحميل الصورة
                image = face_recognition.load_image_file(image_path)
                
                # استخراج ترميز الوجه
                encodings = face_recognition.face_encodings(image)
                
                # التاكد من وجود وجه في الصورة
                if len(encodings) > 0:
                    known_encodings.append(encodings[0])
                    known_names.append(person_name)
                    print(f"[OK] Loaded: {person_name}/{filename}")
                else:
                    print(f"[WARNING] No face found in: {person_name}/{filename}")
                    
            except Exception as e:
                print(f"[ERROR] Error in {filename}: {e}")

    print(f"\n[INFO] Loaded {len(known_encodings)} faces")
    return known_encodings, known_names


def encode_face(image_path):
    try:
        image = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(image)

        if len(encodings) > 0:
            return encodings[0]
        else:
            return None
            
    except Exception as e:
        print(f" Error loading image: {e}")
        return None

def recognize_face(unknown_encoding, known_encodings, known_names, tolerance=0.6):
    try:
        matches = face_recognition.compare_faces(known_encodings, unknown_encoding, tolerance)
        distances = face_recognition.face_distance(known_encodings, unknown_encoding)
        
        if True in matches:
            best_match_index = np.argmin(distances)
            name = known_names[best_match_index]
            confidence = (1 - distances[best_match_index]) * 100
            return name, confidence
        else:
            return "Unknown", None

    except Exception as e:
        print(f" Error during face recognition: {e}")
        return "Unknown", None


def detect_faces_in_frame(frame):
    faces = []
    
    try:
        # تحويل BGR → RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        
        face_locations = face_recognition.face_locations(rgb_frame)
        
        
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        
        
        for location, encoding in zip(face_locations, face_encodings):
            faces.append({
                "location": location,
                "encoding": encoding
            })
            
    except Exception as e:
        print(f"❌ Error during face detection: {e}")
    
    return faces


# للتجربة
if __name__ == "__main__":
    encodings, names = load_known_faces(KNOWN_FACES_DIR)
    print(f"Names: {set(names)}")