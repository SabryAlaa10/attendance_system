"""
🔐 Authentication & Course Management Handler
Manages teachers, courses, and their attendance files
"""

import pandas as pd
import os
import hashlib
from datetime import datetime, date

# Get paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEACHERS_FILE = os.path.join(DATA_DIR, "teachers.xlsx")
COURSES_FILE = os.path.join(DATA_DIR, "courses.xlsx")
STUDENTS_FILE = os.path.join(DATA_DIR, "students.xlsx")
ATTENDANCE_DIR = os.path.join(DATA_DIR, "attendance")

# Create directories
os.makedirs(ATTENDANCE_DIR, exist_ok=True)


def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def init_teachers_file():
    """Initialize teachers file with default admin"""
    if os.path.exists(TEACHERS_FILE):
        try:
            df = pd.read_excel(TEACHERS_FILE)
            if len(df) > 0:
                return df
        except:
            pass
    
    # Create default teachers file
    df = pd.DataFrame({
        "teacher_id": ["admin", "dr_ahmed", "dr_mohamed"],
        "name": ["مدير النظام", "د. أحمد محمد", "د. محمد علي"],
        "password": [hash_password("admin123"), hash_password("1234"), hash_password("1234")],
        "department": ["إدارة", "علوم الحاسب", "نظم المعلومات"],
        "is_admin": [True, False, False]
    })
    df.to_excel(TEACHERS_FILE, index=False)
    print(f"[OK] Created teachers file: {TEACHERS_FILE}")
    return df


def init_courses_file():
    """Initialize courses file"""
    if os.path.exists(COURSES_FILE):
        try:
            df = pd.read_excel(COURSES_FILE)
            if len(df) > 0:
                return df
        except:
            pass
    
    # Create default courses file
    df = pd.DataFrame({
        "course_id": ["CS101", "CS201", "IS301"],
        "course_name": ["مقدمة في البرمجة", "هياكل البيانات", "قواعد البيانات"],
        "teacher_id": ["dr_ahmed", "dr_ahmed", "dr_mohamed"],
        "level": ["المستوى الأول", "المستوى الثاني", "المستوى الثالث"],
        "day": ["السبت", "الأحد", "الاثنين"],
        "time": ["09:00", "11:00", "09:00"]
    })
    df.to_excel(COURSES_FILE, index=False)
    print(f"[OK] Created courses file: {COURSES_FILE}")
    return df


def authenticate_teacher(teacher_id, password):
    """
    Authenticate a teacher
    
    Returns:
        (success, teacher_data or error_message)
    """
    try:
        init_teachers_file()
        df = pd.read_excel(TEACHERS_FILE)
        df["teacher_id"] = df["teacher_id"].astype(str)
        
        teacher = df[df["teacher_id"] == str(teacher_id)]
        
        if teacher.empty:
            return False, "اسم المستخدم غير موجود"
        
        stored_password = teacher.iloc[0]["password"]
        
        if stored_password == hash_password(password):
            return True, {
                "teacher_id": teacher.iloc[0]["teacher_id"],
                "name": teacher.iloc[0]["name"],
                "department": teacher.iloc[0]["department"],
                "is_admin": teacher.iloc[0]["is_admin"]
            }
        else:
            return False, "كلمة المرور غير صحيحة"
            
    except Exception as e:
        return False, f"خطأ: {e}"


def get_teacher_courses(teacher_id):
    """Get courses assigned to a teacher"""
    try:
        init_courses_file()
        df = pd.read_excel(COURSES_FILE)
        df["teacher_id"] = df["teacher_id"].astype(str)
        
        courses = df[df["teacher_id"] == str(teacher_id)]
        return courses.to_dict('records')
        
    except Exception as e:
        print(f"[ERROR] Getting courses: {e}")
        return []


def get_all_courses():
    """Get all courses (for admin)"""
    try:
        init_courses_file()
        df = pd.read_excel(COURSES_FILE)
        return df.to_dict('records')
    except Exception as e:
        print(f"[ERROR] Getting all courses: {e}")
        return []


def get_course_attendance_file(course_id):
    """Get or create attendance file for a specific course"""
    attendance_file = os.path.join(ATTENDANCE_DIR, f"{course_id}_attendance.xlsx")
    return attendance_file


def init_course_attendance(course_id):
    """Initialize attendance file for a course"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        
        # Read students data
        if not os.path.exists(STUDENTS_FILE):
            print("[ERROR] Students file not found!")
            return None
        
        students_df = pd.read_excel(STUDENTS_FILE)
        
        # If attendance file exists, read it
        if os.path.exists(attendance_file):
            attendance_df = pd.read_excel(attendance_file)
            # Make sure it has student_id and name columns
            if "student_id" not in attendance_df.columns:
                attendance_df = students_df[["student_id", "name"]].copy()
        else:
            # Create new file with students data
            attendance_df = students_df[["student_id", "name"]].copy()
            attendance_df.to_excel(attendance_file, index=False)
        
        return attendance_df
        
    except Exception as e:
        print(f"[ERROR] Initializing course attendance: {e}")
        return None


def add_today_column(course_id):
    """Add today's date column to course attendance"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        
        # Initialize if not exists
        init_course_attendance(course_id)
        
        df = pd.read_excel(attendance_file)
        
        today = date.today().strftime("%Y-%m-%d")
        if today not in df.columns:
            df[today] = "❌"  # Default absent
            df.to_excel(attendance_file, index=False)
            print(f"[OK] Added column for {today} in {course_id}")
        
        return df
        
    except Exception as e:
        print(f"[ERROR] Adding today column: {e}")
        return None


def record_course_attendance(course_id, student_id):
    """
    Record attendance for a student in a specific course
    
    Returns:
        (success, message, student_name)
    """
    try:
        attendance_file = get_course_attendance_file(course_id)
        today = date.today().strftime("%Y-%m-%d")
        now = datetime.now().strftime("%H:%M")
        
        # Add today's column
        add_today_column(course_id)
        
        # Read attendance file
        df = pd.read_excel(attendance_file)
        
        # Find student
        student_id = str(student_id)
        df["student_id"] = df["student_id"].astype(str)
        
        student_mask = df["student_id"] == student_id
        
        if not student_mask.any():
            return False, "الطالب غير مسجل في النظام", None
        
        # Check if already recorded
        current_value = str(df.loc[student_mask, today].values[0])
        
        if "✅" in current_value:
            return False, "تم تسجيل الحضور مسبقاً", current_value
        
        # Record as present with time
        status = f"✅ {now}"
        
        # Update attendance
        df.loc[student_mask, today] = status
        
        # Save file
        df.to_excel(attendance_file, index=False)
        
        # Get student name
        name = df.loc[student_mask, "name"].values[0]
        
        print(f"[OK] {name} ({student_id}) - {status} - Course: {course_id}")
        return True, "تم تسجيل الحضور بنجاح", name
        
    except Exception as e:
        print(f"[ERROR] Recording attendance: {e}")
        return False, f"خطأ: {e}", None


def get_course_attendance_stats(course_id):
    """Get attendance statistics for a course today"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        today = date.today().strftime("%Y-%m-%d")
        
        if not os.path.exists(attendance_file):
            return {"present": 0, "absent": 0, "total": 0}
        
        df = pd.read_excel(attendance_file)
        
        if today not in df.columns:
            return {"present": 0, "absent": 0, "total": len(df)}
        
        today_col = df[today].astype(str)
        
        present = today_col.str.contains("✅").sum()
        absent = today_col.str.contains("❌").sum()
        
        return {
            "present": present,
            "absent": absent,
            "total": len(df)
        }
        
    except Exception as e:
        print(f"[ERROR] Getting stats: {e}")
        return {"present": 0, "absent": 0, "total": 0}


def get_course_today_attendance(course_id):
    """Get today's attendance for a course"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        today = date.today().strftime("%Y-%m-%d")
        
        if not os.path.exists(attendance_file):
            return pd.DataFrame()
        
        df = pd.read_excel(attendance_file)
        
        if today in df.columns:
            return df[["student_id", "name", today]]
        return df[["student_id", "name"]]
        
    except Exception as e:
        print(f"[ERROR] Getting attendance: {e}")
        return pd.DataFrame()


def add_teacher(teacher_id, name, password, department, is_admin=False):
    """Add a new teacher"""
    try:
        init_teachers_file()
        df = pd.read_excel(TEACHERS_FILE)
        
        # Check if exists
        if teacher_id in df["teacher_id"].values:
            return False, "المستخدم موجود بالفعل"
        
        new_teacher = pd.DataFrame({
            "teacher_id": [teacher_id],
            "name": [name],
            "password": [hash_password(password)],
            "department": [department],
            "is_admin": [is_admin]
        })
        
        df = pd.concat([df, new_teacher], ignore_index=True)
        df.to_excel(TEACHERS_FILE, index=False)
        
        return True, "تم إضافة المستخدم بنجاح"
        
    except Exception as e:
        return False, f"خطأ: {e}"


def add_course(course_id, course_name, teacher_id, level, day, time):
    """Add a new course"""
    try:
        init_courses_file()
        df = pd.read_excel(COURSES_FILE)
        
        # Check if exists
        if course_id in df["course_id"].values:
            return False, "المادة موجودة بالفعل"
        
        new_course = pd.DataFrame({
            "course_id": [course_id],
            "course_name": [course_name],
            "teacher_id": [teacher_id],
            "level": [level],
            "day": [day],
            "time": [time]
        })
        
        df = pd.concat([df, new_course], ignore_index=True)
        df.to_excel(COURSES_FILE, index=False)
        
        # Initialize attendance file for the course
        init_course_attendance(course_id)
        
        return True, "تم إضافة المادة بنجاح"
        
    except Exception as e:
        return False, f"خطأ: {e}"


def get_all_teachers():
    """Get all teachers"""
    try:
        init_teachers_file()
        df = pd.read_excel(TEACHERS_FILE)
        return df[["teacher_id", "name", "department"]].to_dict('records')
    except:
        return []


def is_already_recorded_course(course_id, student_id):
    """Check if student already recorded for a course today"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        today = date.today().strftime("%Y-%m-%d")
        
        if not os.path.exists(attendance_file):
            return False
        
        df = pd.read_excel(attendance_file)
        
        if today not in df.columns:
            return False
        
        student_id = str(student_id)
        df["student_id"] = df["student_id"].astype(str)
        
        student_mask = df["student_id"] == student_id
        
        if not student_mask.any():
            return False
        
        current_value = str(df.loc[student_mask, today].values[0])
        return "✅" in current_value
        
    except Exception as e:
        print(f"[ERROR] Checking attendance: {e}")
        return False


def upload_course_students_file(course_id, uploaded_file):
    """
    Upload and save students Excel file for a course
    The file should have columns: student_id, name
    This file will be saved permanently for the course
    
    Returns:
        (success, message, student_count)
    """
    try:
        # Read uploaded file
        df = pd.read_excel(uploaded_file)
        
        # Validate columns
        required_cols = ["student_id", "name"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        if missing_cols:
            return False, f"الملف يجب أن يحتوي على الأعمدة: {', '.join(missing_cols)}", 0
        
        # Clean data
        df = df[["student_id", "name"]].copy()
        df["student_id"] = df["student_id"].astype(str)
        df = df.dropna()
        
        if len(df) == 0:
            return False, "الملف فارغ أو لا يحتوي على بيانات صحيحة", 0
        
        # Get attendance file path
        attendance_file = get_course_attendance_file(course_id)
        
        # Check if file already exists (preserve existing attendance data)
        if os.path.exists(attendance_file):
            existing_df = pd.read_excel(attendance_file)
            
            # Get date columns (attendance records)
            date_cols = [col for col in existing_df.columns if col not in ["student_id", "name"]]
            
            # Merge new students with existing attendance
            if date_cols:
                # Keep existing attendance for students who are in both files
                existing_df["student_id"] = existing_df["student_id"].astype(str)
                merged_df = df.merge(existing_df[["student_id"] + date_cols], 
                                    on="student_id", how="left")
                # Fill new students with absent for past dates
                for col in date_cols:
                    merged_df[col] = merged_df[col].fillna("❌")
                df = merged_df
        
        # Save file
        df.to_excel(attendance_file, index=False)
        
        print(f"[OK] Uploaded {len(df)} students for course {course_id}")
        return True, f"تم رفع {len(df)} طالب بنجاح", len(df)
        
    except Exception as e:
        print(f"[ERROR] Uploading students file: {e}")
        return False, f"خطأ في قراءة الملف: {e}", 0


def has_course_students(course_id):
    """Check if a course has students file uploaded"""
    attendance_file = get_course_attendance_file(course_id)
    if not os.path.exists(attendance_file):
        return False
    
    try:
        df = pd.read_excel(attendance_file)
        return len(df) > 0
    except:
        return False


def get_course_students_count(course_id):
    """Get number of students in a course"""
    attendance_file = get_course_attendance_file(course_id)
    if not os.path.exists(attendance_file):
        return 0
    
    try:
        df = pd.read_excel(attendance_file)
        return len(df)
    except:
        return 0


def get_course_full_attendance(course_id):
    """Get full attendance DataFrame for a course (for download)"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        
        if not os.path.exists(attendance_file):
            return None
        
        df = pd.read_excel(attendance_file)
        return df
        
    except Exception as e:
        print(f"[ERROR] Getting full attendance: {e}")
        return None


def get_student_name_from_course(course_id, student_id):
    """Get student name from course attendance file"""
    try:
        attendance_file = get_course_attendance_file(course_id)
        
        if not os.path.exists(attendance_file):
            return None
        
        df = pd.read_excel(attendance_file)
        df["student_id"] = df["student_id"].astype(str)
        
        student = df[df["student_id"] == str(student_id)]
        
        if not student.empty:
            return student.iloc[0]["name"]
        return None
        
    except Exception as e:
        print(f"[ERROR] Getting student name: {e}")
        return None


# Initialize files on import
if __name__ == "__main__":
    init_teachers_file()
    init_courses_file()
    print("Files initialized!")
