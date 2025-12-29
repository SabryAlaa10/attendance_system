"""
📸 نظام تسجيل الحضور بالتعرف على الوجه - نسخة الأساتذة
كل دكتور يسجل دخول ويختار المادة الخاصة به
"""

import streamlit as st
import cv2
import numpy as np
from PIL import Image
import time
from datetime import datetime, date
import pandas as pd

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT,
    DETECTION_INTERVAL, TOLERANCE, MIN_CONFIDENCE,
    KNOWN_FACES_DIR
)
from utils.face_detection import (
    load_known_faces, detect_faces_in_frame, recognize_face
)
from utils.excel_handler import get_student_name
from utils.auth_handler import (
    authenticate_teacher, get_teacher_courses, get_all_courses,
    record_course_attendance, get_course_attendance_stats,
    get_course_today_attendance, is_already_recorded_course,
    add_teacher, add_course, get_all_teachers,
    init_teachers_file, init_courses_file,
    upload_course_students_file, has_course_students,
    get_course_students_count, get_course_full_attendance,
    get_student_name_from_course
)
import face_recognition
from io import BytesIO


# ==================== Page Config ====================
st.set_page_config(
    page_title="نظام تسجيل الحضور",
    page_icon="📸",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================== CSS Styling ====================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif;
        direction: rtl;
    }
    
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    }
    
    .main-header {
        text-align: center;
        padding: 20px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 15px;
        color: white;
        margin-bottom: 20px;
    }
    
    .login-box {
        background: rgba(255,255,255,0.1);
        padding: 30px;
        border-radius: 15px;
        max-width: 400px;
        margin: 50px auto;
    }
    
    .course-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        margin: 10px 0;
        cursor: pointer;
        transition: transform 0.3s;
    }
    
    .course-card:hover {
        transform: scale(1.02);
    }
    
    .stat-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        color: white;
        margin: 5px;
    }
    
    .success-card {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        color: white;
        margin: 10px 0;
    }
    
    .detection-box {
        background: rgba(255,255,255,0.1);
        padding: 10px;
        border-radius: 10px;
        margin: 5px 0;
        border-left: 4px solid #38ef7d;
    }
    
    .teacher-info {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        padding: 15px;
        border-radius: 10px;
        color: white;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)


# ==================== Session State ====================
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'teacher_data' not in st.session_state:
    st.session_state.teacher_data = None
if 'selected_course' not in st.session_state:
    st.session_state.selected_course = None
if 'camera_running' not in st.session_state:
    st.session_state.camera_running = False
if 'recorded_today' not in st.session_state:
    st.session_state.recorded_today = set()
if 'detections_log' not in st.session_state:
    st.session_state.detections_log = []
if 'frame_skip' not in st.session_state:
    st.session_state.frame_skip = 0
if 'page' not in st.session_state:
    st.session_state.page = "login"


# ==================== Settings ====================
PROCESS_SCALE = 0.25
SKIP_FRAMES = 2


# ==================== Load Data ====================
@st.cache_resource
def load_face_data():
    """Load known faces data"""
    encodings, ids = load_known_faces(KNOWN_FACES_DIR)
    return encodings, ids


# ==================== Login Page ====================
def login_page():
    """Display login page"""
    st.markdown("""
    <div class="main-header">
        <h1>📸 نظام تسجيل الحضور</h1>
        <p>Face Recognition Attendance System</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 🔐 تسجيل الدخول")
        
        with st.form("login_form"):
            teacher_id = st.text_input("👤 اسم المستخدم", placeholder="أدخل اسم المستخدم")
            password = st.text_input("🔑 كلمة المرور", type="password", placeholder="أدخل كلمة المرور")
            
            submit = st.form_submit_button("🚀 دخول", use_container_width=True)
            
            if submit:
                if teacher_id and password:
                    success, result = authenticate_teacher(teacher_id, password)
                    
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.teacher_data = result
                        st.session_state.page = "courses"
                        st.success(f"مرحباً {result['name']}! ✅")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(f"❌ {result}")
                else:
                    st.warning("⚠️ الرجاء إدخال اسم المستخدم وكلمة المرور")
        
        st.divider()
        
        st.info("""
        **📋 بيانات تجريبية:**
        - المدير: `admin` / `admin123`
        - د. أحمد: `dr_ahmed` / `1234`
        - د. محمد: `dr_mohamed` / `1234`
        """)


# ==================== Course Selection Page ====================
def courses_page():
    """Display courses selection page"""
    teacher = st.session_state.teacher_data
    
    # Header with teacher info
    st.markdown(f"""
    <div class="teacher-info">
        <h3>👋 مرحباً، {teacher['name']}</h3>
        <p>📚 قسم: {teacher['department']}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown(f"### 👤 {teacher['name']}")
        st.markdown(f"📚 {teacher['department']}")
        st.divider()
        
        if st.button("🚪 تسجيل الخروج", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.teacher_data = None
            st.session_state.selected_course = None
            st.session_state.page = "login"
            st.rerun()
        
        # Admin panel
        if teacher.get('is_admin'):
            st.divider()
            st.markdown("### ⚙️ لوحة الإدارة")
            if st.button("👥 إدارة المستخدمين", use_container_width=True):
                st.session_state.page = "admin_users"
                st.rerun()
            if st.button("📚 إدارة المواد", use_container_width=True):
                st.session_state.page = "admin_courses"
                st.rerun()
    
    # Main content
    st.markdown("### 📚 اختر المادة لتسجيل الحضور")
    
    # Get courses
    if teacher.get('is_admin'):
        courses = get_all_courses()
    else:
        courses = get_teacher_courses(teacher['teacher_id'])
    
    if not courses:
        st.warning("⚠️ لا توجد مواد مسجلة لك. تواصل مع مدير النظام.")
        return
    
    # Display courses as cards
    cols = st.columns(3)
    
    for i, course in enumerate(courses):
        with cols[i % 3]:
            course_id = course['course_id']
            has_students = has_course_students(course_id)
            students_count = get_course_students_count(course_id) if has_students else 0
            stats = get_course_attendance_stats(course_id)
            
            # Show course card
            if has_students:
                st.markdown(f"""
                <div class="course-card">
                    <h3>📖 {course['course_name']}</h3>
                    <p>🆔 {course_id}</p>
                    <p>📅 {course['day']} - {course['time']}</p>
                    <p>📊 {course['level']}</p>
                    <p>👥 عدد الطلاب: {students_count}</p>
                    <hr>
                    <p>✅ حاضر: {stats['present']} | ❌ غائب: {stats['absent']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button(f"▶️ تسجيل الحضور", key=f"start_{course_id}", use_container_width=True):
                        st.session_state.selected_course = course
                        st.session_state.recorded_today = set()
                        st.session_state.detections_log = []
                        st.session_state.page = "attendance"
                        st.rerun()
                with col_b:
                    if st.button(f"📤 رفع ملف جديد", key=f"upload_{course_id}", use_container_width=True):
                        st.session_state.selected_course = course
                        st.session_state.page = "upload_students"
                        st.rerun()
            else:
                # No students file - show warning
                st.markdown(f"""
                <div class="course-card" style="background: linear-gradient(135deg, #f5af19 0%, #f12711 100%);">
                    <h3>📖 {course['course_name']}</h3>
                    <p>🆔 {course_id}</p>
                    <p>📅 {course['day']} - {course['time']}</p>
                    <p>📊 {course['level']}</p>
                    <hr>
                    <p>⚠️ لم يتم رفع ملف الطلاب بعد!</p>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button(f"📤 رفع ملف الطلاب", key=f"upload_{course_id}", use_container_width=True, type="primary"):
                    st.session_state.selected_course = course
                    st.session_state.page = "upload_students"
                    st.rerun()


# ==================== Upload Students Page ====================
def upload_students_page():
    """Page for uploading students Excel file"""
    teacher = st.session_state.teacher_data
    course = st.session_state.selected_course
    
    if not course:
        st.session_state.page = "courses"
        st.rerun()
        return
    
    course_id = course['course_id']
    has_students = has_course_students(course_id)
    students_count = get_course_students_count(course_id) if has_students else 0
    
    st.markdown(f"""
    <div class="main-header">
        <h1>📤 رفع ملف الطلاب</h1>
        <p>📖 {course['course_name']} | 🆔 {course_id}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown(f"### 📖 {course['course_name']}")
        if has_students:
            st.success(f"✅ تم رفع {students_count} طالب")
        else:
            st.warning("⚠️ لم يتم رفع ملف الطلاب بعد")
        
        st.divider()
        
        if st.button("🔙 العودة للمواد", use_container_width=True):
            st.session_state.page = "courses"
            st.rerun()
    
    # Main content
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📁 رفع ملف Excel")
        
        if has_students:
            st.info(f"📋 يوجد حالياً {students_count} طالب مسجل في هذه المادة. رفع ملف جديد سيحدث قائمة الطلاب مع الحفاظ على سجلات الحضور السابقة.")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "اختر ملف Excel (.xlsx)",
            type=['xlsx', 'xls'],
            help="الملف يجب أن يحتوي على عمودين: student_id و name"
        )
        
        if uploaded_file:
            # Preview the file
            try:
                preview_df = pd.read_excel(uploaded_file)
                st.markdown("#### 👁️ معاينة الملف:")
                st.dataframe(preview_df.head(10), use_container_width=True)
                st.caption(f"إجمالي الصفوف: {len(preview_df)}")
                
                # Check columns
                if "student_id" in preview_df.columns and "name" in preview_df.columns:
                    st.success("✅ الملف يحتوي على الأعمدة المطلوبة")
                    
                    if st.button("📤 رفع وحفظ الملف", type="primary", use_container_width=True):
                        # Reset file position
                        uploaded_file.seek(0)
                        success, message, count = upload_course_students_file(course_id, uploaded_file)
                        
                        if success:
                            st.success(f"✅ {message}")
                            st.balloons()
                            time.sleep(2)
                            st.session_state.page = "courses"
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
                else:
                    missing = []
                    if "student_id" not in preview_df.columns:
                        missing.append("student_id")
                    if "name" not in preview_df.columns:
                        missing.append("name")
                    st.error(f"❌ الملف يجب أن يحتوي على الأعمدة: {', '.join(missing)}")
                    
            except Exception as e:
                st.error(f"❌ خطأ في قراءة الملف: {e}")
    
    with col2:
        st.subheader("📋 شكل الملف المطلوب")
        
        # Show example
        example_df = pd.DataFrame({
            "student_id": ["2021001", "2021002", "2021003"],
            "name": ["أحمد محمد", "محمود علي", "سارة أحمد"]
        })
        st.dataframe(example_df, use_container_width=True)
        
        st.markdown("""
        **📌 ملاحظات:**
        - الملف يجب أن يكون بصيغة Excel (.xlsx)
        - يجب أن يحتوي على عمودين:
            - `student_id`: رقم الطالب
            - `name`: اسم الطالب
        - الملف يُحفظ مرة واحدة ويبقى ثابت
        - يمكنك تحديث الملف في أي وقت
        """)
        
        # Download template
        st.divider()
        st.markdown("#### 📥 تحميل نموذج فارغ")
        
        template_df = pd.DataFrame({
            "student_id": [""],
            "name": [""]
        })
        
        buffer = BytesIO()
        template_df.to_excel(buffer, index=False)
        buffer.seek(0)
        
        st.download_button(
            label="📥 تحميل النموذج",
            data=buffer,
            file_name="students_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )


# ==================== Attendance Page ====================
def attendance_page():
    """Main attendance recording page"""
    teacher = st.session_state.teacher_data
    course = st.session_state.selected_course
    
    if not course:
        st.session_state.page = "courses"
        st.rerun()
        return
    
    # Header
    st.markdown(f"""
    <div class="main-header">
        <h1>📸 تسجيل الحضور</h1>
        <p>📖 {course['course_name']} | 🆔 {course['course_id']}</p>
        <p>👨‍🏫 {teacher['name']} | 📅 {date.today().strftime('%Y-%m-%d')}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown(f"### 📖 {course['course_name']}")
        st.markdown(f"🆔 {course['course_id']}")
        st.divider()
        
        # Statistics
        st.markdown("### 📊 إحصائيات اليوم")
        stats = get_course_attendance_stats(course['course_id'])
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("✅ حاضر", stats["present"])
        with col2:
            st.metric("❌ غائب", stats["absent"])
        
        st.metric("📋 الإجمالي", stats["total"])
        
        st.divider()
        
        if st.button("🔙 العودة للمواد", use_container_width=True):
            st.session_state.camera_running = False
            st.session_state.page = "courses"
            st.rerun()
        
        if st.button("🔄 تحديث الإحصائيات", use_container_width=True):
            st.rerun()
        
        # Download attendance file
        st.divider()
        st.markdown("### 📥 تحميل ملف الحضور")
        
        full_attendance = get_course_full_attendance(course['course_id'])
        if full_attendance is not None and not full_attendance.empty:
            buffer = BytesIO()
            full_attendance.to_excel(buffer, index=False)
            buffer.seek(0)
            
            st.download_button(
                label="📥 تحميل Excel",
                data=buffer,
                file_name=f"{course['course_id']}_attendance_{date.today().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
    
    # Main content
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📹 الكاميرا")
        
        # Camera controls
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            start_btn = st.button("▶️ تشغيل الكاميرا", type="primary", use_container_width=True)
        with col_btn2:
            stop_btn = st.button("⏹️ إيقاف الكاميرا", use_container_width=True)
        
        # Speed settings
        speed_mode = st.radio("⚡ وضع السرعة", ["سريع (موصى به)", "عادي", "جودة عالية"], horizontal=True)
        
        # Camera placeholder
        camera_placeholder = st.empty()
        status_placeholder = st.empty()
        fps_placeholder = st.empty()
        
        if start_btn:
            st.session_state.camera_running = True
        if stop_btn:
            st.session_state.camera_running = False
        
        if st.session_state.camera_running:
            # Set scale based on speed mode
            if speed_mode == "سريع (موصى به)":
                scale = 0.25
            elif speed_mode == "عادي":
                scale = 0.5
            else:
                scale = 1.0
            
            # Load face data
            with st.spinner("جاري تحميل بيانات الوجوه..."):
                known_encodings, known_ids = load_face_data()
            
            # Open camera
            cap = cv2.VideoCapture(CAMERA_INDEX)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            if not cap.isOpened():
                st.error("❌ لا يمكن فتح الكاميرا!")
            else:
                status_placeholder.success("✅ الكاميرا تعمل... اضغط 'إيقاف' للإنهاء")
                
                frame_count = 0
                start_time = time.time()
                
                while st.session_state.camera_running:
                    ret, frame = cap.read()
                    
                    if not ret:
                        st.error("❌ لا يمكن قراءة الإطار!")
                        break
                    
                    frame_count += 1
                    
                    # Process frame
                    processed_frame, detections = process_frame_for_course(
                        frame, known_encodings, known_ids, 
                        course['course_id'], scale
                    )
                    
                    # Convert BGR to RGB
                    frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
                    
                    # Display frame
                    camera_placeholder.image(frame_rgb, channels="RGB", use_container_width=True)
                    
                    # Calculate FPS
                    elapsed = time.time() - start_time
                    if elapsed > 1:
                        fps = frame_count / elapsed
                        fps_placeholder.info(f"📊 FPS: {fps:.1f} | تم تسجيل: {len(st.session_state.recorded_today)}")
                        frame_count = 0
                        start_time = time.time()
                
                cap.release()
                status_placeholder.info("📷 تم إيقاف الكاميرا")
    
    with col2:
        st.subheader("📋 سجل الحضور")
        
        if st.session_state.detections_log:
            for log in st.session_state.detections_log[:10]:
                st.markdown(f"""
                <div class="detection-box">
                    <strong>{log['name']}</strong><br>
                    🆔 {log['id']} | 🕐 {log['time']}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("لم يتم تسجيل أي حضور بعد. شغّل الكاميرا للبدء.")
        
        st.divider()
        
        # Today's attendance table
        st.subheader("📊 حضور اليوم")
        today_df = get_course_today_attendance(course['course_id'])
        if not today_df.empty:
            st.dataframe(today_df, use_container_width=True, height=300)
        else:
            st.info("لا توجد بيانات حضور لليوم.")


def process_frame_for_course(frame, known_encodings, known_ids, course_id, scale=0.25):
    """Process frame for course attendance"""
    detections = []
    display_frame = frame.copy()
    
    # Skip frames
    st.session_state.frame_skip += 1
    if st.session_state.frame_skip < SKIP_FRAMES:
        return display_frame, detections
    st.session_state.frame_skip = 0
    
    # Resize frame
    small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
    rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
    
    # Detect faces
    face_locations = face_recognition.face_locations(rgb_small, model="hog")
    
    if not face_locations:
        return display_frame, detections
    
    face_encodings = face_recognition.face_encodings(rgb_small, face_locations)
    
    for (top, right, bottom, left), encoding in zip(face_locations, face_encodings):
        # Scale back coordinates
        top = int(top / scale)
        right = int(right / scale)
        bottom = int(bottom / scale)
        left = int(left / scale)
        
        # Recognize face
        student_id, confidence = recognize_face(
            encoding, known_encodings, known_ids, TOLERANCE
        )
        
        if student_id != "Unknown" and confidence >= MIN_CONFIDENCE:
            name = get_student_name(student_id)
            if name is None:
                name = student_id
            
            # Check if not already recorded
            if student_id not in st.session_state.recorded_today:
                # Record attendance for this course
                success, message, _ = record_course_attendance(course_id, student_id)
                
                if success:
                    st.session_state.recorded_today.add(student_id)
                    color = (0, 255, 0)
                    status = "✅ تم التسجيل"
                    st.session_state.detections_log.insert(0, {
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "name": name,
                        "id": student_id,
                        "status": "جديد"
                    })
                else:
                    color = (0, 255, 255)
                    status = "⚠️ مسجل"
            else:
                color = (0, 255, 255)
                status = "✓ تم"
            
            detections.append({
                "id": student_id,
                "name": name,
                "confidence": confidence,
                "status": status
            })
        else:
            name = "غير معروف"
            color = (0, 0, 255)
            status = "❌"
            confidence = 0
            student_id = "???"
        
        # Draw rectangle
        cv2.rectangle(display_frame, (left, top), (right, bottom), color, 2)
        
        label = f"ID: {student_id}"
        cv2.putText(display_frame, label, (left, top - 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        name_label = f"{name} ({confidence:.0f}%)"
        cv2.putText(display_frame, name_label, (left, top - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        cv2.putText(display_frame, status, (left, bottom + 18),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    return display_frame, detections


# ==================== Admin Pages ====================
def admin_users_page():
    """Admin page for managing users"""
    st.markdown("""
    <div class="main-header">
        <h1>👥 إدارة المستخدمين</h1>
    </div>
    """, unsafe_allow_html=True)
    
    with st.sidebar:
        if st.button("🔙 العودة", use_container_width=True):
            st.session_state.page = "courses"
            st.rerun()
    
    # Add new teacher
    st.subheader("➕ إضافة مستخدم جديد")
    
    with st.form("add_teacher_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_teacher_id = st.text_input("اسم المستخدم")
            new_name = st.text_input("الاسم الكامل")
            new_password = st.text_input("كلمة المرور", type="password")
        with col2:
            new_department = st.text_input("القسم")
            new_is_admin = st.checkbox("مدير نظام")
        
        if st.form_submit_button("➕ إضافة", use_container_width=True):
            if all([new_teacher_id, new_name, new_password, new_department]):
                success, msg = add_teacher(new_teacher_id, new_name, new_password, new_department, new_is_admin)
                if success:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("الرجاء ملء جميع الحقول")
    
    st.divider()
    
    # Show existing teachers
    st.subheader("📋 المستخدمون الحاليون")
    teachers = get_all_teachers()
    if teachers:
        df = pd.DataFrame(teachers)
        st.dataframe(df, use_container_width=True)


def admin_courses_page():
    """Admin page for managing courses"""
    st.markdown("""
    <div class="main-header">
        <h1>📚 إدارة المواد</h1>
    </div>
    """, unsafe_allow_html=True)
    
    with st.sidebar:
        if st.button("🔙 العودة", use_container_width=True):
            st.session_state.page = "courses"
            st.rerun()
    
    # Add new course
    st.subheader("➕ إضافة مادة جديدة")
    
    teachers = get_all_teachers()
    teacher_options = {t['name']: t['teacher_id'] for t in teachers}
    
    with st.form("add_course_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_course_id = st.text_input("كود المادة")
            new_course_name = st.text_input("اسم المادة")
            selected_teacher = st.selectbox("الدكتور", list(teacher_options.keys()))
        with col2:
            new_level = st.selectbox("المستوى", ["المستوى الأول", "المستوى الثاني", "المستوى الثالث", "المستوى الرابع"])
            new_day = st.selectbox("اليوم", ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس"])
            new_time = st.time_input("الوقت")
        
        if st.form_submit_button("➕ إضافة", use_container_width=True):
            if all([new_course_id, new_course_name, selected_teacher]):
                teacher_id = teacher_options[selected_teacher]
                success, msg = add_course(
                    new_course_id, new_course_name, teacher_id,
                    new_level, new_day, new_time.strftime("%H:%M")
                )
                if success:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("الرجاء ملء جميع الحقول")
    
    st.divider()
    
    # Show existing courses
    st.subheader("📋 المواد الحالية")
    courses = get_all_courses()
    if courses:
        df = pd.DataFrame(courses)
        st.dataframe(df, use_container_width=True)


# ==================== Main ====================
def main():
    # Initialize files
    init_teachers_file()
    init_courses_file()
    
    # Route to appropriate page
    if not st.session_state.logged_in:
        login_page()
    else:
        page = st.session_state.page
        
        if page == "courses":
            courses_page()
        elif page == "attendance":
            attendance_page()
        elif page == "upload_students":
            upload_students_page()
        elif page == "admin_users":
            admin_users_page()
        elif page == "admin_courses":
            admin_courses_page()
        else:
            courses_page()


if __name__ == "__main__":
    main()
