"""
📊 Excel Handler - University Version
Handle student and attendance files
"""

import pandas as pd
from datetime import datetime, date
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    STUDENTS_FILE, ATTENDANCE_FILE, DATE_FORMAT, TIME_FORMAT,
    STATUS_PRESENT, STATUS_ABSENT
)


def init_students_file():
    """Create students file if it doesn't exist"""
    if os.path.exists(STUDENTS_FILE):
        return
    
    try:
        df = pd.DataFrame(columns=["student_id", "name", "level"])
        df.to_excel(STUDENTS_FILE, index=False)
        print(f"[OK] Created students file: {STUDENTS_FILE}")
    except Exception as e:
        print(f"[ERROR] Creating students file: {e}")


def init_attendance_file():
    """Initialize attendance file from students file"""
    try:
        # Read students data
        if not os.path.exists(STUDENTS_FILE):
            print("[ERROR] Students file not found!")
            return None
        
        students_df = pd.read_excel(STUDENTS_FILE)
        
        # If attendance file exists, read it
        if os.path.exists(ATTENDANCE_FILE):
            attendance_df = pd.read_excel(ATTENDANCE_FILE)
            # Make sure it has student_id and name columns
            if "student_id" not in attendance_df.columns:
                attendance_df = students_df[["student_id", "name"]].copy()
        else:
            # Create new file with students data
            attendance_df = students_df[["student_id", "name"]].copy()
        
        # Add today's date column if not exists
        today = date.today().strftime(DATE_FORMAT)
        if today not in attendance_df.columns:
            attendance_df[today] = STATUS_ABSENT  # Default is absent
            attendance_df.to_excel(ATTENDANCE_FILE, index=False)
            print(f"[OK] Added column for {today}")
        
        return attendance_df
        
    except Exception as e:
        print(f"[ERROR] Initializing attendance: {e}")
        return None


def get_student_name(student_id):
    """Get student name from ID"""
    try:
        df = pd.read_excel(STUDENTS_FILE)
        df["student_id"] = df["student_id"].astype(str)
        student_id = str(student_id)
        student = df[df["student_id"] == student_id]
        
        if not student.empty:
            return student.iloc[0]["name"]
        return None
        
    except Exception as e:
        print(f"[ERROR] Getting student name: {e}")
        return None


def record_attendance(student_id):
    """
    Record student attendance
    
    Args:
        student_id: Student ID (folder name)
        
    Returns:
        (success, message, status)
    """
    try:
        today = date.today().strftime(DATE_FORMAT)
        now = datetime.now().strftime(TIME_FORMAT)
        
        # Initialize attendance file first
        init_attendance_file()
        
        # Read attendance file
        df = pd.read_excel(ATTENDANCE_FILE)
        
        # Make sure today's column exists
        if today not in df.columns:
            df[today] = STATUS_ABSENT
        
        # Find student
        student_id = str(student_id)
        df["student_id"] = df["student_id"].astype(str)
        
        student_mask = df["student_id"] == student_id
        
        if not student_mask.any():
            return False, "Student not registered in system", None
        
        # Check if already recorded
        current_value = df.loc[student_mask, today].values[0]
        
        if current_value != STATUS_ABSENT:
            return False, "Already recorded", current_value
        
        # Record as present with time
        status = f"{STATUS_PRESENT} {now[:5]}"
        message = "Attendance recorded"
        
        # Update attendance
        df.loc[student_mask, today] = status
        
        # Save file
        df.to_excel(ATTENDANCE_FILE, index=False)
        
        # Get student name
        name = df.loc[student_mask, "name"].values[0]
        
        print(f"[OK] {name} ({student_id}) - {status}")
        return True, message, name
        
    except Exception as e:
        print(f"[ERROR] Recording attendance: {e}")
        return False, f"Error: {e}", None


def get_today_attendance():
    """Get today's attendance"""
    try:
        today = date.today().strftime(DATE_FORMAT)
        df = pd.read_excel(ATTENDANCE_FILE)
        
        if today in df.columns:
            return df[["student_id", "name", today]]
        return pd.DataFrame()
        
    except Exception as e:
        print(f"[ERROR] Getting attendance: {e}")
        return pd.DataFrame()


def get_attendance_stats():
    """Get today's attendance statistics"""
    try:
        today = date.today().strftime(DATE_FORMAT)
        df = pd.read_excel(ATTENDANCE_FILE)
        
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


def is_already_recorded(student_id):
    """Check if student is already recorded today"""
    try:
        today = date.today().strftime(DATE_FORMAT)
        df = pd.read_excel(ATTENDANCE_FILE)
        
        if today not in df.columns:
            return False
        
        student_id = str(student_id)
        df["student_id"] = df["student_id"].astype(str)
        
        student_mask = df["student_id"] == student_id
        
        if not student_mask.any():
            return False
        
        current_value = str(df.loc[student_mask, today].values[0])
        return current_value != STATUS_ABSENT
        
    except Exception as e:
        print(f"[ERROR] Checking attendance: {e}")
        return False


# For testing
if __name__ == "__main__":
    init_students_file()
    init_attendance_file()
    print(get_attendance_stats())