"""
NusantaraEdu Cloud — Full-Stack High-Availability Academic LMS & Exam Portal
Hosted on: Amazon EC2 Auto Scaling Group behind Application Load Balancer
Shared Storage: Amazon EFS (/mnt/efs/uploads)
Database: Amazon RDS MySQL (with automatic SQLite fallback for local testing)
"""

import os
import time
import uuid
import socket
import sqlite3
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, jsonify, send_from_directory

try:
    import pymysql
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

app = Flask(__name__)

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
EFS_UPLOAD_DIR = os.getenv("EFS_UPLOAD_DIR", "/tmp/nusantaraedu_uploads")
DB_HOST = os.getenv("DB_HOST", "")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "nusantaraedu_db")
DB_USER = os.getenv("DB_USER", "eduadmin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
SQLITE_PATH = os.getenv("SQLITE_PATH", "/tmp/nusantaraedu_local.db")

HOSTNAME = socket.gethostname()
START_TIME = time.time()
os.makedirs(EFS_UPLOAD_DIR, exist_ok=True)


def get_db_mode():
    if DB_HOST and DB_PASSWORD and HAS_MYSQL:
        return "mysql"
    return "sqlite"


def init_db():
    if get_db_mode() == "mysql":
        try:
            conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, connect_timeout=4)
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS exam_submissions (
                        submission_id VARCHAR(32) PRIMARY KEY,
                        student_name VARCHAR(120) NOT NULL,
                        student_email VARCHAR(150) NOT NULL,
                        module_code VARCHAR(40) NOT NULL,
                        score_pct INT NOT NULL,
                        grade_status VARCHAR(20) NOT NULL,
                        attachment_name VARCHAR(200) DEFAULT '',
                        served_by_ec2 VARCHAR(100) NOT NULL,
                        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
            conn.commit()
            conn.close()
            return
        except Exception as exc:
            print("RDS MySQL init fallback notice:", exc)

    conn = sqlite3.connect(SQLITE_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS exam_submissions (
            submission_id TEXT PRIMARY KEY,
            student_name TEXT NOT NULL,
            student_email TEXT NOT NULL,
            module_code TEXT NOT NULL,
            score_pct INTEGER NOT NULL,
            grade_status TEXT NOT NULL,
            attachment_name TEXT DEFAULT '',
            served_by_ec2 TEXT NOT NULL,
            submitted_at TEXT NOT NULL
        );
    """)
    cur.execute("SELECT COUNT(*) FROM exam_submissions")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO exam_submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ("EDU-SUB-1001", "Aulia Rahman", "aulia@smkcloud.sch.id", "AWS-IAAS-101", 92, "PASSED", "vpc_architecture.png", "ip-10-40-11-24", "2026-12-01 08:30:00"),
                ("EDU-SUB-1002", "Dimas Pratama", "dimas@smkcloud.sch.id", "AWS-ASG-202", 88, "PASSED", "asg_policy_proof.pdf", "ip-10-40-12-19", "2026-12-01 09:45:00")
            ]
        )
    conn.commit()
    conn.close()


init_db()


@app.route("/")
def index():
    files = sorted(os.listdir(EFS_UPLOAD_DIR))
    return render_template(
        "index.html",
        version=APP_VERSION,
        hostname=HOSTNAME,
        db_mode="Amazon RDS MySQL" if get_db_mode() == "mysql" else "SQLite Fallback",
        efs_dir=EFS_UPLOAD_DIR,
        efs_files=files
    )


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "NusantaraEdu-IaaS-LMS",
        "version": APP_VERSION,
        "ec2_instance": HOSTNAME,
        "db_mode": get_db_mode(),
        "uptime_seconds": round(time.time() - START_TIME, 2)
    }), 200


@app.route("/api/submissions", methods=["GET", "POST"])
def submissions():
    if request.method == "POST":
        name = str(request.form.get("student_name") or (request.json or {}).get("student_name", "")).strip()
        email = str(request.form.get("student_email") or (request.json or {}).get("student_email", "")).strip()
        mod = str(request.form.get("module_code") or (request.json or {}).get("module_code", "AWS-IAAS-101")).strip()
        score = int(request.form.get("score_pct") or (request.json or {}).get("score_pct", 85))

        if not name or not email:
            return jsonify({"status": "error", "message": "student_name and student_email required"}), 400

        # Handle optional EFS file upload
        uploaded_name = ""
        if "assignment_file" in request.files:
            f = request.files["assignment_file"]
            if f and f.filename:
                uploaded_name = secure_filename(f.filename)
                f.save(os.path.join(EFS_UPLOAD_DIR, uploaded_name))

        sub_id = f"EDU-SUB-{uuid.uuid4().hex[:6].upper()}"
        grade = "PASSED" if score >= 75 else "RETAKE"
        ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        if get_db_mode() == "mysql":
            try:
                conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, connect_timeout=4)
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO exam_submissions (submission_id, student_name, student_email, module_code, score_pct, grade_status, attachment_name, served_by_ec2) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                        (sub_id, name, email, mod, score, grade, uploaded_name, HOSTNAME)
                    )
                conn.commit()
                conn.close()
                return jsonify({"status": "success", "submission_id": sub_id, "grade_status": grade, "ec2_host": HOSTNAME, "db": "RDS MySQL"}), 201
            except Exception as exc:
                print("MySQL insert fallback:", exc)

        conn = sqlite3.connect(SQLITE_PATH)
        conn.execute(
            "INSERT INTO exam_submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (sub_id, name, email, mod, score, grade, uploaded_name, HOSTNAME, ts)
        )
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "submission_id": sub_id, "grade_status": grade, "ec2_host": HOSTNAME, "db": "SQLite Fallback"}), 201

    # GET list
    if get_db_mode() == "mysql":
        try:
            conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, cursorclass=pymysql.cursors.DictCursor, connect_timeout=4)
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM exam_submissions ORDER BY submitted_at DESC LIMIT 20")
                rows = cur.fetchall()
            conn.close()
            for r in rows:
                r["submitted_at"] = str(r["submitted_at"])[:19]
            return jsonify({"status": "success", "db_source": "Amazon RDS MySQL", "ec2_host": HOSTNAME, "submissions": rows, "efs_files": sorted(os.listdir(EFS_UPLOAD_DIR))}), 200
        except Exception as exc:
            print("MySQL select fallback:", exc)

    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT * FROM exam_submissions ORDER BY submitted_at DESC LIMIT 20").fetchall()]
    conn.close()
    return jsonify({"status": "success", "db_source": "SQLite Fallback", "ec2_host": HOSTNAME, "submissions": rows, "efs_files": sorted(os.listdir(EFS_UPLOAD_DIR))}), 200


@app.route("/efs/<path:filename>")
def download_efs_file(filename):
    return send_from_directory(EFS_UPLOAD_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8000)), debug=False)
