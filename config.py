"""
⚙️ إعدادات النظام - نسخة الجامعة
"""

import os

# ==================== المسارات ====================
BASE_DIR = os. path.dirname(os.path.abspath(__file__))
DATA_DIR = os. path.join(BASE_DIR, "data")
KNOWN_FACES_DIR = os.path. join(DATA_DIR, "known_faces")

# ملفات Excel
STUDENTS_FILE = os.path. join(DATA_DIR, "students.xlsx")      # 👈 جديد
ATTENDANCE_FILE = os. path.join(DATA_DIR, "attendance.xlsx")

# ==================== إعدادات الوقت ====================
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M:%S"
WORK_START_TIME = "09:00:00"  # بداية المحاضرة

# ==================== إعدادات الكاميرا ====================
CAMERA_INDEX = 0              # رقم الكاميرا
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
DETECTION_INTERVAL = 1.0      # ثانية بين كل عملية تعرف

# ==================== إعدادات التعرف ====================
TOLERANCE = 0.6               # دقة التعرف (أقل = أدق)
MIN_CONFIDENCE = 50           # أقل نسبة تطابق مقبولة

# ==================== الحالات ====================
STATUS_PRESENT = "✅"
STATUS_ABSENT = "❌"

# إنشاء المجلدات
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(KNOWN_FACES_DIR, exist_ok=True)