r"""
LKS Cloud Computing 2027 — Marathon Module 15: High-Availability IaaS & GitHub Actions Auto-Deploy (NusantaraEdu Cloud)
Duration: 5 Hours (300 Mins) / 500 Points
Method: AWS Management Console, AWS CLI & GitHub Actions (AWS Academy Learner Lab Compatible)
Target: D:\LKS-Cloud-2027-IaaS-NusantaraEdu
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, KeepTogether
)
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE_DIR = Path(r"D:\LKS-Cloud-2027-IaaS-NusantaraEdu")
SRC_DIR = BASE_DIR / "src" / "lms_app"
GH_DIR = BASE_DIR / ".github" / "workflows"
SCRIPTS_DIR = BASE_DIR / "scripts"
SQL_DIR = BASE_DIR / "sql"
DIAGRAM_PATH = BASE_DIR / "architecture_diagram.png"
PDF_OUTPUT = BASE_DIR / "MODUL_SOAL_LKS_2027_IAAS_NUSANTARAEDU.pdf"
FONTS_DIR = Path(r"C:\Windows\Fonts")

for alias, fontfile in [
    ("SG",   "segoeui.ttf"),
    ("SGB",  "segoeuib.ttf"),
    ("SGI",  "segoeuii.ttf"),
    ("CON",  "consola.ttf"),
    ("CONB", "consolab.ttf"),
]:
    pdfmetrics.registerFont(TTFont(alias, str(FONTS_DIR / fontfile)))

# ==============================================================================
# SECTION 1: GENERATE IAAS WEB APP, USERDATA, GITHUB ACTIONS & SQL SCHEMA
# ==============================================================================
def generate_assets():
    print("[1/3] Generating Full-Stack LMS Web App, EC2 UserData, GitHub Actions CI/CD, and SQL schema...")

    for d in [SRC_DIR / "templates", SRC_DIR / "tests", GH_DIR, SCRIPTS_DIR, SQL_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    with open(BASE_DIR / ".gitignore", "w", encoding="utf-8") as f:
        f.write("__pycache__/\n*.pyc\n.env\n*.zip\n*.db\nuploads/\n")

    # 1.1 GitHub Actions Workflow: .github/workflows/deploy.yml (IaaS S3 + SSM Run Command)
    deploy_yml = """name: NusantaraEdu IaaS CI/CD (S3 + SSM Run Command)

on:
  push:
    branches:
      - main
  pull_request:
    branches:
      - main

env:
  AWS_REGION: us-east-1
  DEPLOY_BUCKET: ${{ vars.DEPLOY_BUCKET }}

jobs:
  ci-test:
    name: CI - Lint & PyTest (>80% Coverage)
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install Dependencies
        run: |
          cd src/lms_app
          pip install --upgrade pip
          pip install -r requirements.txt

      - name: Flake8 Syntax Check
        run: |
          cd src/lms_app
          flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics

      - name: Run Unit Tests
        run: |
          cd src/lms_app
          pytest tests/ --cov=. --cov-fail-under=80 -v

  cd-deploy-ec2:
    name: CD - Package Release & Roll Out via AWS SSM
    needs: ci-test
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Configure AWS Credentials (Learner Lab)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-session-token: ${{ secrets.AWS_SESSION_TOKEN }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Package & Upload Application Artifact to S3
        run: |
          cd src/lms_app
          zip -r ../../nusantaraedu-latest.zip . -x "tests/*" "__pycache__/*"
          cd ../..
          aws s3 cp nusantaraedu-latest.zip s3://${{ env.DEPLOY_BUCKET }}/releases/nusantaraedu-latest.zip

      - name: Trigger Rolling Restart on Auto Scaling EC2 Fleet via SSM
        run: |
          aws ssm send-command \\
            --document-name "AWS-RunShellScript" \\
            --targets "Key=tag:Project,Values=NusantaraEdu" \\
            --parameters 'commands=["aws s3 cp s3://'${{ env.DEPLOY_BUCKET }}'/releases/nusantaraedu-latest.zip /tmp/app.zip","unzip -o /tmp/app.zip -d /opt/nusantaraedu","pip3 install -r /opt/nusantaraedu/requirements.txt","systemctl restart nusantaraedu"]' \\
            --region ${{ env.AWS_REGION }}
"""
    with open(GH_DIR / "deploy.yml", "w", encoding="utf-8") as f:
        f.write(deploy_yml)

    # 1.2 EC2 Launch Template UserData Script: scripts/userdata.sh
    userdata_sh = """#!/bin/bash
set -e
exec > >(tee /var/log/user-data.log|logger -t user-data -s 2>/dev/console) 2>&1

# 1. System Updates & Dependencies (Amazon Linux 2023)
dnf update -y
dnf install -y python3 python3-pip unzip amazon-efs-utils mariadb105

# 2. Mount Amazon EFS Shared Storage at /mnt/efs/uploads
EFS_ID="<YOUR_EFS_FILE_SYSTEM_ID>"
mkdir -p /mnt/efs/uploads
if [ "$EFS_ID" != "<YOUR_EFS_FILE_SYSTEM_ID>" ]; then
  mount -t efs -o tls $EFS_ID:/ /mnt/efs/uploads
  echo "$EFS_ID:/ /mnt/efs/uploads efs _netdev,tls 0 0" >> /etc/fstab
fi
chmod 777 /mnt/efs/uploads

# 3. Fetch Initial Application Artifact from S3
DEPLOY_BUCKET="<YOUR_DEPLOY_BUCKET_NAME>"
mkdir -p /opt/nusantaraedu
aws s3 cp s3://$DEPLOY_BUCKET/releases/nusantaraedu-latest.zip /tmp/app.zip
unzip -o /tmp/app.zip -d /opt/nusantaraedu
pip3 install -r /opt/nusantaraedu/requirements.txt

# 4. Configure Systemd Service with RDS Environment Variables
cat <<EOF > /etc/systemd/system/nusantaraedu.service
[Unit]
Description=NusantaraEdu Cloud LMS Gunicorn Daemon
After=network.target

[Service]
User=root
WorkingDirectory=/opt/nusantaraedu
Environment="APP_VERSION=1.0.0"
Environment="EFS_UPLOAD_DIR=/mnt/efs/uploads"
Environment="DB_HOST=<YOUR_RDS_ENDPOINT>"
Environment="DB_PORT=3306"
Environment="DB_NAME=nusantaraedu_db"
Environment="DB_USER=eduadmin"
Environment="DB_PASSWORD=<YOUR_RDS_PASSWORD>"
ExecStart=/usr/local/bin/gunicorn --bind 0.0.0.0:8000 --workers 3 --threads 2 app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable nusantaraedu
systemctl start nusantaraedu
"""
    with open(SCRIPTS_DIR / "userdata.sh", "w", encoding="utf-8") as f:
        f.write(userdata_sh)

    # 1.3 Amazon RDS MySQL Schema: sql/nusantaraedu_schema.sql
    rds_sql = """-- ==============================================================================
-- NusantaraEdu Cloud — Amazon RDS MySQL Schema (nusantaraedu_db)
-- ==============================================================================
CREATE DATABASE IF NOT EXISTS nusantaraedu_db;
USE nusantaraedu_db;

CREATE TABLE IF NOT EXISTS exam_submissions (
    submission_id   VARCHAR(32) PRIMARY KEY,
    student_name    VARCHAR(120) NOT NULL,
    student_email   VARCHAR(150) NOT NULL,
    module_code     VARCHAR(40) NOT NULL,
    score_pct       INT NOT NULL,
    grade_status    VARCHAR(20) NOT NULL,
    attachment_name VARCHAR(200) DEFAULT '',
    served_by_ec2   VARCHAR(100) NOT NULL,
    submitted_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO exam_submissions (
    submission_id, student_name, student_email, module_code,
    score_pct, grade_status, attachment_name, served_by_ec2
) VALUES
('EDU-SUB-1001', 'Aulia Rahman', 'aulia@smkcloud.sch.id', 'AWS-IAAS-101', 92, 'PASSED', 'vpc_architecture.png', 'ip-10-40-11-24'),
('EDU-SUB-1002', 'Dimas Pratama', 'dimas@smkcloud.sch.id', 'AWS-ASG-202', 88, 'PASSED', 'asg_policy_proof.pdf', 'ip-10-40-12-19')
ON DUPLICATE KEY UPDATE score_pct=VALUES(score_pct);
"""
    with open(SQL_DIR / "nusantaraedu_schema.sql", "w", encoding="utf-8") as f:
        f.write(rds_sql)

    # 1.4 Full-Stack Flask App: src/lms_app/app.py (RDS MySQL + SQLite fallback + EFS Shared Uploads)
    app_py = '''"""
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
'''
    with open(SRC_DIR / "app.py", "w", encoding="utf-8") as f:
        f.write(app_py)

    # 1.5 COMPLETELY NEW UI/UX: Nordic-Sage & Forest-Teal Bento Academic Portal (templates/index.html)
    index_html = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NusantaraEdu Cloud — Academic LMS & IaaS Portal</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&family=Fira+Code:wght@500&display=swap" rel="stylesheet">
    <style>
        body { background-color: #F2F5F3; color: #1A2E2B; font-family: 'Plus Jakarta Sans', sans-serif; }
        .mono { font-family: 'Fira Code', monospace; }
        .sidebar-teal { background: linear-gradient(180deg, #0D3B36 0%, #082623 100%); }
        .bento-card { background: #FFFFFF; border: 1px solid #DCE5E1; border-radius: 16px; box-shadow: 0 2px 10px rgba(13, 59, 54, 0.04); }
    </style>
</head>
<body class="min-h-screen flex flex-col lg:flex-row">

    <!-- Left Vertical Forest-Teal Sidebar Navigation -->
    <aside class="sidebar-teal text-[#E6F0ED] w-full lg:w-72 p-6 flex flex-col justify-between shrink-0">
        <div>
            <div class="flex items-center gap-3 mb-8">
                <div class="w-10 h-10 rounded-xl bg-[#D97706] flex items-center justify-center font-extrabold text-white text-lg">NE</div>
                <div>
                    <h1 class="font-bold text-lg leading-tight">NusantaraEdu</h1>
                    <span class="text-xs text-emerald-300 mono">IAAS CLOUD PORTAL</span>
                </div>
            </div>

            <nav class="space-y-2 text-sm font-semibold">
                <a href="#overview" class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl bg-white/10 text-white">
                    <span>[01]</span> Bento Gradebook & Lab
                </a>
                <a href="#quizSection" class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl hover:bg-white/5 text-emerald-100/80">
                    <span>[02]</span> Live Quiz & EFS Upload
                </a>
                <a href="#ledgerSection" class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl hover:bg-white/5 text-emerald-100/80">
                    <span>[03]</span> RDS Submissions Ledger
                </a>
            </nav>
        </div>

        <!-- Live EC2 Node Telemetry Panel -->
        <div class="mt-8 bg-black/25 border border-white/10 rounded-xl p-4 text-xs space-y-2 mono">
            <div class="text-amber-400 font-bold">INSTANCE TELEMETRY</div>
            <div class="flex justify-between"><span>EC2 Host:</span> <span class="text-white">{{ hostname }}</span></div>
            <div class="flex justify-between"><span>App Ver:</span> <span class="text-emerald-300">v{{ version }}</span></div>
            <div class="flex justify-between"><span>DB Engine:</span> <span class="text-sky-300">{{ db_mode }}</span></div>
            <div class="text-[11px] text-emerald-200/70 pt-1 border-t border-white/10">EFS Mount: {{ efs_dir }}</div>
        </div>
    </aside>

    <!-- Main Bento Workspace -->
    <main class="flex-1 p-5 sm:p-8 max-w-6xl mx-auto w-full space-y-6" id="overview">
        <!-- Top Greeting & Load Balancer Indicator -->
        <header class="bento-card p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
                <span class="inline-block px-2.5 py-1 text-xs font-bold mono rounded-md bg-emerald-100 text-emerald-900 mb-2">
                    AUTO SCALING GROUP + ALB + AMAZON EFS + RDS MYSQL
                </span>
                <h2 class="text-2xl font-extrabold text-[#0D3B36]">Cloud Engineering Certification Portal</h2>
                <p class="text-sm text-slate-500">Refresh the page to observe ALB distributing requests across healthy EC2 Auto Scaling nodes while sharing EFS files.</p>
            </div>
            <button onclick="loadSubmissions()" class="px-4 py-2.5 bg-[#0D3B36] hover:bg-[#13524B] text-white text-sm font-bold rounded-xl shrink-0">
                Refresh EC2 & RDS State
            </button>
        </header>

        <!-- Bento Stat Row -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div class="bento-card p-5">
                <div class="text-xs font-bold text-slate-400 mono">SERVING EC2 INSTANCE</div>
                <div id="statHost" class="text-lg font-extrabold text-[#0D3B36] mt-1 mono">{{ hostname }}</div>
                <div class="text-xs text-emerald-600 mt-1 font-semibold">Health Check /health: 200 OK</div>
            </div>
            <div class="bento-card p-5">
                <div class="text-xs font-bold text-slate-400 mono">TOTAL EXAM SUBMISSIONS</div>
                <div id="statTotal" class="text-3xl font-extrabold text-[#D97706] mt-1">0</div>
                <div class="text-xs text-slate-500 mt-1">Persisted in Amazon RDS MySQL</div>
            </div>
            <div class="bento-card p-5">
                <div class="text-xs font-bold text-slate-400 mono">SHARED EFS ARTIFACTS</div>
                <div id="statEfsCount" class="text-3xl font-extrabold text-[#0D3B36] mt-1">{{ efs_files|length }}</div>
                <div class="text-xs text-slate-500 mt-1">Accessible by every ASG instance</div>
            </div>
        </div>

        <!-- Quiz Submission + EFS Shared File Upload Grid -->
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-6" id="quizSection">
            <!-- Left 7 Cols: Submit Quiz & Artifact to EFS + RDS -->
            <div class="lg:col-span-7 bento-card p-6">
                <h3 class="text-lg font-bold text-[#0D3B36] mb-1">Submit Practical Assessment & Upload Lab Proof</h3>
                <p class="text-xs text-slate-500 mb-4">Scores go to <b>Amazon RDS MySQL</b>; uploaded files save directly onto the shared <b>Amazon EFS</b> mount.</p>

                <form id="subForm" onsubmit="event.preventDefault(); submitExam();" class="space-y-4">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-xs font-bold text-slate-600 mb-1">Student Full Name</label>
                            <input id="stName" type="text" required placeholder="e.g. Rina Wijaya"
                                   class="w-full px-3.5 py-2 border border-slate-300 rounded-xl text-sm focus:outline-none focus:border-[#0D3B36]">
                        </div>
                        <div>
                            <label class="block text-xs font-bold text-slate-600 mb-1">Academic Email</label>
                            <input id="stEmail" type="email" required placeholder="rina@smk.sch.id"
                                   class="w-full px-3.5 py-2 border border-slate-300 rounded-xl text-sm focus:outline-none focus:border-[#0D3B36]">
                        </div>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-xs font-bold text-slate-600 mb-1">Certification Module</label>
                            <select id="stModule" class="w-full px-3.5 py-2 border border-slate-300 rounded-xl text-sm bg-white">
                                <option value="AWS-IAAS-101">AWS-IAAS-101 (VPC & EC2)</option>
                                <option value="AWS-ASG-202">AWS-ASG-202 (Auto Scaling)</option>
                                <option value="AWS-EFS-303">AWS-EFS-303 (Shared Storage)</option>
                            </select>
                        </div>
                        <div>
                            <label class="block text-xs font-bold text-slate-600 mb-1">Practical Score (0 - 100)</label>
                            <input id="stScore" type="number" min="0" max="100" value="94" required
                                   class="w-full px-3.5 py-2 border border-slate-300 rounded-xl text-sm">
                        </div>
                    </div>

                    <div>
                        <label class="block text-xs font-bold text-slate-600 mb-1">Upload Screenshot / Lab Artifact (Stored on Amazon EFS)</label>
                        <input id="stFile" type="file"
                               class="w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:font-bold file:bg-amber-100 file:text-amber-900 hover:file:bg-amber-200">
                    </div>

                    <button id="submitBtn" type="submit"
                            class="w-full py-2.5 bg-[#D97706] hover:bg-[#B45309] text-white font-bold rounded-xl text-sm transition">
                        Save Grade to RDS & Upload File to EFS
                    </button>
                </form>
            </div>

            <!-- Right 5 Cols: Shared Amazon EFS Browser -->
            <div class="lg:col-span-5 bento-card p-6 flex flex-col">
                <h3 class="text-lg font-bold text-[#0D3B36] mb-1">Shared Amazon EFS File Browser</h3>
                <p class="text-xs text-slate-500 mb-4">Files uploaded on one EC2 node are immediately visible on all other instances.</p>
                <div id="efsList" class="space-y-2 flex-1 overflow-y-auto max-h-60">
                    <div class="text-xs text-slate-400 mono">Scanning EFS mount...</div>
                </div>
            </div>
        </div>

        <!-- RDS Ledger Table -->
        <section class="bento-card p-6" id="ledgerSection">
            <h3 class="text-lg font-bold text-[#0D3B36] mb-3">Live Gradebook Ledger (Amazon RDS MySQL)</h3>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse text-sm">
                    <thead>
                        <tr class="border-b border-slate-200 text-xs text-slate-500 mono">
                            <th class="py-2 pr-4">ID</th>
                            <th class="py-2 pr-4">Student</th>
                            <th class="py-2 pr-4">Module</th>
                            <th class="py-2 pr-4">Score</th>
                            <th class="py-2 pr-4">Status</th>
                            <th class="py-2 pr-4">EFS File</th>
                            <th class="py-2">Served By EC2</th>
                        </tr>
                    </thead>
                    <tbody id="ledgerBody" class="divide-y divide-slate-100"></tbody>
                </table>
            </div>
        </section>
    </main>

<script>
async function submitExam() {
    const btn = document.getElementById("submitBtn");
    btn.disabled = true;
    btn.innerText = "Saving to RDS & EFS...";

    const formData = new FormData();
    formData.append("student_name", document.getElementById("stName").value);
    formData.append("student_email", document.getElementById("stEmail").value);
    formData.append("module_code", document.getElementById("stModule").value);
    formData.append("score_pct", document.getElementById("stScore").value);
    const fileInput = document.getElementById("stFile");
    if (fileInput.files.length > 0) {
        formData.append("assignment_file", fileInput.files[0]);
    }

    try {
        const res = await fetch("/api/submissions", { method: "POST", body: formData });
        if (res.ok) {
            document.getElementById("stName").value = "";
            document.getElementById("stEmail").value = "";
            document.getElementById("stFile").value = "";
            loadSubmissions();
        } else {
            alert("Submission failed.");
        }
    } finally {
        btn.disabled = false;
        btn.innerText = "Save Grade to RDS & Upload File to EFS";
    }
}

async function loadSubmissions() {
    const res = await fetch("/api/submissions");
    const data = await res.json();
    document.getElementById("statHost").innerText = data.ec2_host;
    document.getElementById("statTotal").innerText = data.submissions.length;
    document.getElementById("statEfsCount").innerText = (data.efs_files || []).length;

    const efsBox = document.getElementById("efsList");
    if (!data.efs_files || data.efs_files.length === 0) {
        efsBox.innerHTML = '<div class="text-xs text-slate-400 border border-dashed border-slate-300 rounded-xl p-4 text-center">No files uploaded to EFS yet.</div>';
    } else {
        efsBox.innerHTML = data.efs_files.map(fn => `
            <a href="/efs/${encodeURIComponent(fn)}" target="_blank"
               class="flex justify-between items-center p-2.5 rounded-xl bg-[#F2F5F3] hover:bg-emerald-50 border border-slate-200 text-xs mono">
                <span class="font-semibold text-[#0D3B36] truncate">${fn}</span>
                <span class="text-amber-700 font-bold">Download</span>
            </a>
        `).join("");
    }

    const tbody = document.getElementById("ledgerBody");
    tbody.innerHTML = data.submissions.map(s => `
        <tr>
            <td class="py-2.5 pr-4 mono text-xs font-bold text-[#0D3B36]">${s.submission_id}</td>
            <td class="py-2.5 pr-4 font-semibold">${s.student_name}</td>
            <td class="py-2.5 pr-4 mono text-xs">${s.module_code}</td>
            <td class="py-2.5 pr-4 font-bold">${s.score_pct}%</td>
            <td class="py-2.5 pr-4"><span class="px-2 py-0.5 rounded text-xs font-bold ${s.grade_status === 'PASSED' ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'}">${s.grade_status}</span></td>
            <td class="py-2.5 pr-4 text-xs mono text-slate-500">${s.attachment_name || '-'}</td>
            <td class="py-2.5 text-xs mono text-amber-700">${s.served_by_ec2}</td>
        </tr>
    `).join("");
}

window.onload = loadSubmissions;
</script>
</body>
</html>
'''
    with open(SRC_DIR / "templates" / "index.html", "w", encoding="utf-8") as f:
        f.write(index_html)

    # 1.6 Requirements & PyTest Unit Tests
    with open(SRC_DIR / "requirements.txt", "w", encoding="utf-8") as f:
        f.write("Flask==3.0.3\ngunicorn==22.0.0\nPyMySQL==1.1.1\npytest==8.2.2\npytest-cov==5.0.0\nflake8==7.1.0\n")

    test_py = '''import pytest
from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_home(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"NusantaraEdu" in res.data

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "healthy"

def test_create_submission(client):
    res = client.post("/api/submissions", json={
        "student_name": "Budi LKS",
        "student_email": "budi@lks.id",
        "module_code": "AWS-IAAS-101",
        "score_pct": 95
    })
    assert res.status_code == 201
    assert res.get_json()["grade_status"] == "PASSED"

def test_get_submissions(client):
    res = client.get("/api/submissions")
    assert res.status_code == 200
    assert len(res.get_json()["submissions"]) >= 2
'''
    with open(SRC_DIR / "tests" / "test_app.py", "w", encoding="utf-8") as f:
        f.write(test_py)

    print("Assets generated successfully.")

# ==============================================================================
# SECTION 2: HIGH-RESOLUTION ARCHITECTURE DIAGRAM (1800x1150 PILLOW)
# ==============================================================================
def generate_diagram():
    print(f"[2/3] Generating 1800x1150 architecture diagram at: {DIAGRAM_PATH}")
    w, h = 1800, 1150
    img = Image.new("RGB", (w, h), "#0A0F1D")
    draw = ImageDraw.Draw(img)

    def f(name, sz):
        try:
            return ImageFont.truetype(str(FONTS_DIR / name), sz)
        except Exception:
            return ImageFont.load_default()

    f_title, f_sub = f("segoeuib.ttf", 25), f("segoeui.ttf", 13)
    f_hdr, f_cardh = f("segoeuib.ttf", 14), f("segoeuib.ttf", 12)
    f_body, f_mono, f_badge = f("segoeui.ttf", 10.5), f("consola.ttf", 9.5), f("segoeuib.ttf", 11)

    for x in range(0, w, 40):
        draw.line([(x, 0), (x, h)], fill="#111B2E", width=1)
    for y in range(0, h, 40):
        draw.line([(0, y), (w, y)], fill="#111B2E", width=1)

    draw.rectangle([(0, 0), (w, 110)], fill="#0F172A", outline="#1E293B", width=2)
    draw.line([(0, 110), (w, 110)], fill="#10B981", width=3)

    draw.text((45, 20), "LKS CLOUD COMPUTING 2027  -  MODULE 15: HIGH-AVAILABILITY IAAS & GITHUB CI/CD", fill="#38BDF8", font=f_title)
    draw.text((45, 62), "NusantaraEdu Cloud: Multi-AZ VPC, EC2 Auto Scaling, ALB, Amazon EFS, RDS MySQL & GitHub Actions SSM Rollout", fill="#94A3B8", font=f_sub)

    draw.rounded_rectangle([(1455, 22), (1755, 52)], radius=6, fill="#1E3A8A", outline="#3B82F6", width=2)
    draw.text((1475, 29), "DURATION: 5 HOURS (300 MINS)", fill="#93C5FD", font=f_badge)
    draw.rounded_rectangle([(1455, 62), (1755, 92)], radius=6, fill="#065F46", outline="#10B981", width=2)
    draw.text((1495, 69), "TOTAL SCORE: 500 POINTS", fill="#6EE7B7", font=f_badge)

    layers = [
        {"num": "1", "title": "GITHUB CI/CD", "sub": "S3 & AWS SSM Deploy", "color": "#6366F1", "bg": "#0D1326", "x1": 35, "x2": 355,
         "cards": [
             {"title": "GitHub Actions CI", "badge": "deploy.yml", "items": ["• Triggers on push to main", "• Flake8 & PyTest (>80% cov)", "• Zips lms_app artifact", "• Uploads to S3 Releases"]},
             {"title": "Artifact S3 Bucket", "badge": "nusantaraedu-deploy", "items": ["• Stores nusantaraedu-latest.zip", "• SSE-S3 & Versioning ON", "• Pulled by Launch Template", "• Pulled during SSM rollout"]},
             {"title": "AWS SSM RunCommand", "badge": "Zero-SSH Ops", "items": ["• Targets tag Project=NusantaraEdu", "• Extracts code to /opt/", "• Restarts gunicorn systemd", "• No Bastion / Port 22 open"]}
         ]},
        {"num": "2", "title": "VPC & INGRESS", "sub": "Multi-AZ Network & ALB", "color": "#EC4899", "bg": "#170E1E", "x1": 385, "x2": 705,
         "cards": [
             {"title": "Dedicated VPC (10.40)", "badge": "Multi-AZ", "items": ["• Public Subnets (AZ-a / AZ-b)", "• Private Subnets (EC2 & RDS)", "• NAT Gateway / Public Egress", "• 3-Tier Security Groups"]},
             {"title": "Application Load Balancer", "badge": "Port 80 HTTP", "items": ["• Internet-facing ALB", "• Cross-zone balancing ON", "• Target Group: Port 8000", "• Health check: /health (15s)"]},
             {"title": "Least Privilege SGs", "badge": "SG Chaining", "items": ["• ALB SG: Port 80 (0.0.0.0/0)", "• EC2 SG: 8000 from ALB SG", "• EFS SG: 2049 from EC2 SG", "• RDS SG: 3306 from EC2 SG"]}
         ]},
        {"num": "3", "title": "COMPUTE & ASG", "sub": "EC2 Auto Scaling Group", "color": "#F59E0B", "bg": "#1A150A", "x1": 735, "x2": 1055,
         "cards": [
             {"title": "EC2 Launch Template", "badge": "AL2023 + t3.micro", "items": ["• Instance Profile: LabInstanceProfile", "• UserData mounts EFS & S3 app", "• Gunicorn systemd port 8000", "• Tag: Project=NusantaraEdu"]},
             {"title": "Auto Scaling Group", "badge": "Min 2 / Max 4", "items": ["• Desired Capacity: 2 nodes", "• Multi-AZ distribution (a & b)", "• ELB Health Check Grace: 120s", "• Auto-replaces crashed nodes"]},
             {"title": "Target Tracking Scale", "badge": "CPU >= 60%", "items": ["• Dynamic scale-out policy", "• Warm-up period: 90s", "• Handles exam traffic spikes", "• Verified via stress test"]}
         ]},
        {"num": "4", "title": "SHARED EFS & RDS", "sub": "Persistent Data Tiers", "color": "#10B981", "bg": "#091B16", "x1": 1085, "x2": 1405,
         "cards": [
             {"title": "Amazon EFS Storage", "badge": "Multi-AZ NFSv4", "items": ["• Mount targets in AZ-a & AZ-b", "• Mounted at /mnt/efs/uploads", "• TLS in-transit encryption", "• Shared across all EC2 nodes"]},
             {"title": "Amazon RDS MySQL", "badge": "db.t3.micro", "items": ["• Database: nusantaraedu_db", "• Table: exam_submissions", "• Private DB Subnet Group", "• Automated 1-day backups"]},
             {"title": "High-Speed Persistence", "badge": "ACID + Shared", "items": ["• Grade scores saved in RDS", "• Proof files stored on EFS", "• Survives EC2 termination", "• Zero local-disk state"]}
         ]},
        {"num": "5", "title": "NORDIC LMS & OPS", "sub": "Live Web & CloudWatch", "color": "#3B82F6", "bg": "#0B1528", "x1": 1435, "x2": 1765,
         "cards": [
             {"title": "NusantaraEdu Portal", "badge": "Nordic-Sage UI", "items": ["• Forest-teal sidebar & Bento", "• Interactive grade submission", "• Live EFS file downloader", "• Displays serving EC2 host"]},
             {"title": "CloudWatch Alarms", "badge": "SNS Notifications", "items": ["• High CPU Alarm (>60%)", "• ALB UnHealthyHostCount >= 1", "• SNS Alert topic notifications", "• SSM Session Manager audit"]},
             {"title": "Operational Dashboard", "badge": "NusantaraEdu-Ops", "items": ["• ALB RequestCount & 2XX/5XX", "• ASG GroupInServiceInstances", "• RDS DatabaseConnections", "• EFS ClientConnections"]}
         ]}
    ]

    y_top, y_bot = 135, 1095
    for layer in layers:
        x1, x2, col = layer["x1"], layer["x2"], layer["color"]
        draw.rounded_rectangle([(x1, y_top), (x2, y_bot)], radius=10, fill=layer["bg"], outline=col, width=2)
        draw.rounded_rectangle([(x1 + 6, y_top + 6), (x2 - 6, y_top + 62)], radius=6, fill="#0F172A", outline=col, width=1)
        draw.rounded_rectangle([(x1 + 12, y_top + 14), (x1 + 42, y_top + 48)], radius=4, fill=col)
        draw.text((x1 + 22, y_top + 20), layer["num"], fill="#FFFFFF", font=f_hdr)
        draw.text((x1 + 52, y_top + 16), layer["title"], fill="#F8FAFC", font=f_hdr)
        draw.text((x1 + 52, y_top + 38), layer["sub"], fill="#94A3B8", font=f_body)

        cy, ch, gap = y_top + 76, 278, 18
        for card in layer["cards"]:
            draw.rounded_rectangle([(x1 + 12, cy), (x2 - 12, cy + ch)], radius=8, fill="#111827", outline="#1F2937", width=1)
            draw.line([(x1 + 12, cy + 34), (x2 - 12, cy + 34)], fill="#1F2937", width=1)
            draw.text((x1 + 22, cy + 10), card["title"], fill="#E2E8F0", font=f_cardh)
            tw = draw.textlength(card["badge"], font=f_mono)
            bx1, bx2 = x2 - 24 - tw - 12, x2 - 24
            draw.rounded_rectangle([(bx1, cy + 7), (bx2, cy + 26)], radius=4, fill="#1E293B", outline=col, width=1)
            draw.text((bx1 + 6, cy + 11), card["badge"], fill=col, font=f_mono)
            iy = cy + 48
            for item in card["items"]:
                draw.text((x1 + 24, iy), item, fill="#CBD5E1", font=f_body)
                iy += 53
            cy += ch + gap

    def draw_arrow(x_start, x_end, y_pos, label, color="#38BDF8"):
        draw.line([(x_start, y_pos), (x_end, y_pos)], fill=color, width=2)
        draw.polygon([(x_end, y_pos), (x_end - 8, y_pos - 4), (x_end - 8, y_pos + 4)], fill=color)
        tw = draw.textlength(label, font=f_mono)
        mx = (x_start + x_end) / 2
        draw.rounded_rectangle([(mx - tw/2 - 4, y_pos - 16), (mx + tw/2 + 4, y_pos - 3)], radius=3, fill="#0F172A", outline=color, width=1)
        draw.text((mx - tw/2, y_pos - 14), label, fill=color, font=f_mono)

    draw_arrow(355, 385, 270, "SSM deploy", "#6366F1")
    draw_arrow(705, 735, 270, "ALB 8000", "#EC4899")
    draw_arrow(1055, 1085, 270, "NFS & SQL", "#F59E0B")
    draw_arrow(1405, 1435, 270, "metrics", "#10B981")

    draw.rounded_rectangle([(35, 1105), (1765, 1138)], radius=4, fill="#0F172A", outline="#334155", width=1)
    draw.text((45, 1115), "IAAS HA + GITHUB CI/CD: Git Push -> GitHub Actions -> S3 + SSM Rollout -> Multi-AZ ALB -> EC2 Auto Scaling Group -> Shared Amazon EFS + RDS MySQL", fill="#38BDF8", font=f_mono)

    img.save(str(DIAGRAM_PATH), quality=95)
    print("Architecture diagram generated successfully.")

# ==============================================================================
# SECTION 3: STANDALONE EXAM PDF GENERATOR (REPORTLAB)
# ==============================================================================
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, total_pages):
        self.saveState()
        pw, ph = A4
        if self._pageNumber > 1:
            self.setStrokeColor(HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(1.6 * cm, ph - 1.2 * cm, pw - 1.6 * cm, ph - 1.2 * cm)
            self.setFillColor(HexColor("#0284C7"))
            self.rect(1.6 * cm, ph - 1.15 * cm, 4, 8, fill=True, stroke=False)
            self.setFont("SGB", 8.5)
            self.drawString(1.6 * cm + 8, ph - 1.12 * cm, "Modul LKS Cloud Computing 2027 (Marathon)")
            self.setFont("SG", 8)
            self.setFillColor(HexColor("#475569"))
            self.drawRightString(pw - 1.6 * cm, ph - 1.12 * cm, "NusantaraEdu Cloud — High-Availability IaaS & GitHub CI/CD")
        self.setStrokeColor(HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(1.6 * cm, 1.25 * cm, pw - 1.6 * cm, 1.25 * cm)
        self.setFont("SG", 8)
        self.setFillColor(HexColor("#94A3B8"))
        self.drawString(1.6 * cm, 0.85 * cm, "Training Document — Not Official LKS Exam | Do Not Distribute")
        self.drawRightString(pw - 1.6 * cm, 0.85 * cm, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()

def build_pdf():
    print(f"[3/3] Building standalone exam PDF at: {PDF_OUTPUT}")
    doc = SimpleDocTemplate(str(PDF_OUTPUT), pagesize=A4, topMargin=1.4*cm, bottomMargin=1.4*cm, leftMargin=1.6*cm, rightMargin=1.6*cm)
    pw = A4[0] - 3.2 * cm
    story = []

    CN, CV, CGR, CGRL, CWH, CTX, CGRY, CDKBG, CDKTX = "#0F172A", "#7C3AED", "#059669", "#ECFDF5", "#FFFFFF", "#1E293B", "#F1F5F9", "#0F172A", "#34D399"

    def ps(name, font="SG", size=9.5, color=CTX, leading=14, align=TA_LEFT, sb=0, sa=3, li=0):
        return ParagraphStyle(name, fontName=font, fontSize=size, textColor=HexColor(color), leading=leading, alignment=align, spaceBefore=sb, spaceAfter=sa, leftIndent=li)

    S_BODYJ = ps("bodyj", align=TA_JUSTIFY)
    S_H2 = ps("h2", font="SGB", size=11, color=CWH, leading=16, align=TA_CENTER)
    S_TASK = ps("task", font="SGB", size=10, color=CWH, leading=15)
    S_SPEC = ps("spec", size=8.5, color=CTX, leading=12)
    S_SPECH = ps("spech", font="SGB", size=8.5, color=CWH, leading=12, align=TA_CENTER)

    def banner(text, fill):
        t = Table([[Paragraph(text, S_H2)]], colWidths=[pw])
        t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), HexColor(fill)), ("TOPPADDING",(0,0),(-1,-1),8), ("BOTTOMPADDING",(0,0),(-1,-1),8), ("LEFTPADDING",(0,0),(-1,-1),12), ("RIGHTPADDING",(0,0),(-1,-1),12)]))
        return t

    def code_box(code_lines):
        text = "<br/>".join(line.replace(" ", "&nbsp;").replace("<", "&lt;").replace(">", "&gt;") for line in code_lines)
        p = Paragraph(text, ps("codeinner", font="CON", size=8.1, color=CDKTX, leading=12.5))
        t = Table([[p]], colWidths=[pw])
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor(CDKBG)), ("TOPPADDING",(0,0),(-1,-1),8), ("BOTTOMPADDING",(0,0),(-1,-1),8), ("LEFTPADDING",(0,0),(-1,-1),12), ("RIGHTPADDING",(0,0),(-1,-1),12), ("BOX",(0,0),(-1,-1),1,HexColor("#10B981"))]))
        return t

    def spec_table(headers, rows, col_ratios=None):
        col_ratios = col_ratios or [1/len(headers)]*len(headers)
        col_w = [pw * r for r in col_ratios]
        data = [[Paragraph(h, S_SPECH) for h in headers]] + [[Paragraph(str(c), S_SPEC) for c in r] for r in rows]
        t = Table(data, colWidths=col_w, repeatRows=1)
        sty = TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor(CN)), ("GRID",(0,0),(-1,-1),0.4,HexColor("#94A3B8")), ("VALIGN",(0,0),(-1,-1),"TOP"), ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4), ("LEFTPADDING",(0,0),(-1,-1),5), ("RIGHTPADDING",(0,0),(-1,-1),5)])
        for i in range(1, len(data)):
            if i % 2 == 0:
                sty.add("BACKGROUND", (0, i), (-1, i), HexColor(CGRY))
        t.setStyle(sty)
        return t

    def task_header(num, title, points):
        hdr = Table([[Paragraph(f"TASK {num}  —  {title}", S_TASK), Paragraph(f"{points} pts", ps("pts", font="SGB", size=10, color=CWH, align=TA_RIGHT))]], colWidths=[pw*0.82, pw*0.18])
        hdr.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor(CV)), ("LEFTPADDING",(0,0),(-1,-1),10), ("RIGHTPADDING",(0,0),(-1,-1),10), ("TOPPADDING",(0,0),(-1,-1),6), ("BOTTOMPADDING",(0,0),(-1,-1),6)]))
        return hdr

    def svc_badge(services_str):
        t = Table([[Paragraph(f"<font name='CON' color='#059669'><b>AWS SERVICES:</b> {services_str}</font>", ps("svcb", font="CON", size=8.3, color="#059669"))]], colWidths=[pw])
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor("#ECFDF5")), ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4), ("LEFTPADDING",(0,0),(-1,-1),8), ("RIGHTPADDING",(0,0),(-1,-1),8), ("LINEBELOW",(0,0),(-1,-1),0.5,HexColor("#A7F3D0"))]))
        return t

    def sp(h=8):
        return Spacer(1, h)

    # HEADER
    t_header = Table([
        [Paragraph("LKS CLOUD COMPUTING 2027", ps("h_sub", font="SGB", size=11, color="#38BDF8", align=TA_CENTER))],
        [Paragraph("MARATHON MODULE 15: HIGH-AVAILABILITY IAAS & GITHUB CI/CD", ps("h_main", font="SGB", size=14.2, color=CWH, align=TA_CENTER, leading=19))],
        [Paragraph("NusantaraEdu Cloud: Multi-AZ VPC, EC2 Auto Scaling, ALB, Amazon EFS, RDS MySQL & GitHub Actions SSM Rollout", ps("h_desc", font="SGI", size=9, color="#94A3B8", align=TA_CENTER, leading=13))],
    ], colWidths=[pw])
    t_header.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor(CN)), ("TOPPADDING",(0,0),(-1,-1),9), ("BOTTOMPADDING",(0,0),(-1,-1),9)]))
    story += [t_header, sp(5)]

    t_meta = Table([[
        Paragraph("<b>Scenario:</b> NusantaraEdu LMS", ps("m1", size=8.3)),
        Paragraph("<b>Region:</b> us-east-1", ps("m2", size=8.3)),
        Paragraph("<b>IAM Profile:</b> LabInstanceProfile", ps("m3", size=8.3)),
        Paragraph("<b>Duration:</b> 5 Hours (300 Mins)", ps("m4", size=8.3)),
        Paragraph("<b>Points:</b> 500 Pts", ps("m5", font="SGB", size=8.5, color="#0284C7", align=TA_RIGHT))
    ]], colWidths=[pw*0.25, pw*0.14, pw*0.23, pw*0.23, pw*0.15])
    t_meta.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor(CGRY)), ("GRID",(0,0),(-1,-1),0.4,HexColor("#CBD5E1")), ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4), ("LEFTPADDING",(0,0),(-1,-1),5), ("RIGHTPADDING",(0,0),(-1,-1),5)]))
    story += [t_meta, sp(8)]

    story += [
        banner("1. EXECUTIVE SUMMARY & ENTERPRISE SCENARIO", "#0284C7"), sp(5),
        Paragraph("<b>NusantaraEdu Cloud</b> operates a nationwide vocational examination and Learning Management System (LMS) serving 100,000+ students across Indonesia. During national exam windows, traffic surges 10x and uploaded lab evidence files must remain accessible across every backend server without single points of failure. Your mission is to engineer a resilient <b>Infrastructure as a Service (IaaS)</b> platform via AWS Console & CLI, paired with automated <b>GitHub Actions + AWS SSM Run Command</b> deployments.", S_BODYJ),
        sp(8),
        banner("2. END-TO-END IAAS & CI/CD ARCHITECTURE", "#0284C7"), sp(5),
    ]
    if DIAGRAM_PATH.exists():
        story += [RLImage(str(DIAGRAM_PATH), width=pw, height=pw * 0.638), sp(8)]

    story += [banner("3. DETAILED EXAM TASKS & SPECIFICATIONS (500 POINTS)", "#0284C7"), sp(6)]

    tasks = [
        ("1", "Multi-AZ VPC Networking & Four-Tier Security Groups", 50, "Amazon VPC | Subnets (Public & Private) | Security Group Chaining",
         "Construct a highly available VPC across <font name='CON'>us-east-1a</font> and <font name='CON'>us-east-1b</font> with strict least-privilege Security Group chaining:",
         [["Resource", "Required Configuration"],
          ["VPC: nusantaraedu-vpc", "CIDR: 10.40.0.0/16 | DNS Hostnames & Support: Enabled | IGW attached"],
          ["Subnets (4)", "Public 1 & 2 (10.40.1.0/24, 10.40.2.0/24) | Private 1 & 2 (10.40.11.0/24, 10.40.12.0/24)"],
          ["Security Groups", "ALB SG: Port 80 (0.0.0.0/0) | EC2 SG: Port 8000 from ALB SG | EFS SG: TCP 2049 from EC2 SG | RDS SG: TCP 3306 from EC2 SG"]], None),

        ("2", "Amazon S3 Release Artifacts Bucket & GitHub Repository Setup", 45, "Amazon S3 | GitHub | GitHub Secrets & Variables",
         "Create an S3 release bucket and push the project to GitHub so GitHub Actions can automate testing and S3 artifact packaging:",
         [["Component", "Required Configuration"],
          ["S3 Bucket", "nusantaraedu-deploy-<account-id> | Versioning: ON | SSE-S3: Enabled"],
          ["GitHub Secrets & Vars", "Secrets: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN | Var: DEPLOY_BUCKET"]],
         ["git init && git add . && git commit -m 'feat: NusantaraEdu IaaS LMS'", "git branch -M main && git remote add origin https://github.com/<USER>/nusantaraedu-iaas.git", "git push -u origin main"]),

        ("3", "Shared Multi-AZ Storage with Amazon EFS", 50, "Amazon EFS | Mount Targets (AZ-a & AZ-b) | TLS In-Transit",
         "Provision a Regional Amazon EFS file system so uploaded student files are instantly accessible by every EC2 instance in the Auto Scaling Group:",
         [["EFS Setting", "Required Value"],
          ["File System Name", "nusantaraedu-shared-efs | Performance: General Purpose | Throughput: Bursting"],
          ["Mount Targets", "Public/Private Subnets in us-east-1a and us-east-1b | Security Group: EFS SG (TCP 2049)"]], None),

        ("4", "Amazon RDS MySQL Database Provisioning & Schema Initialization", 55, "Amazon RDS MySQL | Private DB Subnet Group | SQL DDL",
         "Deploy a private MySQL database instance and initialize the gradebook table using <font name='CON'>sql/nusantaraedu_schema.sql</font>:",
         [["RDS Parameter", "Required Configuration"],
          ["DB Instance", "nusantaraedu-mysql-db | Engine: MySQL 8.0 | Class: db.t3.micro | Storage: 20 GB gp3"],
          ["Credentials & Network", "DB Name: nusantaraedu_db | User: eduadmin | Private Subnets | Public Access: No | SG: RDS SG"]], None),

        ("5", "Application Load Balancer & Health Check Target Group", 45, "Application Load Balancer | Target Group (Port 8000)",
         "Provision an internet-facing ALB forwarding HTTP Port 80 requests across healthy EC2 targets:",
         [["ALB Component", "Required Configuration"],
          ["Load Balancer", "nusantaraedu-alb | Scheme: Internet-facing | Subnets: Public 1 & 2 | SG: ALB SG"],
          ["Target Group", "nusantaraedu-tg | Type: Instances | Port: 8000 | Health check: /health (matcher 200, interval 15s)"]], None),

        ("6", "EC2 Launch Template with Bootstrap UserData & LabInstanceProfile", 55, "Amazon EC2 Launch Template | Amazon Linux 2023 | Systemd",
         "Create Launch Template <font name='CON'>nusantaraedu-lt</font> using <font name='CON'>scripts/userdata.sh</font> (mount EFS, pull app from S3, start Gunicorn systemd on Port 8000):",
         [["Launch Template Field", "Required Configuration"],
          ["AMI & Instance Type", "Amazon Linux 2023 | t3.micro | Key pair: Optional (managed via AWS SSM)"],
          ["IAM Instance Profile", "LabInstanceProfile (Mandatory for S3, EFS & SSM access in Learner Lab)"],
          ["Resource Tags", "Key: Project | Value: NusantaraEdu (Used by SSM Run Command target selector)"]], None),

        ("7", "EC2 Auto Scaling Group & Target Tracking Scaling Policy", 55, "EC2 Auto Scaling | Multi-AZ | Target Tracking CPU 60%",
         "Create Auto Scaling Group <font name='CON'>nusantaraedu-asg</font> linked to <font name='CON'>nusantaraedu-alb</font> Target Group:",
         [["ASG Parameter", "Required Configuration"],
          ["Capacity Limits", "Min: 2 | Desired: 2 | Max: 4 | Health Check: ELB (Grace period: 120s)"],
          ["Scaling Policy", "Target Tracking: Average CPU Utilization = 60% | Instance warm-up: 90s"]], None),

        ("8", "Zero-SSH Management & GitHub Actions SSM Rolling Deployment", 55, "GitHub Actions | AWS Systems Manager (SSM) Run Command",
         "Verify that pushing code to GitHub triggers <font name='CON'>.github/workflows/deploy.yml</font>, passes PyTest, uploads the release ZIP to S3, and executes SSM Run Command across all tagged EC2 nodes without SSH:",
         [["CI/CD Stage", "Verification"],
          ["GitHub Actions CI", "Flake8 + PyTest (>80% coverage) pass cleanly"],
          ["AWS SSM CD Rollout", "aws ssm send-command updates /opt/nusantaraedu & restarts nusantaraedu.service"]], None),

        ("9", "Live Browser LMS Testing, EFS Cross-Node File Sharing & Failover", 50, "Live Browser UI | EFS Cross-Instance Proof | RDS MySQL",
         "Open the ALB DNS URL in your browser, submit a student grade + upload a file, refresh multiple times to observe the serving EC2 Hostname change while the uploaded EFS file remains downloadable on every node, and terminate one EC2 instance to verify ASG self-healing.",
         [["Test", "Expected Result"],
          ["Grade & File Upload", "Grade appears in RDS table; uploaded file appears in Shared EFS File Browser across all nodes"],
          ["EC2 Self-Healing", "Terminating 1 instance triggers ASG automatic replacement back to 2 Healthy targets"]], None),

        ("10", "CloudWatch IaaS Operations Dashboard & Alarms", 40, "CloudWatch Dashboard | CPU & Unhealthy Target Alarms | SNS",
         "Build <font name='CON'>NusantaraEdu-Ops</font> dashboard with ALB RequestCount, ASG GroupInServiceInstances, RDS DatabaseConnections, and configure SNS alarms on UnHealthyHostCount >= 1.",
         [["Component", "Configuration"],
          ["Dashboard & Alarms", "NusantaraEdu-Ops (4 widgets) + SNS Alarm on ALB UnHealthyHostCount >= 1"]], None)
    ]

    for num, title, pts, svcs, desc, tbl_rows, code in tasks:
        block = [task_header(num, title, pts), svc_badge(svcs), sp(4), Paragraph(desc, S_BODYJ), sp(4)]
        if tbl_rows:
            block += [spec_table(tbl_rows[0], tbl_rows[1:], [0.34, 0.66]), sp(4)]
        if code:
            block += [code_box(code), sp(4)]
        block.append(sp(4))
        story.append(KeepTogether(block[:3]))
        story += block[3:]

    # RUBRIC
    story += [banner("4. DETAILED EVALUATION RUBRIC (500 POINTS)", CGR), sp(5)]
    def rp(txt, bold=False, center=False):
        return Paragraph(txt, ParagraphStyle("rp", fontName=("SGB" if bold else "SG"), fontSize=7.5, leading=10.5, alignment=(TA_CENTER if center else TA_LEFT), leftIndent=2, rightIndent=2))

    rubric = [
        [Paragraph("<b>Criterion</b>", S_SPECH), Paragraph("<b>Full Credit</b>", S_SPECH), Paragraph("<b>Partial (50%)</b>", S_SPECH), Paragraph("<b>No Credit</b>", S_SPECH), Paragraph("<b>Pts</b>", S_SPECH)],
        [rp("T1: Multi-AZ VPC & SGs", True), rp("VPC 10.40.0.0/16, 4 subnets, 4 chained SGs configured"), rp("VPC up, SG chaining incomplete"), rp("No VPC"), rp("50", center=True)],
        [rp("T2: S3 & GitHub Repo", True), rp("S3 release bucket + GitHub repo & 3 AWS secrets set"), rp("Repo pushed, secrets missing"), rp("No GitHub/S3"), rp("45", center=True)],
        [rp("T3: Amazon EFS", True), rp("EFS active with mount targets in both AZs on port 2049"), rp("Single AZ mount target only"), rp("No EFS"), rp("50", center=True)],
        [rp("T4: RDS MySQL", True), rp("Private RDS MySQL running, exam_submissions table seeded"), rp("RDS running, schema missing"), rp("No RDS"), rp("55", center=True)],
        [rp("T5: ALB & Target Group", True), rp("ALB HTTP 80 forwarding to /health TG on port 8000"), rp("ALB up, health check fails"), rp("No ALB"), rp("45", center=True)],
        [rp("T6: Launch Template", True), rp("AL2023 LT, LabInstanceProfile, UserData & Project tag"), rp("LT created without UserData/tag"), rp("No LT"), rp("55", center=True)],
        [rp("T7: Auto Scaling Group", True), rp("ASG Min 2/Max 4, ELB check, Target Tracking CPU 60%"), rp("ASG up without scaling policy"), rp("No ASG"), rp("55", center=True)],
        [rp("T8: GitHub SSM CI/CD", True), rp("GitHub push passes PyTest, uploads S3, SSM updates EC2"), rp("CI passes, SSM rollout fails"), rp("No CI/CD"), rp("55", center=True)],
        [rp("T9: Live LMS & Failover", True), rp("Browser saves RDS, EFS file shared, ASG heals killed node"), rp("Web loads, EFS or healing fails"), rp("Web down"), rp("50", center=True)],
        [rp("T10: CloudWatch Ops", True), rp("NusantaraEdu-Ops dashboard + UnHealthyHostCount alarm"), rp("Dashboard without SNS alarm"), rp("No Ops"), rp("40", center=True)],
        [Paragraph("<b>TOTAL</b>", ps("rtot", font="SGB", size=9, color="#FDE047", align=TA_CENTER)), Paragraph("", ps("e1")), Paragraph("", ps("e2")), Paragraph("", ps("e3")), Paragraph("<b>500</b>", ps("r500", font="SGB", size=9.5, color="#FDE047", align=TA_CENTER))]
    ]
    rub_tbl = Table(rubric, colWidths=[pw*0.17, pw*0.33, pw*0.26, pw*0.16, pw*0.08], repeatRows=1)
    rs = TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor(CGR)), ("BACKGROUND",(0,-1),(-1,-1),HexColor(CN)), ("GRID",(0,0),(-1,-1),0.4,HexColor("#94A3B8")), ("VALIGN",(0,0),(-1,-1),"TOP"), ("TOPPADDING",(0,0),(-1,-1),3), ("BOTTOMPADDING",(0,0),(-1,-1),3), ("LEFTPADDING",(0,0),(-1,-1),4), ("RIGHTPADDING",(0,0),(-1,-1),4)])
    for r in range(1, len(rubric)-1):
        if r % 2 == 0:
            rs.add("BACKGROUND", (0, r), (-1, r), HexColor(CGRL))
    rub_tbl.setStyle(rs)
    story += [rub_tbl, sp(8)]

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF built successfully. File size: {os.path.getsize(PDF_OUTPUT)} bytes")

if __name__ == "__main__":
    generate_assets()
    generate_diagram()
    build_pdf()
