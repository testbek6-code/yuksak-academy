import os
import re
import shutil
import sqlite3
import urllib.request
import urllib.parse
import json
import time
import sys
import uuid
import secrets
import hmac
import hashlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps
from flask import Flask, render_template, request, Response, send_from_directory, redirect, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '..', '.env'))

# Add parent directory to import bot module
sys.path.append(os.path.abspath(os.path.join(BASE_DIR, '..')))
from bot import get_ai_resp

try:
    from .homework_seed import HOMEWORK_SETS, HOMEWORK_QUESTIONS, EXTRA_FINAL_EXAM_QUESTIONS
except ImportError:
    from homework_seed import HOMEWORK_SETS, HOMEWORK_QUESTIONS, EXTRA_FINAL_EXAM_QUESTIONS

EXAM_PASS_POINTS = 400
EXAM_MAX_POINTS = 1000

def compute_level_info(pts):
    """Map student rating points (0..1000+ XP scale) to a human-readable Level."""
    pts = int(pts or 0)
    if pts >= 1000:
        return {
            "level": 6, "label_ru": "Уровень 6 — Отличник",
            "label_uz": "6-daraja — A'lochi", "label_en": "Level 6 — Master",
            "color": "#059669", "next_target": 1000, "progress_pct": 100
        }
    if pts >= 800:
        return {
            "level": 5, "label_ru": "Уровень 5 — Продвинутый",
            "label_uz": "5-daraja — Ilg'or", "label_en": "Level 5 — Advanced",
            "color": "#2563eb", "next_target": 1000, "progress_pct": round((pts / 1000) * 100)
        }
    if pts >= 600:
        return {
            "level": 4, "label_ru": "Уровень 4 — Хорошист",
            "label_uz": "4-daraja — Yaxshi", "label_en": "Level 4 — Good",
            "color": "#7c3aed", "next_target": 800, "progress_pct": round((pts / 1000) * 100)
        }
    if pts >= 400:
        return {
            "level": 3, "label_ru": "Уровень 3 — Допуск к экзамену",
            "label_uz": "3-daraja — Imtihonga ruxsat", "label_en": "Level 3 — Qualified",
            "color": "#0d9488", "next_target": 600, "progress_pct": round((pts / 1000) * 100)
        }
    if pts >= 200:
        return {
            "level": 2, "label_ru": "Уровень 2 — Ученик",
            "label_uz": "2-daraja — O'quvchi", "label_en": "Level 2 — Learner",
            "color": "#d97706", "next_target": 400, "progress_pct": round((pts / 1000) * 100)
        }
    return {
        "level": 1, "label_ru": "Уровень 1 — Новичок",
        "label_uz": "1-daraja — Boshlang'ich", "label_en": "Level 1 — Beginner",
        "color": "#64748b", "next_target": 200, "progress_pct": round((pts / 1000) * 100)
    }

def evaluate_homework_grade(correct, total):
    """Evaluate homework on the 10-point scale (5+ passes, 9-10 excellent, <5 fail)."""
    total = int(total or 10)
    correct = max(0, min(int(correct or 0), total))
    grade = round((correct / total) * 10) if total > 0 else 0
    passed = (grade >= 5)
    if grade >= 9:
        return grade, passed, "Отлично", "A'lo", "Excellent", "#059669"
    if grade >= 7:
        return grade, passed, "Хорошо", "Yaxshi", "Good", "#2563eb"
    if grade >= 5:
        return grade, passed, "Сдал (Норма)", "O'tdi (Normal)", "Passed (Norm)", "#d97706"
    return grade, passed, "Не сдал", "Topshira olmadi", "Failed", "#dc2626"

def evaluate_exam_score(correct, total):
    """Evaluate final exam on the 1000-point scale (400+ pass/norm, 900-1000 excellent, <400 fail)."""
    total = int(total or 10)
    correct = max(0, min(int(correct or 0), total))
    exam_score = round((correct / total) * EXAM_MAX_POINTS) if total > 0 else 0
    grade_10 = round((correct / total) * 10) if total > 0 else 0
    passed = (exam_score >= EXAM_PASS_POINTS)
    if exam_score >= 900:
        return exam_score, grade_10, passed, "Отлично (Максимум 1000!)", "A'lo (Maksimum 1000!)", "Excellent (Top 1000!)", "#059669"
    if exam_score >= 750:
        return exam_score, grade_10, passed, "Очень хорошо", "Juda yaxshi", "Very Good", "#2563eb"
    if exam_score >= 500:
        return exam_score, grade_10, passed, "Хорошо", "Yaxshi", "Good", "#7c3aed"
    if exam_score >= 400:
        return exam_score, grade_10, passed, "Сдал (Норма)", "O'tdi (Normal)", "Passed (Norm)", "#d97706"
    return exam_score, grade_10, passed, "Не сдал", "Topshira olmadi", "Failed", "#dc2626"

from collections import defaultdict
import threading

app = Flask(__name__, static_folder=None, template_folder=os.path.join(BASE_DIR, 'templates'))

ALLOWED_PUBLIC_ROOT_FILES = {
    'style.css',
    'white_theme.css',
    'assistant.css',
    'main.js',
    'sw.js',
    'manifest.json',
}

def safe_user_dict(row):
    if not row:
        return {}
    d = dict(row)
    d.pop('password', None)
    d.pop('ai_history', None)
    return d

REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, '..'))
REPO_RECEIPTS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'receipts')
REPO_VIDEOS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'videos')
REPO_DB_PATH = os.path.join(REPO_ROOT, "yuksak.db")

# Auto-detect Render Persistent Disk (/var/data or DATA_DIR env var)
_env_data_dir = os.getenv("DATA_DIR", "").strip()
if _env_data_dir:
    PERSISTENT_DATA_DIR = _env_data_dir
elif os.name != 'nt' and os.path.isdir('/var/data'):
    PERSISTENT_DATA_DIR = '/var/data'
else:
    PERSISTENT_DATA_DIR = ''

PERSISTENT_STORAGE_ACTIVE = bool(PERSISTENT_DATA_DIR)
IS_RENDER_ENV = bool(os.getenv("RENDER") or os.getenv("RENDER_EXTERNAL_URL"))

def _sync_seed_files(src_dir, dst_dir):
    if not os.path.isdir(src_dir):
        return
    os.makedirs(dst_dir, exist_ok=True)
    for fname in os.listdir(src_dir):
        src_f = os.path.join(src_dir, fname)
        dst_f = os.path.join(dst_dir, fname)
        if os.path.isfile(src_f) and not os.path.exists(dst_f):
            try:
                shutil.copy2(src_f, dst_f)
            except Exception as e:
                print(f"[PERSISTENT SYNC] Failed to copy {fname}: {e}")

if PERSISTENT_DATA_DIR:
    os.makedirs(PERSISTENT_DATA_DIR, exist_ok=True)
    UPLOAD_FOLDER = os.path.join(PERSISTENT_DATA_DIR, 'uploads', 'receipts')
    UPLOAD_VIDEOS_FOLDER = os.path.join(PERSISTENT_DATA_DIR, 'uploads', 'videos')
    _sync_seed_files(REPO_RECEIPTS_FOLDER, UPLOAD_FOLDER)
    _sync_seed_files(REPO_VIDEOS_FOLDER, UPLOAD_VIDEOS_FOLDER)
else:
    UPLOAD_FOLDER = REPO_RECEIPTS_FOLDER
    UPLOAD_VIDEOS_FOLDER = REPO_VIDEOS_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_VIDEOS_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['UPLOAD_VIDEOS_FOLDER'] = UPLOAD_VIDEOS_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1GB video upload support

TELEGRAM_BOT_TOKEN = os.getenv("BOT_TOKEN")

def send_telegram_msg(chat_id, text):
    if not TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {'chat_id': chat_id, 'text': text, 'parse_mode': 'Markdown'}
    try:
        data = urllib.parse.urlencode(payload).encode('utf-8')
        urllib.request.urlopen(url, data=data)
    except Exception as e:
        print(f"Error sending TG message: {e}")

ADMIN_USER = os.getenv("ADMIN_USER", "").strip()
ADMIN_PASS = os.getenv("ADMIN_PASS", "").strip()
ADMIN_KEY = os.getenv("ADMIN_KEY", "").strip()

# Robust DB Path resolution (Persistent Disk -> EXE -> Repo root)
if PERSISTENT_DATA_DIR:
    DB_PATH = os.path.join(PERSISTENT_DATA_DIR, "yuksak.db")
    if not os.path.exists(DB_PATH) and os.path.exists(REPO_DB_PATH):
        try:
            shutil.copy2(REPO_DB_PATH, DB_PATH)
            print(f"[PERSISTENT DB] Seeded {DB_PATH} from repo DB")
        except Exception as e:
            print(f"[PERSISTENT DB] Seed copy failed: {e}")
elif getattr(sys, 'frozen', False):
    exe_dir = os.path.dirname(sys.executable)
    possible_paths = [
        os.path.join(exe_dir, "yuksak.db"),
        os.path.join(os.path.dirname(exe_dir), "yuksak.db"),
        os.path.join(exe_dir, "website", "yuksak.db")
    ]
    DB_PATH = possible_paths[0]
    for path in possible_paths:
        if os.path.exists(path):
            DB_PATH = path
            break
else:
    DB_PATH = REPO_DB_PATH

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    # Ultra High-Performance WAL mode & 256MB Memory Map for 1,000,000+ Concurrency
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA cache_size=-64000;") # 64MB Cache
        conn.execute("PRAGMA temp_store=MEMORY;")
        conn.execute("PRAGMA mmap_size=268435456;") # 256MB Memory Mapping
    except Exception:
        pass
    return conn

# Background Keep-Alive thread to prevent Render free instance from sleeping
import threading

def keep_render_awake():
    while True:
        time.sleep(300) # Ping every 5 minutes
        try:
            url = os.environ.get("RENDER_EXTERNAL_URL", "https://yuksak-academy.onrender.com") + "/ping"
            req = urllib.request.Request(url, headers={'User-Agent': 'KeepAlive/1.0'})
            urllib.request.urlopen(req, timeout=10)
        except Exception:
            pass

threading.Thread(target=keep_render_awake, daemon=True).start()

def init_web_db():
    conn = get_db_connection()
    c = conn.cursor()
    # Check table columns for users
    c.execute("PRAGMA table_info(users)")
    cols = {row[1] for row in c.fetchall()}
    if "password" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN password TEXT DEFAULT ''")
    if "receipt_url" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN receipt_url TEXT DEFAULT ''")
    if "selected_tariff" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN selected_tariff TEXT DEFAULT 'standard'")
    if "extra_ai" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN extra_ai INTEGER DEFAULT 0")
    if "email" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN email TEXT DEFAULT ''")
    if "email_verified" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN email_verified INTEGER DEFAULT 0")
    if "last_activity" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN last_activity TEXT DEFAULT ''")

    # Create settings table if not exists and seed official sender email & director signing key
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('smtp_email', 'yuksakacademy644@gmail.com')")
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('director_secret', ?)", (secrets.token_hex(32),))

    # Create school directors table (each director is strictly bound to one school_id)
    c.execute("""
        CREATE TABLE IF NOT EXISTS directors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            school_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT ''
        )
    """)

    # Create email verification & password recovery codes table
    c.execute("""
        CREATE TABLE IF NOT EXISTS email_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            code TEXT NOT NULL,
            purpose TEXT NOT NULL,
            payload_json TEXT DEFAULT '',
            expires_at INTEGER NOT NULL,
            used INTEGER DEFAULT 0,
            sent_ok INTEGER DEFAULT 0,
            error_msg TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)

    # Create student lesson progress table
    c.execute("""
        CREATE TABLE IF NOT EXISTS user_lesson_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            course_id TEXT NOT NULL,
            lesson_id INTEGER NOT NULL,
            completed INTEGER DEFAULT 1,
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, lesson_id)
        )
    """)

    # Create schools table if not exists
    c.execute("""
        CREATE TABLE IF NOT EXISTS schools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            city TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        )
    """)

    # Create courses table for dynamic courses
    c.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            title_ru TEXT DEFAULT '',
            description TEXT DEFAULT '',
            description_ru TEXT DEFAULT '',
            price INTEGER DEFAULT 60000,
            icon TEXT DEFAULT '🎬',
            badge TEXT DEFAULT 'ONLINE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Ensure image_url and laptop_included columns in courses table
    c.execute("PRAGMA table_info(courses)")
    cols_c = [col[1] for col in c.fetchall()]
    if 'image_url' not in cols_c:
        try:
            c.execute("ALTER TABLE courses ADD COLUMN image_url TEXT DEFAULT ''")
        except:
            pass
    if 'laptop_included' not in cols_c:
        try:
            c.execute("ALTER TABLE courses ADD COLUMN laptop_included INTEGER DEFAULT 1")
        except:
            pass

    # Create lessons table for Admin Lesson & Video Uploader
    c.execute("""
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id TEXT NOT NULL,
            title TEXT NOT NULL,
            duration TEXT DEFAULT '20 min',
            video_url TEXT DEFAULT '',
            summary TEXT DEFAULT '',
            assignment TEXT DEFAULT ''
        )
    """)

    # One-time migration: remove SolidWorks 3D course, its lessons, progress, and uploaded video files
    if not c.execute("SELECT value FROM settings WHERE key = 'migration_remove_3d_course_v1'").fetchone():
        try:
            target_ids = {'3d'}
            try:
                rows = c.execute(
                    "SELECT id FROM courses WHERE LOWER(id) = '3d' OR LOWER(title) LIKE '%solidworks%' OR LOWER(title_ru) LIKE '%solidworks%'"
                ).fetchall()
                for r in rows:
                    if r[0]:
                        target_ids.add(str(r[0]).strip().lower())
            except Exception:
                pass

            for cid in target_ids:
                try:
                    lesson_rows = c.execute(
                        "SELECT video_url FROM lessons WHERE LOWER(course_id) = ?",
                        (cid,)
                    ).fetchall()
                    for lr in lesson_rows:
                        vurl = lr[0] or ''
                        if vurl.startswith('/uploads/videos/'):
                            fname = os.path.basename(vurl)
                            if fname:
                                fpath = os.path.join(UPLOAD_VIDEOS_FOLDER, fname)
                                if os.path.isfile(fpath):
                                    try:
                                        os.remove(fpath)
                                    except Exception:
                                        pass
                except Exception:
                    pass

                for tbl in ('user_lesson_progress', 'course_final_questions', 'lessons'):
                    try:
                        c.execute(f"DELETE FROM {tbl} WHERE LOWER(course_id) = ?", (cid,))
                    except Exception:
                        pass

                try:
                    c.execute("DELETE FROM courses WHERE LOWER(id) = ?", (cid,))
                except Exception:
                    pass

            try:
                c.execute(
                    "DELETE FROM courses WHERE LOWER(title) LIKE '%solidworks%' OR LOWER(title_ru) LIKE '%solidworks%'"
                )
            except Exception:
                pass

            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('migration_remove_3d_course_v1', '1')")
        except Exception as e:
            print(f"[MIGRATION] remove_3d_course_v1 failed: {e}")

    # One-time migration: add English Language course (60,000 UZS) and starter final exam questions
    if not c.execute("SELECT value FROM settings WHERE key = 'migration_add_english_course_v1'").fetchone():
        try:
            c.execute("""
                INSERT OR IGNORE INTO courses
                    (id, title, title_ru, description, description_ru, price, icon, badge, image_url, laptop_included)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                'english',
                'Ingliz Tili Kursi (A1-C1)',
                'Курс английского языка (A1-C1)',
                "Noldan ishonchli darajagacha ingliz tili: grammatika, so'z boyligi, to'g'ri talaffuz va jonli muloqot amaliyoti.",
                'Разговорный английский с нуля до уверенного уровня: грамматика, лексика, произношение и практика общения.',
                60000,
                '🇬🇧',
                'AMALIY',
                'assets/course_english_lang.png',
                1
            ))

            try:
                existing_q = c.execute(
                    "SELECT COUNT(*) FROM course_final_questions WHERE course_id = 'english'"
                ).fetchone()[0]
                if existing_q == 0:
                    english_questions = [
                        ('english', 1,
                         "To'g'ri gapni tanlang: 'She ___ to school every day.'",
                         "Выберите правильный вариант: 'She ___ to school every day.'",
                         'go', 'goes', 'going', 'gone',
                         'go', 'goes', 'going', 'gone', 1),
                        ('english', 2,
                         "'Yesterday I ___ a very interesting book.' — to'g'ri fe'l shaklini toping:",
                         "Выберите правильную форму глагола: 'Yesterday I ___ a very interesting book.'",
                         'readed', 'reads', 'read', 'reading',
                         'readed', 'reads', 'read', 'reading', 2),
                        ('english', 3,
                         "Qaysi predlog to'g'ri? 'We have a meeting ___ Monday.'",
                         "Какой предлог верный? 'We have a meeting ___ Monday.'",
                         'in', 'at', 'on', 'to',
                         'in', 'at', 'on', 'to', 2),
                        ('english', 4,
                         "'How ___ time do we have?' — bo'sh joyni to'ldiring:",
                         "Заполните пропуск: 'How ___ time do we have?'",
                         'many', 'much', 'few', 'some',
                         'many', 'much', 'few', 'some', 1),
                        ('english', 5,
                         "'I have lived in Tashkent ___ 2020.' — to'g'ri so'zni tanlang:",
                         "Выберите правильное слово: 'I have lived in Tashkent ___ 2020.'",
                         'for', 'from', 'since', 'during',
                         'for', 'from', 'since', 'during', 2),
                    ]
                    c.executemany("""
                        INSERT INTO course_final_questions
                            (course_id, q_num, question_uz, question_ru,
                             opt_a_uz, opt_b_uz, opt_c_uz, opt_d_uz,
                             opt_a_ru, opt_b_ru, opt_c_ru, opt_d_ru, correct)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """, english_questions)
            except Exception:
                pass

            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('migration_add_english_course_v1', '1')")
        except Exception as e:
            print(f"[MIGRATION] add_english_course_v1 failed: {e}")

    # Create Russian level test tables
    c.execute("""
        CREATE TABLE IF NOT EXISTS russian_test_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            opt_a TEXT NOT NULL,
            opt_b TEXT NOT NULL,
            opt_c TEXT NOT NULL,
            opt_d TEXT NOT NULL,
            correct_opt INTEGER NOT NULL,
            level TEXT DEFAULT 'A1'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS user_test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            percentage INTEGER NOT NULL,
            level TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)

    # Create Homework & Final Exam results tables
    c.execute("""
        CREATE TABLE IF NOT EXISTS homework_sets (
            id TEXT PRIMARY KEY,
            course_id TEXT NOT NULL,
            hw_order INTEGER NOT NULL,
            title_ru TEXT NOT NULL,
            title_uz TEXT NOT NULL,
            title_en TEXT NOT NULL,
            description_ru TEXT DEFAULT '',
            description_uz TEXT DEFAULT '',
            description_en TEXT DEFAULT '',
            bilet_num INTEGER DEFAULT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS homework_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            set_id TEXT NOT NULL,
            course_id TEXT NOT NULL,
            q_num INTEGER NOT NULL,
            question_uz TEXT NOT NULL,
            question_ru TEXT NOT NULL,
            question_en TEXT DEFAULT '',
            opt_a_uz TEXT NOT NULL,
            opt_b_uz TEXT NOT NULL,
            opt_c_uz TEXT NOT NULL,
            opt_d_uz TEXT NOT NULL,
            opt_a_ru TEXT NOT NULL,
            opt_b_ru TEXT NOT NULL,
            opt_c_ru TEXT NOT NULL,
            opt_d_ru TEXT NOT NULL,
            opt_a_en TEXT DEFAULT '',
            opt_b_en TEXT DEFAULT '',
            opt_c_en TEXT DEFAULT '',
            opt_d_en TEXT DEFAULT '',
            correct INTEGER NOT NULL,
            explanation_uz TEXT DEFAULT '',
            explanation_ru TEXT DEFAULT '',
            explanation_en TEXT DEFAULT ''
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS user_homework_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            course_id TEXT NOT NULL,
            set_id TEXT NOT NULL,
            score_raw INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            grade INTEGER NOT NULL,
            passed INTEGER NOT NULL,
            best_grade INTEGER NOT NULL,
            xp_awarded INTEGER NOT NULL DEFAULT 0,
            attempts INTEGER DEFAULT 1,
            updated_at TEXT NOT NULL,
            UNIQUE(user_id, set_id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS user_exam_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            course_id TEXT NOT NULL,
            exam_score INTEGER NOT NULL,
            raw_correct INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            grade_10 INTEGER NOT NULL,
            passed INTEGER NOT NULL,
            cert_code TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    # One-time migration: seed homework sets/questions for lang, english, prog, pdd
    # and expand final exams for lang, english, prog to 10 questions (1000-point scale)
    if not c.execute("SELECT value FROM settings WHERE key = 'migration_homework_system_v1'").fetchone():
        try:
            c.executemany("""
                INSERT OR REPLACE INTO homework_sets
                    (id, course_id, hw_order, title_ru, title_uz, title_en,
                     description_ru, description_uz, description_en, bilet_num)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, HOMEWORK_SETS)

            c.execute("DELETE FROM homework_questions")
            c.executemany("""
                INSERT INTO homework_questions
                    (set_id, course_id, q_num,
                     question_uz, question_ru, question_en,
                     opt_a_uz, opt_b_uz, opt_c_uz, opt_d_uz,
                     opt_a_ru, opt_b_ru, opt_c_ru, opt_d_ru,
                     opt_a_en, opt_b_en, opt_c_en, opt_d_en,
                     correct, explanation_uz, explanation_ru, explanation_en)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, HOMEWORK_QUESTIONS)

            # Ensure course_final_questions table exists before adding extra questions
            c.execute("""
                CREATE TABLE IF NOT EXISTS course_final_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    course_id TEXT NOT NULL,
                    q_num INTEGER,
                    question_uz TEXT NOT NULL,
                    question_ru TEXT NOT NULL,
                    opt_a_uz TEXT NOT NULL,
                    opt_b_uz TEXT NOT NULL,
                    opt_c_uz TEXT NOT NULL,
                    opt_d_uz TEXT NOT NULL,
                    opt_a_ru TEXT NOT NULL,
                    opt_b_ru TEXT NOT NULL,
                    opt_c_ru TEXT NOT NULL,
                    opt_d_ru TEXT NOT NULL,
                    correct INTEGER NOT NULL
                )
            """)
            for q in EXTRA_FINAL_EXAM_QUESTIONS:
                exists_q = c.execute(
                    "SELECT id FROM course_final_questions WHERE course_id=? AND q_num=?",
                    (q[0], q[1])
                ).fetchone()
                if not exists_q:
                    c.execute("""
                        INSERT INTO course_final_questions
                            (course_id, q_num, question_uz, question_ru,
                             opt_a_uz, opt_b_uz, opt_c_uz, opt_d_uz,
                             opt_a_ru, opt_b_ru, opt_c_ru, opt_d_ru, correct)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """, q)

            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('migration_homework_system_v1', '1')")
        except Exception as e:
            print(f"[MIGRATION] homework_system_v1 failed: {e}")

    c.execute("SELECT count(*) FROM russian_test_questions")
    if c.fetchone()[0] == 0:
        default_questions = [
            ("«Привет, как тебя ...?» jumlada qaysi so'z tushirib qoldirilgan?", "зовут", "имя", "фамилия", "называют", 0, "A1"),
            ("«Я ... в Ташкенте» — to'g'ri fe'l shaklini tanlang:", "живет", "живу", "жить", "живем", 1, "A1"),
            ("«Сегодня очень ... погода» — mos sifatni tanlang:", "красивый", "хорошая", "теплый", "холодно", 1, "A1"),
            ("«Мы ... русский язык каждый день»:", "учимся", "учить", "изучаем", "учит", 2, "A2"),
            ("«Вчера я ... в библиотеку и взял книгу»:", "пошел", "иду", "ходил", "пойду", 0, "A2"),
            ("«Если бы у меня было время, я бы ... эту книгу»:", "прочитал", "читаю", "прочитать", "буду читать", 0, "B1"),
            ("«Несмотря на ... дождь, мы продолжим экскурсию»:", "сильный", "сильного", "сильному", "сильным", 0, "B1"),
            ("«Он разговаривает так, будто ... всё на свете»:", "знает", "знал", "знать", "знающий", 0, "B2"),
            ("«Соглашение было подписано вопреки ... некоторых участников»:", "сомнениям", "сомнений", "сомнения", "сомнениями", 0, "B2"),
            ("«Дабы избежать недоразумений, следует заранее ... правила»:", "оговорить", "говорить", "разговаривать", "заговорить", 0, "C1")
        ]
        c.executemany("INSERT INTO russian_test_questions (question, opt_a, opt_b, opt_c, opt_d, correct_opt, level) VALUES (?,?,?,?,?,?,?)", default_questions)

    conn.commit()
    conn.close()

try:
    init_web_db()
except Exception as e:
    print("Web DB Init error:", e)

_failed_auth_attempts = defaultdict(list)
_auth_lock = threading.Lock()

def _get_client_ip():
    xff = request.headers.get('X-Forwarded-For', '')
    if xff:
        return xff.split(',')[0].strip()
    return request.remote_addr or 'unknown'

def _record_failed_auth(ip):
    now = time.time()
    with _auth_lock:
        recent = [t for t in _failed_auth_attempts[ip] if now - t < 900]
        recent.append(now)
        _failed_auth_attempts[ip] = recent
        return len(recent)

def _is_ip_rate_limited(ip):
    now = time.time()
    with _auth_lock:
        recent = [t for t in _failed_auth_attempts[ip] if now - t < 900]
        _failed_auth_attempts[ip] = recent
        return len(recent) >= 5

def _clear_failed_auth(ip):
    with _auth_lock:
        _failed_auth_attempts.pop(ip, None)

def _log_hacker_attempt(reason, bad_text=""):
    ip = _get_client_ip()
    now_str = time.strftime('%Y-%m-%d %H:%M:%S')
    try:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO hacker_logs (user_id, name, username, phone, bad_text, reason, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ip, 'WEB_FIREWALL', request.headers.get('User-Agent', '')[:80], ip, (bad_text or request.full_path)[:300], reason[:180], now_str)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass
    return ip, now_str

def render_hacker_trap(reason="Попытка несанкционированного доступа", bad_text=""):
    ip, now_str = _log_hacker_attempt(reason, bad_text)
    html = render_template('hacker_trap.html', client_ip=ip, timestamp=now_str, reason=reason)
    return Response(html, status=403, mimetype='text/html')

def _is_suspicious_path(path_str):
    p = (path_str or '').lower().strip('/')
    if not p:
        return False
    blocked_exact = {
        'app.py', 'bot.py', 'desktop_app.py', 'gunicorn_config.py', 'clean_db.py',
        'inspect_db.py', 'requirements.txt', 'render.yaml', 'procfile', 'runtime.txt',
        'package.json', 'yuksak.db', '.env', '.env.example', '.gitignore',
        'wp-admin', 'wp-login.php', 'phpmyadmin', 'pma', 'admin.php', 'administrator',
        'cpanel', 'config.php', 'config.py', 'xmlrpc.php', 'server-status'
    }
    if p in blocked_exact:
        return True
    blocked_prefixes = ('.git', '.env', 'templates/', '__pycache__', 'build/', 'dist/')
    if p.startswith(blocked_prefixes):
        return True
    blocked_exts = ('.py', '.pyc', '.db', '.db-wal', '.db-shm', '.env', '.bat', '.exe', '.spec', '.bak', '.sql', '.php', '.sh')
    if any(p.endswith(ext) for ext in blocked_exts):
        return True
    if '..' in p:
        return True
    return False

_SQLI_XSS_PATTERNS = (
    'union select', 'select * from', 'drop table', 'insert into', 'delete from',
    'update users set', 'or 1=1', "or '1'='1", '<script', 'javascript:', 'onerror=',
    'onload=', 'etc/passwd', '../', '..\\'
)

@app.before_request
def security_firewall():
    ip = _get_client_ip()
    path_l = urllib.parse.unquote_plus((request.path or '')).lower()
    qs = urllib.parse.unquote_plus((request.query_string or b'').decode('utf-8', errors='ignore')).lower()

    if _is_suspicious_path(path_l):
        return render_hacker_trap(f"Попытка доступа к системному ресурсу: {request.path}")

    body_l = ''
    if request.method in ('POST', 'PUT') and request.content_type and 'multipart/form-data' not in request.content_type:
        body_l = urllib.parse.unquote_plus((request.get_data(cache=True, as_text=True) or '')[:4096]).lower()

    for pat in _SQLI_XSS_PATTERNS:
        if pat in path_l or pat in qs or (body_l and pat in body_l):
            return render_hacker_trap(f"Обнаружена SQL/XSS атака ({pat})", request.full_path)

    if _is_ip_rate_limited(ip) and (path_l.startswith('/admin') or path_l.startswith('/adm/') or path_l == '/api/admin_unlock'):
        if path_l == '/api/admin_unlock':
            html = render_template('hacker_trap.html', client_ip=ip, timestamp=time.strftime('%Y-%m-%d %H:%M:%S'), reason="Брутфорс / подбор пароля администратора")
            return jsonify({"success": False, "hacker_trap": True, "html": html}), 403
        return render_hacker_trap("Множественные попытки подбора пароля администратора")

def _admin_session_token():
    if not ADMIN_USER or not ADMIN_PASS:
        return ""
    secret_material = f"{ADMIN_KEY}:{ADMIN_PASS}".encode('utf-8')
    return hmac.new(secret_material, ADMIN_USER.encode('utf-8'), hashlib.sha256).hexdigest()

def _has_valid_admin_session():
    tok = _admin_session_token()
    cookie_tok = request.cookies.get('yuksak_adm_session', '')
    return bool(tok and cookie_tok and secrets.compare_digest(cookie_tok, tok))

def _is_admin_authorized():
    if not ADMIN_USER or not ADMIN_PASS:
        return False
    if _has_valid_admin_session():
        return True
    if ADMIN_KEY:
        cookie_key = request.cookies.get('yuksak_adm_gate', '')
        query_key = request.args.get('key', '')
        if not (secrets.compare_digest(cookie_key, ADMIN_KEY) or secrets.compare_digest(query_key, ADMIN_KEY)):
            return False
    auth = request.authorization
    return bool(auth and check_auth(auth.username, auth.password))

def check_auth(username, password):
    if not ADMIN_USER or not ADMIN_PASS:
        return False
    return secrets.compare_digest(username or "", ADMIN_USER) and secrets.compare_digest(password or "", ADMIN_PASS)

def authenticate():
    return Response(
    'Вход в Админ-панель YUKSAK ACADEMY\n'
    'Пожалуйста, введите логин и пароль.', 401,
    {'WWW-Authenticate': 'Basic realm="Admin Access"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not ADMIN_USER or not ADMIN_PASS:
            return render_hacker_trap("Попытка входа в закрытую админ-панель")
        if _has_valid_admin_session():
            return f(*args, **kwargs)
        if ADMIN_KEY:
            cookie_key = request.cookies.get('yuksak_adm_gate', '')
            query_key = request.args.get('key', '')
            if not (secrets.compare_digest(cookie_key, ADMIN_KEY) or secrets.compare_digest(query_key, ADMIN_KEY)):
                return render_hacker_trap("Несанкционированный заход в /admin без секретного ключа")
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

@app.route('/adm/<key>')
def admin_secret_gate(key):
    ip = _get_client_ip()
    if not ADMIN_KEY or not secrets.compare_digest(key or "", ADMIN_KEY):
        _record_failed_auth(ip)
        return render_hacker_trap(f"Подбор секретного ключа админки: /adm/{key}")
    _clear_failed_auth(ip)
    resp = redirect('/admin')
    resp.set_cookie('yuksak_adm_gate', ADMIN_KEY, httponly=True, samesite='Lax', max_age=30*86400)
    return resp

@app.route('/api/admin_status', methods=['GET'])
def api_admin_status():
    return jsonify({"authorized": _has_valid_admin_session()})

@app.route('/api/admin_unlock', methods=['POST'])
def api_admin_unlock():
    ip = _get_client_ip()
    if not ADMIN_USER or not ADMIN_PASS:
        return jsonify({"success": False, "error": "Админ-доступ не настроен в Environment сервера"}), 404
    data = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    key = (data.get('key') or '').strip()

    bad_key = bool(ADMIN_KEY and not secrets.compare_digest(key, ADMIN_KEY))
    bad_creds = not check_auth(username, password)
    if bad_key or bad_creds:
        attempts = _record_failed_auth(ip)
        _log_hacker_attempt("Неудачный вход в окно владельца", f"user={username} attempt={attempts}")
        if attempts >= 3:
            html = render_template('hacker_trap.html', client_ip=ip, timestamp=time.strftime('%Y-%m-%d %H:%M:%S'), reason="Попытка подбора пароля админ-панели")
            return jsonify({"success": False, "hacker_trap": True, "html": html}), 403
        err_msg = "Неверный секретный код" if bad_key else "Неверный логин или пароль"
        return jsonify({"success": False, "error": err_msg}), 401

    _clear_failed_auth(ip)
    resp = jsonify({"success": True, "redirect": "/admin"})
    tok = _admin_session_token()
    resp.set_cookie('yuksak_adm_session', tok, httponly=True, samesite='Lax', max_age=30*86400)
    if ADMIN_KEY:
        resp.set_cookie('yuksak_adm_gate', ADMIN_KEY, httponly=True, samesite='Lax', max_age=30*86400)
    return resp

@app.after_request
def optimize_high_concurrency(response):
    # Clear HTTP cache only (preserve session cookies and localStorage)
    response.headers['Clear-Site-Data'] = '"cache"'
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

@app.route('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/assets/<path:filename>')
def serve_public_assets(filename):
    if '..' in filename or filename.startswith('/'):
        return render_hacker_trap("Path traversal attempt in /assets")
    return send_from_directory(os.path.join(BASE_DIR, 'assets'), filename)

@app.route('/<path:req_path>')
def safe_public_static_dispatch(req_path):
    if req_path in ALLOWED_PUBLIC_ROOT_FILES:
        return send_from_directory(BASE_DIR, req_path)
    if _is_suspicious_path(req_path):
        return render_hacker_trap(f"Попытка доступа к скрытому/системному файлу: /{req_path}")
    return "Not Found", 404

@app.route('/uploads/receipts/<filename>')
def serve_receipt(filename):
    # Course covers (cover_*) are public; payment receipts (receipt_*) require admin auth
    if not filename.startswith('cover_') and not _is_admin_authorized():
        return render_hacker_trap("Несанкционированный доступ к платёжным чекам")
    primary_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(primary_path):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    return send_from_directory(REPO_RECEIPTS_FOLDER, filename)

@app.route('/uploads/videos/<path:filename>')
def serve_uploaded_video(filename):
    primary_path = os.path.join(app.config['UPLOAD_VIDEOS_FOLDER'], filename)
    if os.path.exists(primary_path):
        return send_from_directory(app.config['UPLOAD_VIDEOS_FOLDER'], filename, conditional=True)
    return send_from_directory(REPO_VIDEOS_FOLDER, filename, conditional=True)

# Web assistant UI page
@app.route('/assistant')
def assistant_page():
    return render_template('assistant.html')

# API endpoint for AI queries
@app.route('/assistant/query', methods=['POST'])
def assistant_query():
    data = request.get_json(silent=True) or {}
    question = data.get('question', '').strip()
    lang = data.get('lang', 'ru')
    if not question:
        return jsonify({"error": "Empty question"}), 400
    answer = get_ai_resp(question, lang)
    return jsonify({"answer": answer})

DEFAULT_SENDER_EMAIL = "yuksakacademy644@gmail.com"

def get_smtp_config():
    conn = get_db_connection()
    rows = conn.execute("SELECT key, value FROM settings WHERE key IN ('smtp_email', 'smtp_password')").fetchall()
    conn.close()
    cfg = {r['key']: r['value'] for r in rows}
    sender_email = (cfg.get('smtp_email') or os.getenv("SMTP_EMAIL") or DEFAULT_SENDER_EMAIL).strip()
    sender_pass = (cfg.get('smtp_password') or os.getenv("SMTP_PASSWORD") or os.getenv("GMAIL_APP_PASSWORD") or "").replace(" ", "").strip()
    return sender_email, sender_pass

def send_academy_email(to_email, subject, html_body, text_body):
    sender_email, sender_pass = get_smtp_config()
    if not sender_pass:
        return False, "SMTP_NOT_CONFIGURED", f"Не задан пароль приложения Gmail для {sender_email}"

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = f"Yuksak Academy <{sender_email}>"
    msg['To'] = to_email
    msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15) as server:
            server.login(sender_email, sender_pass)
            server.sendmail(sender_email, [to_email], msg.as_string())
        return True, "SENT", ""
    except Exception as ssl_err:
        try:
            with smtplib.SMTP('smtp.gmail.com', 587, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(sender_email, sender_pass)
                server.sendmail(sender_email, [to_email], msg.as_string())
            return True, "SENT", ""
        except Exception as tls_err:
            print(f"[SMTP ERROR] {sender_email} -> {to_email}: {tls_err} (SSL: {ssl_err})")
            return False, "SMTP_ERROR", str(tls_err)

def resolve_or_create_school(conn, school_id, new_school_name='', new_school_city=''):
    new_name = (new_school_name or '').strip()
    new_city = (new_school_city or '').strip()
    if new_name:
        existing = conn.execute(
            "SELECT id, name FROM schools WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))",
            (new_name,)
        ).fetchone()
        if existing:
            return existing['id'], existing['name']
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        cur = conn.cursor()
        cur.execute("INSERT INTO schools (name, city, created_at) VALUES (?, ?, ?)", (new_name, new_city, now))
        return cur.lastrowid, new_name
    if school_id and str(school_id).strip().isdigit():
        s_row = conn.execute("SELECT id, name FROM schools WHERE id=?", (int(school_id),)).fetchone()
        if s_row:
            return s_row['id'], s_row['name']
    return None, ''

# Step 1 Registration: Validate fields, save 6-digit code, send email via yuksakacademy644@gmail.com
@app.route('/api/register/send_code', methods=['POST'])
def api_register_send_code():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()
    school_id = data.get('school_id')
    new_school_name = data.get('new_school_name', '').strip()
    new_school_city = data.get('new_school_city', '').strip()

    if not name or not email or not phone or not password:
        return jsonify({"error": "Заполните имя, почту, телефон и пароль / Barcha maydonlarni to'ldiring"}), 400
    if '@' not in email or '.' not in email.split('@')[-1]:
        return jsonify({"error": "Введите корректный Email адрес / To'g'ri email kiriting"}), 400
    if len(password) < 4:
        return jsonify({"error": "Пароль должен содержать минимум 4 символа"}), 400
    if not school_id and not new_school_name:
        return jsonify({"error": "Выберите школу из списка или добавьте свою школу"}), 400

    conn = get_db_connection()
    existing_phone = conn.execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone()
    if existing_phone:
        conn.close()
        return jsonify({"error": "Этот номер телефона уже зарегистрирован / Ushbu raqam ro'yxatdan o'tgan"}), 400

    existing_email = conn.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?) AND email != ''", (email,)).fetchone()
    if existing_email:
        conn.close()
        return jsonify({"error": "Эта почта уже зарегистрирована / Ushbu email ro'yxatdan o'tgan"}), 400

    code = str(secrets.randbelow(900000) + 100000)
    expires_at = int(time.time()) + 900  # 15 minutes
    now_str = time.strftime('%Y-%m-%d %H:%M:%S')
    payload = json.dumps({
        "name": name,
        "email": email,
        "phone": phone,
        "password": password,
        "school_id": school_id,
        "new_school_name": new_school_name,
        "new_school_city": new_school_city
    }, ensure_ascii=False)

    subject = "Добро пожаловать в Yuksak Academy! Ваш код подтверждения"
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; border: 1px solid #e2e8f0; border-radius: 12px; padding: 24px; background: #ffffff;">
        <h2 style="color: #2563eb; margin-top: 0;">YUKSAK ACADEMY</h2>
        <p style="color: #0f172a; font-size: 16px; font-weight: bold;">Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy</p>
        <p style="color: #475569; font-size: 14px;">Здравствуйте, <strong>{name}</strong>! Ваш 6-значный код подтверждения для регистрации:</p>
        <div style="background: #eff6ff; border: 2px dashed #2563eb; border-radius: 10px; padding: 16px; text-align: center; margin: 20px 0;">
            <span style="font-size: 30px; font-weight: 900; letter-spacing: 6px; color: #1d4ed8;">{code}</span>
        </div>
        <p style="color: #64748b; font-size: 12px;">Код действителен 15 минут. Если вы не регистрировались, просто проигнорируйте это письмо.</p>
        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 16px 0;">
        <p style="color: #94a3b8; font-size: 11px;">Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy (yuksakacademy644@gmail.com)</p>
    </div>
    """
    text_body = f"Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy. Ваш код подтверждения: {code}"

    sent_ok, err_code, err_msg = send_academy_email(email, subject, html_body, text_body)
    print(f"[REGISTER CODE] {email} -> code={code}, sent_ok={sent_ok}, status={err_code}")

    conn.execute(
        "INSERT INTO email_codes (email, code, purpose, payload_json, expires_at, used, sent_ok, error_msg, created_at) VALUES (?, ?, 'register', ?, ?, 0, ?, ?, ?)",
        (email, code, payload, expires_at, 1 if sent_ok else 0, err_msg, now_str)
    )
    conn.commit()
    conn.close()

    sender_email, _ = get_smtp_config()
    if sent_ok:
        return jsonify({
            "success": True,
            "email_sent": True,
            "smtp_configured": True,
            "message": f"✅ Код подтверждения отправлен на {email} (от {sender_email}). Введите код ниже!"
        })
    elif err_code == "SMTP_NOT_CONFIGURED":
        return jsonify({
            "success": True,
            "email_sent": False,
            "smtp_configured": False,
            "message": f"⚠️ Код создан, но для отправки с {sender_email} нужно указать пароль приложения Gmail в Админ-панели (вкладка «Почта yuksakacademy644@gmail.com»). Введите код из Админ-панели."
        })
    else:
        return jsonify({
            "success": False,
            "email_sent": False,
            "error": f"Не удалось отправить письмо с {sender_email}: {err_msg}"
        }), 500

# Step 2 Registration (and direct verify): Verify 6-digit code, create school if custom, register user into school
@app.route('/api/register/verify', methods=['POST'])
@app.route('/api/register', methods=['POST'])
def api_register_verify():
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()
    code = data.get('code', '').strip()

    if not email or not code:
        return jsonify({"error": "Введите Email и 6-значный код подтверждения"}), 400

    conn = get_db_connection()
    now_ts = int(time.time())
    code_row = conn.execute(
        "SELECT * FROM email_codes WHERE LOWER(email)=LOWER(?) AND code=? AND purpose='register' AND used=0 AND expires_at >= ? ORDER BY id DESC LIMIT 1",
        (email, code, now_ts)
    ).fetchone()

    if not code_row:
        conn.close()
        return jsonify({"error": "Неверный или просроченный код подтверждения / Kod noto'g'ri yoki eskirgan"}), 400

    saved_payload = {}
    try:
        saved_payload = json.loads(code_row['payload_json'] or '{}')
    except Exception:
        saved_payload = {}

    name = (data.get('name') or saved_payload.get('name') or '').strip()
    phone = (data.get('phone') or saved_payload.get('phone') or '').strip()
    password = (data.get('password') or saved_payload.get('password') or '').strip()
    school_id = data.get('school_id') or saved_payload.get('school_id')
    new_school_name = (data.get('new_school_name') or saved_payload.get('new_school_name') or '').strip()
    new_school_city = (data.get('new_school_city') or saved_payload.get('new_school_city') or '').strip()

    if not name or not phone or not password:
        conn.close()
        return jsonify({"error": "Недостаточно данных для завершения регистрации"}), 400

    existing = conn.execute("SELECT id FROM users WHERE phone=? OR (LOWER(email)=LOWER(?) AND email != '')", (phone, email)).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "Пользователь с таким телефоном или почтой уже существует"}), 400

    final_school_id, final_school_name = resolve_or_create_school(conn, school_id, new_school_name, new_school_city)
    user_id = str(int(time.time() * 1000) % 100000000)
    now_str = time.strftime('%Y-%m-%d %H:%M:%S')

    conn.execute(
        "INSERT INTO users (id, name, phone, email, email_verified, password, step, sub, lang, school_id, school_name, rating_points, tests_passed, last_activity) VALUES (?, ?, ?, ?, 1, ?, 'main', 'none', 'ru', ?, ?, 0, 0, ?)",
        (user_id, name, phone, email, password, final_school_id, final_school_name, now_str)
    )
    conn.execute("UPDATE email_codes SET used=1 WHERE id=?", (code_row['id'],))
    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()

    return jsonify({"success": True, "user": safe_user_dict(user), "school_id": final_school_id, "school_name": final_school_name})

# Login Endpoint (Supports Email, Phone or User ID)
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    login_id = (data.get('login') or data.get('phone') or data.get('email') or '').strip()
    password = data.get('password', '').strip()
    
    if not login_id or not password:
        return jsonify({"error": "Введите Email / телефон и пароль"}), 400
    
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE phone=? OR LOWER(email)=LOWER(?) OR id=?",
        (login_id, login_id, login_id)
    ).fetchone()
    
    if not user:
        conn.close()
        return jsonify({"error": "Пользователь не найден / Foydalanuvchi topilmadi"}), 404
    
    user_dict = dict(user)
    if user_dict.get('password') and user_dict['password'] != password:
        conn.close()
        return jsonify({"error": "Неверный пароль / Parol noto'g'ri"}), 401

    now_str = time.strftime('%Y-%m-%d %H:%M:%S')
    conn.execute("UPDATE users SET last_activity=? WHERE id=?", (now_str, user_dict['id']))
    conn.commit()
    conn.close()
    user_dict['last_activity'] = now_str
    
    return jsonify({"success": True, "user": safe_user_dict(user_dict)})

# Password Recovery Step 1: Send 6-digit recovery code to user's email from yuksakacademy644@gmail.com
@app.route('/api/password/send_reset_code', methods=['POST'])
def api_password_send_reset_code():
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()
    if not email or '@' not in email:
        return jsonify({"error": "Введите корректный Email адрес"}), 400

    conn = get_db_connection()
    user = conn.execute("SELECT id, name, email FROM users WHERE LOWER(email)=LOWER(?)", (email,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "Аккаунт с такой почтой не найден / Bunday email topilmadi"}), 404

    code = str(secrets.randbelow(900000) + 100000)
    expires_at = int(time.time()) + 900
    now_str = time.strftime('%Y-%m-%d %H:%M:%S')

    subject = "Восстановление пароля — Код от команды Yuksak Academy"
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; border: 1px solid #e2e8f0; border-radius: 12px; padding: 24px; background: #ffffff;">
        <h2 style="color: #2563eb; margin-top: 0;">YUKSAK ACADEMY — Сброс пароля</h2>
        <p style="color: #0f172a; font-size: 16px; font-weight: bold;">Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy</p>
        <p style="color: #475569; font-size: 14px;">Здравствуйте, <strong>{user['name']}</strong>! Ваш 6-значный код для восстановления пароля:</p>
        <div style="background: #fef3c7; border: 2px dashed #d97706; border-radius: 10px; padding: 16px; text-align: center; margin: 20px 0;">
            <span style="font-size: 30px; font-weight: 900; letter-spacing: 6px; color: #b45309;">{code}</span>
        </div>
        <p style="color: #64748b; font-size: 12px;">Код действителен 15 минут. Никому не передавайте его.</p>
        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 16px 0;">
        <p style="color: #94a3b8; font-size: 11px;">Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy (yuksakacademy644@gmail.com)</p>
    </div>
    """
    text_body = f"Добро пожаловать! Хорошо учитесь! Это от команды Yuksak Academy. Код восстановления пароля: {code}"

    sent_ok, err_code, err_msg = send_academy_email(email, subject, html_body, text_body)
    print(f"[RESET CODE] {email} -> code={code}, sent_ok={sent_ok}, status={err_code}")

    conn.execute(
        "INSERT INTO email_codes (email, code, purpose, payload_json, expires_at, used, sent_ok, error_msg, created_at) VALUES (?, ?, 'reset', '', ?, 0, ?, ?, ?)",
        (email, code, expires_at, 1 if sent_ok else 0, err_msg, now_str)
    )
    conn.commit()
    conn.close()

    sender_email, _ = get_smtp_config()
    if sent_ok:
        return jsonify({
            "success": True,
            "email_sent": True,
            "smtp_configured": True,
            "message": f"✅ Код восстановления отправлен на {email} (с почты {sender_email})."
        })
    elif err_code == "SMTP_NOT_CONFIGURED":
        return jsonify({
            "success": True,
            "email_sent": False,
            "smtp_configured": False,
            "message": f"⚠️ Код восстановления создан, но для отправки с {sender_email} укажите пароль приложения Gmail в Админ-панели (раздел «Почта yuksakacademy644@gmail.com»)."
        })
    else:
        return jsonify({
            "success": False,
            "email_sent": False,
            "error": f"Ошибка отправки письма: {err_msg}"
        }), 500

# Password Recovery Step 2: Verify code & set new password
@app.route('/api/password/reset', methods=['POST'])
def api_password_reset():
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()
    code = data.get('code', '').strip()
    new_password = data.get('new_password', '').strip()

    if not email or not code or not new_password:
        return jsonify({"error": "Заполните почту, код и новый пароль"}), 400
    if len(new_password) < 4:
        return jsonify({"error": "Новый пароль должен содержать минимум 4 символа"}), 400

    conn = get_db_connection()
    now_ts = int(time.time())
    code_row = conn.execute(
        "SELECT * FROM email_codes WHERE LOWER(email)=LOWER(?) AND code=? AND purpose='reset' AND used=0 AND expires_at >= ? ORDER BY id DESC LIMIT 1",
        (email, code, now_ts)
    ).fetchone()

    if not code_row:
        conn.close()
        return jsonify({"error": "Неверный или просроченный код восстановления"}), 400

    conn.execute("UPDATE users SET password=? WHERE LOWER(email)=LOWER(?)", (new_password, email))
    conn.execute("UPDATE email_codes SET used=1 WHERE id=?", (code_row['id'],))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "✅ Пароль успешно обновлён! Войдите с новым паролем."})

# Student Learning Progress Tracking API
@app.route('/api/progress/lesson', methods=['POST'])
def api_record_lesson_progress():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', '')).strip()
    course_id = str(data.get('course_id', '')).strip()
    lesson_id = data.get('lesson_id')
    if not user_id or not lesson_id:
        return jsonify({"success": False}), 400

    now_str = time.strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db_connection()
    conn.execute("""
        INSERT INTO user_lesson_progress (user_id, course_id, lesson_id, completed, updated_at)
        VALUES (?, ?, ?, 1, ?)
        ON CONFLICT(user_id, lesson_id) DO UPDATE SET completed=1, updated_at=excluded.updated_at
    """, (user_id, course_id, int(lesson_id), now_str))
    conn.execute("UPDATE users SET last_activity=? WHERE id=?", (now_str, user_id))
    conn.commit()
    cnt = conn.execute("SELECT count(*) FROM user_lesson_progress WHERE user_id=?", (user_id,)).fetchone()[0]
    conn.close()
    return jsonify({"success": True, "lessons_completed": cnt})

@app.route('/api/my_progress', methods=['POST'])
def api_my_progress():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', '')).strip()
    if not user_id:
        return jsonify({"success": False}), 400

    conn = get_db_connection()
    total_lessons = conn.execute("SELECT count(*) FROM lessons").fetchone()[0] or 0
    rows = conn.execute("SELECT lesson_id, course_id, updated_at FROM user_lesson_progress WHERE user_id=?", (user_id,)).fetchall()
    u = conn.execute("SELECT rating_points, tests_passed, school_name FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()

    completed_count = len(rows)
    pct = min(100, round((completed_count / total_lessons) * 100)) if total_lessons > 0 else 0
    return jsonify({
        "success": True,
        "lessons_completed": completed_count,
        "total_lessons": total_lessons,
        "progress_percent": pct,
        "completed_lesson_ids": [r['lesson_id'] for r in rows],
        "rating_points": (u['rating_points'] or 0) if u else 0,
        "tests_passed": (u['tests_passed'] or 0) if u else 0,
        "school_name": (u['school_name'] or '') if u else ''
    })

# Get User Profile Endpoint
@app.route('/api/me', methods=['POST'])
def api_me():
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({"error": "User ID missing"}), 400
    
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id=?", (str(user_id),)).fetchone()
    conn.close()
    
    if not user:
        return jsonify({"error": "User not found"}), 404
        
    return jsonify({"success": True, "user": safe_user_dict(user)})

# Direct Payment & Receipt Submission Endpoint
@app.route('/api/submit_payment', methods=['POST'])
def api_submit_payment():
    user_id = request.form.get('user_id')
    tariff = request.form.get('tariff', 'standard')
    receipt_file = request.files.get('receipt')
    
    if not user_id:
        return jsonify({"error": "Foydalanuvchi ID ko'rsatilmadi"}), 400
        
    receipt_filename = ""
    if receipt_file and receipt_file.filename:
        ext = os.path.splitext(receipt_file.filename)[1]
        filename = f"receipt_{user_id}_{uuid.uuid4().hex[:8]}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        receipt_file.save(filepath)
        receipt_filename = f"/uploads/receipts/{filename}"
    
    conn = get_db_connection()
    conn.execute(
        "UPDATE users SET step='awaiting_payment', selected_tariff=?, receipt_url=? WHERE id=?",
        (tariff, receipt_filename, str(user_id))
    )
    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id=?", (str(user_id),)).fetchone()
    conn.close()
    
    return jsonify({
        "success": True, 
        "message": "Chek muvaffaqiyatli yuborildi! Admin tez orada tekshirib tasdiqlaydi.",
        "user": safe_user_dict(user)
    })

@app.route('/ping')
def ping():
    return "OK", 200

# Courses & Lessons Endpoint (100% Dynamic DB-backed & Video Uploader)
@app.route('/api/courses', methods=['GET'])
@app.route('/api_courses', methods=['GET'])
def api_courses():
    conn = get_db_connection()
    courses_rows = conn.execute("SELECT * FROM courses ORDER BY created_at ASC").fetchall()
    lessons_rows = conn.execute("SELECT * FROM lessons ORDER BY id ASC").fetchall()
    conn.close()

    courses_dict = {}
    for row in courses_rows:
        cid = row['id']
        courses_dict[cid] = {
            "id": cid,
            "title": row['title'],
            "title_ru": row['title_ru'] or row['title'],
            "description": row['description'] or '',
            "description_ru": row['description_ru'] or row['description'] or '',
            "price": row['price'] or 60000,
            "icon": row['icon'] or '🎬',
            "image_url": row['image_url'] if 'image_url' in row.keys() else '',
            "laptop_included": bool(row['laptop_included']) if 'laptop_included' in row.keys() else True,
            "badge": row['badge'] or 'ONLINE',
            "modules_count": 0,
            "lessons": []
        }

    for row in lessons_rows:
        cid = row['course_id']
        if cid in courses_dict:
            courses_dict[cid]["lessons"].append({
                "id": row['id'],
                "title": row['title'],
                "duration": row['duration'],
                "video_url": row['video_url'],
                "summary": row['summary'],
                "assignment": row['assignment']
            })
            courses_dict[cid]["modules_count"] = len(courses_dict[cid]["lessons"])

    return jsonify(list(courses_dict.values()))

# Admin Course Creator Endpoint
@app.route('/admin/add_course', methods=['POST'])
@requires_auth
def admin_add_course():
    course_id = request.form.get('id', '').strip().lower()
    title = request.form.get('title', '').strip()
    title_ru = request.form.get('title_ru', '').strip() or title
    description = request.form.get('description', '').strip()
    description_ru = request.form.get('description_ru', '').strip() or description
    try:
        price = int(request.form.get('price', 60000) or 60000)
    except:
        price = 60000
    icon = request.form.get('icon', '🎬').strip() or '🎬'
    badge = request.form.get('badge', 'ONLINE').strip() or 'ONLINE'
    laptop_included = 1 if request.form.get('laptop_included', '1') in ('1', 'true', 'on', 'yes') else 0

    course_id = re.sub(r'[^a-zA-Z0-9_\-]', '', course_id)
    if not course_id:
        course_id = f"course_{uuid.uuid4().hex[:6]}"

    image_url = request.form.get('image_url', '').strip()
    cover_file = request.files.get('cover_file')
    if cover_file and cover_file.filename:
        ext = os.path.splitext(cover_file.filename)[1].lower()
        if ext in ['.png', '.jpg', '.jpeg', '.webp']:
            fname = f"cover_{course_id}_{uuid.uuid4().hex[:6]}{ext}"
            fpath = os.path.join(app.config['UPLOAD_FOLDER'], fname)
            cover_file.save(fpath)
            image_url = f"/uploads/receipts/{fname}"

    if title and course_id:
        conn = get_db_connection()
        conn.execute("""
            INSERT OR REPLACE INTO courses (id, title, title_ru, description, description_ru, price, icon, badge, image_url, laptop_included)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (course_id, title, title_ru, description, description_ru, price, icon, badge, image_url, laptop_included))
        conn.commit()
        conn.close()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
        return jsonify({
            "success": True,
            "message": "Курс успешно создан и сразу появился на платформе!",
            "course": {
                "id": course_id,
                "title": title,
                "title_ru": title_ru,
                "description": description,
                "description_ru": description_ru,
                "price": price,
                "icon": icon,
                "badge": badge,
                "image_url": image_url,
                "laptop_included": bool(laptop_included)
            }
        })

    return redirect('/admin#courses-mgr')

# Admin Course Delete Endpoint
@app.route('/admin/delete_course/<course_id>', methods=['POST'])
@requires_auth
def admin_delete_course(course_id):
    conn = get_db_connection()
    # Delete uploaded video files associated with this course
    lessons = conn.execute("SELECT video_url FROM lessons WHERE course_id=?", (course_id,)).fetchall()
    for l in lessons:
        vurl = l['video_url'] or ''
        if vurl.startswith('/uploads/videos/'):
            fname = os.path.basename(vurl)
            fpath = os.path.join(app.config['UPLOAD_VIDEOS_FOLDER'], fname)
            if os.path.exists(fpath):
                try: os.remove(fpath)
                except: pass

    conn.execute("DELETE FROM lessons WHERE course_id=?", (course_id,))
    conn.execute("DELETE FROM courses WHERE id=?", (course_id,))
    conn.commit()
    conn.close()
    return redirect('/admin#courses-mgr')

# Admin Lesson & Video Uploader Endpoint
@app.route('/admin/add_lesson', methods=['POST'])
@requires_auth
def admin_add_lesson():
    course_id = request.form.get('course_id', '').strip()
    title = request.form.get('title', '').strip()
    duration = request.form.get('duration', '20 min').strip()
    video_url = request.form.get('video_url', '').strip()
    summary = request.form.get('summary', '').strip()
    assignment = request.form.get('assignment', '').strip()

    # Handle video file upload from PC
    video_file = request.files.get('video_file')
    if video_file and video_file.filename:
        ext = os.path.splitext(video_file.filename)[1].lower()
        if ext in ['.mp4', '.webm', '.mov', '.mkv', '.avi']:
            filename = f"video_{course_id or 'crs'}_{uuid.uuid4().hex[:8]}{ext}"
            filepath = os.path.join(app.config['UPLOAD_VIDEOS_FOLDER'], filename)
            video_file.save(filepath)
            video_url = f"/uploads/videos/{filename}"

    if title and course_id:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO lessons (course_id, title, duration, video_url, summary, assignment) VALUES (?,?,?,?,?,?)",
            (course_id, title, duration, video_url, summary, assignment)
        )
        lesson_id = cur.lastrowid
        conn.commit()
        conn.close()
    else:
        lesson_id = None

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
        return jsonify({
            "success": True,
            "message": "Видеоурок успешно загружен и сразу доступен на платформе!",
            "lesson": {
                "id": lesson_id,
                "course_id": course_id,
                "title": title,
                "duration": duration,
                "video_url": video_url,
                "summary": summary,
                "assignment": assignment
            }
        })

    return redirect('/admin#lessons')

# Admin Lesson Delete Endpoint
@app.route('/admin/delete_lesson/<int:lesson_id>', methods=['POST'])
@requires_auth
def admin_delete_lesson(lesson_id):
    conn = get_db_connection()
    row = conn.execute("SELECT video_url FROM lessons WHERE id=?", (lesson_id,)).fetchone()
    if row and row['video_url'] and row['video_url'].startswith('/uploads/videos/'):
        fname = os.path.basename(row['video_url'])
        fpath = os.path.join(app.config['UPLOAD_VIDEOS_FOLDER'], fname)
        if os.path.exists(fpath):
            try: os.remove(fpath)
            except: pass

    conn.execute("DELETE FROM lessons WHERE id=?", (lesson_id,))
    conn.commit()
    conn.close()
    return redirect('/admin#lessons')

# Russian Placement Level Test API Endpoints
@app.route('/api/russian_test', methods=['GET'])
def api_russian_test():
    conn = get_db_connection()
    rows = conn.execute("SELECT id, question, opt_a, opt_b, opt_c, opt_d, level FROM russian_test_questions ORDER BY id ASC").fetchall()
    conn.close()
    questions = [dict(r) for r in rows]
    return jsonify({"success": True, "questions": questions})

@app.route('/api/submit_russian_test', methods=['POST'])
def api_submit_russian_test():
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    answers = data.get('answers', {}) # dict of q_id -> selected_opt_index
    
    if not user_id:
        return jsonify({"error": "User ID missing"}), 400
        
    conn = get_db_connection()
    questions = conn.execute("SELECT * FROM russian_test_questions ORDER BY id ASC").fetchall()
    
    total = len(questions)
    score = 0
    
    for q in questions:
        qid_str = str(q['id'])
        if qid_str in answers and int(answers[qid_str]) == q['correct_opt']:
            score += 1
            
    percentage = int((score / total) * 100) if total > 0 else 0
    
    if percentage >= 90:
        level = "C1 (Mukammal / Профессиональный)"
    elif percentage >= 75:
        level = "B2 (Yuqori O'rta / Выше среднего)"
    elif percentage >= 60:
        level = "B1 (O'rta / Средний)"
    elif percentage >= 40:
        level = "A2 (Boshlang'ich II / Базовый)"
    else:
        level = "A1 (Boshlang'ich I / Начальный)"
        
    date_str = time.strftime('%Y-%m-%d %H:%M:%S')
    conn.execute(
        "INSERT INTO user_test_results (user_id, score, total, percentage, level, date) VALUES (?,?,?,?,?,?)",
        (str(user_id), score, total, percentage, level, date_str)
    )
    conn.commit()
    conn.close()
    
    return jsonify({
        "success": True,
        "score": score,
        "total": total,
        "percentage": percentage,
        "level": level,
        "date": date_str
    })

@app.route('/api/my_test_results', methods=['POST'])
def api_my_test_results():
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({"error": "User ID missing"}), 400
        
    conn = get_db_connection()
    results = conn.execute("SELECT * FROM user_test_results WHERE user_id=? ORDER BY id DESC", (str(user_id),)).fetchall()
    conn.close()
    return jsonify({"success": True, "results": [dict(r) for r in results]})

@app.route('/admin/add_russian_test_question', methods=['POST'])
@requires_auth
def admin_add_russian_test_question():
    question = request.form.get('question', '').strip()
    opt_a = request.form.get('opt_a', '').strip()
    opt_b = request.form.get('opt_b', '').strip()
    opt_c = request.form.get('opt_c', '').strip()
    opt_d = request.form.get('opt_d', '').strip()
    correct_opt = int(request.form.get('correct_opt', 0))
    level = request.form.get('level', 'A1').strip()
    
    if question and opt_a and opt_b and opt_c and opt_d:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO russian_test_questions (question, opt_a, opt_b, opt_c, opt_d, correct_opt, level) VALUES (?,?,?,?,?,?,?)",
            (question, opt_a, opt_b, opt_c, opt_d, correct_opt, level)
        )
        conn.commit()
        conn.close()
        
    return redirect('/admin#russian-test')

@app.route('/admin/delete_russian_test_question/<int:q_id>', methods=['POST'])
@requires_auth
def admin_delete_russian_test_question(q_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM russian_test_questions WHERE id=?", (q_id,))
    conn.commit()
    conn.close()
    return redirect('/admin#russian-test')

# =========================================================================
# PDD (Traffic Rules / Yo'l harakati qoidalari) 1385 Questions API
# =========================================================================
@app.route('/api/pdd/info', methods=['GET'])
def api_pdd_info():
    conn = get_db_connection()
    total_q = conn.execute("SELECT count(*) FROM pdd_questions").fetchone()[0]
    bilets = [r[0] for r in conn.execute("SELECT DISTINCT bilet FROM pdd_questions ORDER BY bilet ASC").fetchall()]
    conn.close()
    return jsonify({
        "success": True,
        "total_questions": total_q,
        "total_bilets": len(bilets),
        "bilets": bilets
    })

@app.route('/api/pdd/bilet/<int:bilet_num>', methods=['GET'])
def api_pdd_bilet(bilet_num):
    lang = request.args.get('lang', 'uz')
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM pdd_questions WHERE bilet=? ORDER BY q_num ASC", (bilet_num,)).fetchall()
    conn.close()
    
    questions = []
    for r in rows:
        q_text = r['question_ru'] if lang == 'ru' and r['question_ru'] else r['question_uz']
        opts_uz = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
        opts_uz = [o for o in opts_uz if o]
        opts_ru = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
        opts_ru = [o for o in opts_ru if o]
        opts = opts_ru if lang == 'ru' and opts_ru else opts_uz
        
        questions.append({
            'id': r['id'],
            'bilet': r['bilet'],
            'q_num': r['q_num'],
            'question': q_text,
            'question_uz': r['question_uz'],
            'question_ru': r['question_ru'] if r['question_ru'] else r['question_uz'],
            'options': opts,
            'options_uz': opts_uz,
            'options_ru': opts_ru if opts_ru else opts_uz,
            'correct': r['correct']
        })
    return jsonify({"success": True, "bilet": bilet_num, "total": len(questions), "questions": questions})

@app.route('/api/pdd/exam', methods=['GET'])
def api_pdd_exam():
    lang = request.args.get('lang', 'uz')
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM pdd_questions ORDER BY RANDOM() LIMIT 20").fetchall()
    conn.close()
    
    questions = []
    for r in rows:
        q_text = r['question_ru'] if lang == 'ru' and r['question_ru'] else r['question_uz']
        opts_uz = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
        opts_uz = [o for o in opts_uz if o]
        opts_ru = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
        opts_ru = [o for o in opts_ru if o]
        opts = opts_ru if lang == 'ru' and opts_ru else opts_uz
        
        questions.append({
            'id': r['id'],
            'bilet': r['bilet'],
            'q_num': r['q_num'],
            'question': q_text,
            'question_uz': r['question_uz'],
            'question_ru': r['question_ru'] if r['question_ru'] else r['question_uz'],
            'options': opts,
            'options_uz': opts_uz,
            'options_ru': opts_ru if opts_ru else opts_uz,
            'correct': r['correct']
        })
    return jsonify({"success": True, "total": len(questions), "questions": questions})

def build_school_stats(conn, s, school_number, total_platform_lessons):
    """Compute isolated statistics and student list for a single school."""
    school_students = conn.execute("""
        SELECT u.*, 
               COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.user_id = u.id), 0) as paid_amount,
               COALESCE((SELECT COUNT(*) FROM user_lesson_progress lp WHERE lp.user_id = u.id), 0) as lessons_completed,
               COALESCE((SELECT COUNT(DISTINCT lp.course_id) FROM user_lesson_progress lp WHERE lp.user_id = u.id), 0) as courses_started,
               COALESCE((SELECT COUNT(*) FROM user_homework_results hr WHERE hr.user_id = u.id AND hr.passed = 1), 0) as hw_passed,
               COALESCE((SELECT MAX(er.exam_score) FROM user_exam_results er WHERE er.user_id = u.id), 0) as best_exam_score
        FROM users u
        WHERE u.school_id = ?
        ORDER BY u.rowid DESC
    """, (s['id'],)).fetchall()

    students_dicts = []
    for st in school_students:
        sd = dict(st)
        lc = sd.get('lessons_completed') or 0
        sd['progress_percent'] = min(100, round((lc / total_platform_lessons) * 100)) if total_platform_lessons > 0 else 0
        sd['level_info'] = compute_level_info(sd.get('rating_points') or 0)
        students_dicts.append(sd)

    arrived_count = len(students_dicts)
    studying_count = sum(
        1 for st in students_dicts
        if not st.get('banned') and (
            (st.get('sub') and st.get('sub') not in ('none', '', None))
            or (st.get('tests_passed') or 0) > 0
            or (st.get('lessons_completed') or 0) > 0
        )
    )
    paid_studying_count = sum(
        1 for st in students_dicts
        if not st.get('banned') and st.get('sub') and st.get('sub') not in ('none', '', None)
    )
    awaiting_count = sum(
        1 for st in students_dicts
        if not st.get('banned') and st.get('step') == 'awaiting_payment'
    )
    banned_in_school = sum(1 for st in students_dicts if st.get('banned'))
    total_xp = sum((st.get('rating_points') or 0) for st in students_dicts)
    total_tests = sum((st.get('tests_passed') or 0) for st in students_dicts)
    total_revenue = sum((st.get('paid_amount') or 0) for st in students_dicts)
    total_lessons_watched = sum((st.get('lessons_completed') or 0) for st in students_dicts)
    avg_progress = round(sum(st['progress_percent'] for st in students_dicts) / arrived_count) if arrived_count > 0 else 0
    study_percent = round((studying_count / arrived_count) * 100) if arrived_count > 0 else 0

    school_directors = [
        dict(d) for d in conn.execute(
            "SELECT id, school_id, name, login, created_at FROM directors WHERE school_id = ? ORDER BY id ASC",
            (s['id'],)
        ).fetchall()
    ]

    s_dict = dict(s)
    s_dict.update({
        "school_number": school_number,
        "student_count": arrived_count,
        "arrived_count": arrived_count,
        "studying_count": studying_count,
        "paid_studying_count": paid_studying_count,
        "awaiting_count": awaiting_count,
        "banned_count": banned_in_school,
        "not_studying_count": max(0, arrived_count - studying_count - banned_in_school),
        "total_xp": total_xp,
        "total_tests": total_tests,
        "total_revenue": total_revenue,
        "total_lessons_watched": total_lessons_watched,
        "avg_progress": avg_progress,
        "study_percent": study_percent,
        "students": students_dicts,
        "directors": school_directors
    })
    return s_dict

@app.route('/admin')
@requires_auth
def admin_panel():
    conn = get_db_connection()
    users_count = conn.execute("SELECT count(*) FROM users").fetchone()[0]
    banned_count = conn.execute("SELECT count(*) FROM users WHERE banned=1").fetchone()[0]
    payments_total = conn.execute("SELECT sum(amount) FROM payments").fetchone()[0] or 0
    hacker_logs = conn.execute("SELECT * FROM hacker_logs ORDER BY id DESC LIMIT 15").fetchall()
    
    users = conn.execute("SELECT * FROM users ORDER BY rowid DESC LIMIT 50").fetchall()
    total_platform_lessons = conn.execute("SELECT count(*) FROM lessons").fetchone()[0] or 0
    raw_schools = conn.execute("SELECT * FROM schools ORDER BY id ASC").fetchall()
    schools_list = []
    schools_chart_labels = []
    schools_chart_arrived = []
    schools_chart_studying = []

    for idx, s in enumerate(raw_schools, start=1):
        s_dict = build_school_stats(conn, s, idx, total_platform_lessons)
        schools_list.append(s_dict)
        schools_chart_labels.append(f"Школа #{idx}: {s['name'][:22]}")
        schools_chart_arrived.append(s_dict['arrived_count'])
        schools_chart_studying.append(s_dict['studying_count'])

    unassigned_users = conn.execute(
        "SELECT id, name, phone, sub, rating_points FROM users WHERE school_id IS NULL OR school_id = '' ORDER BY rowid DESC"
    ).fetchall()
    extra_buyers = conn.execute("SELECT count(*) FROM users WHERE extra_ai > 0").fetchone()[0]
    
    # Detailed courses & video lessons registry
    all_courses = conn.execute("""
        SELECT c.*, count(l.id) as lessons_count
        FROM courses c
        LEFT JOIN lessons l ON c.id = l.course_id
        GROUP BY c.id
        ORDER BY c.created_at ASC
    """).fetchall()

    all_lessons = conn.execute("""
        SELECT l.*, c.title as course_name
        FROM lessons l
        LEFT JOIN courses c ON l.course_id = c.id
        ORDER BY l.id DESC
    """).fetchall()
    test_questions = conn.execute("SELECT * FROM russian_test_questions ORDER BY id ASC").fetchall()
    
    test_results_raw = conn.execute("""
        SELECT r.*, u.name, u.phone 
        FROM user_test_results r 
        LEFT JOIN users u ON r.user_id = u.id 
        ORDER BY r.id DESC LIMIT 100
    """).fetchall()
    
    # Analytics & Chart breakdown metrics
    sub_paid = conn.execute("SELECT count(*) FROM users WHERE sub IS NOT NULL AND sub != 'none' AND sub != ''").fetchone()[0]
    sub_awaiting = conn.execute("SELECT count(*) FROM users WHERE (sub='none' OR sub IS NULL) AND step='awaiting_payment'").fetchone()[0]
    sub_free = conn.execute("SELECT count(*) FROM users WHERE (sub='none' OR sub IS NULL) AND step!='awaiting_payment'").fetchone()[0]
    
    rev_courses = conn.execute("SELECT sum(amount) FROM payments WHERE tariff != 'russian_test'").fetchone()[0] or 0
    rev_tests = conn.execute("SELECT sum(amount) FROM payments WHERE tariff = 'russian_test'").fetchone()[0] or 0
    
    recent_email_codes = conn.execute(
        "SELECT id, email, code, purpose, used, sent_ok, error_msg, created_at FROM email_codes ORDER BY id DESC LIMIT 20"
    ).fetchall()

    conn.close()

    smtp_email, smtp_pass = get_smtp_config()
    
    chart_sub_data = [sub_paid, sub_awaiting, sub_free]
    chart_rev_data = [rev_courses, rev_tests]
    schools_chart_data = {
        "labels": schools_chart_labels,
        "arrived": schools_chart_arrived,
        "studying": schools_chart_studying
    }
    
    return render_template('admin.html', 
                           users_count=users_count, 
                           banned_count=banned_count,
                           payments_total=payments_total,
                           hacker_logs=hacker_logs,
                           users=users,
                           extra_buyers=extra_buyers,
                           courses=all_courses,
                           lessons=all_lessons,
                           test_questions=test_questions,
                           test_results=test_results_raw,
                           chart_sub_data=chart_sub_data,
                           chart_rev_data=chart_rev_data,
                           schools_list=schools_list,
                           schools_chart_data=schools_chart_data,
                           unassigned_users=[dict(u) for u in unassigned_users],
                           total_platform_lessons=total_platform_lessons,
                           smtp_email=smtp_email,
                           smtp_configured=bool(smtp_pass),
                           recent_email_codes=[dict(ec) for ec in recent_email_codes],
                           persistent_storage_active=PERSISTENT_STORAGE_ACTIVE,
                           is_render_env=IS_RENDER_ENV,
                           persistent_data_dir=PERSISTENT_DATA_DIR or DB_PATH)

@app.route('/admin/backup_db')
@requires_auth
def admin_backup_db():
    import tempfile
    from flask import send_file
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    tmp.close()
    src = sqlite3.connect(DB_PATH)
    dst = sqlite3.connect(tmp.name)
    src.backup(dst)
    dst.close()
    src.close()
    return send_file(tmp.name, as_attachment=True, download_name=f"yuksak_backup_{time.strftime('%Y%m%d_%H%M')}.db")

@app.route('/admin/save_smtp_settings', methods=['POST'])
@requires_auth
def admin_save_smtp_settings():
    smtp_email = (request.form.get('smtp_email') or DEFAULT_SENDER_EMAIL).strip()
    smtp_password = (request.form.get('smtp_password') or '').replace(' ', '').strip()
    conn = get_db_connection()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('smtp_email', ?)", (smtp_email,))
    if smtp_password:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('smtp_password', ?)", (smtp_password,))
    conn.commit()
    conn.close()
    return redirect('/admin#email-settings')

@app.route('/admin/test_email', methods=['POST'])
@requires_auth
def admin_test_email():
    to_email = (request.form.get('test_email') or '').strip()
    if to_email:
        send_academy_email(
            to_email,
            "Тест почты — Yuksak Academy",
            "<h3>✅ Почта Yuksak Academy работает!</h3><p>Отправка кодов регистрации и восстановления пароля с yuksakacademy644@gmail.com настроена успешно.</p>",
            "Почта Yuksak Academy (yuksakacademy644@gmail.com) работает успешно!"
        )
    return redirect('/admin#email-settings')

@app.route('/grant_access', methods=['POST'])
@requires_auth
def grant_access():
    user_id = request.form.get('user_id')
    action = request.form.get('action', 'standard')
    
    conn = get_db_connection()
    if action == 'extra100':
        conn.execute("UPDATE users SET extra_ai = extra_ai + 100 WHERE id=?", (user_id,))
    elif action == 'extra200':
        conn.execute("UPDATE users SET extra_ai = extra_ai + 200 WHERE id=?", (user_id,))
    else:
        expire_date = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() + 30 * 86400))
        conn.execute("UPDATE users SET sub=?, sub_expire=?, unlocked='[]', ai_count=0, step='main' WHERE id=?", (action, expire_date, user_id))
        
        u = conn.execute("SELECT phone FROM users WHERE id=?", (user_id,)).fetchone()
        phone = u['phone'] if u and u['phone'] else '-'
        if action == 'russian_test':
            amount = 20000
        elif action == 'bundle_all':
            amount = 230000
        else:
            amount = 60000
            
        pay_date = time.strftime('%Y-%m-%d %H:%M:%S')
        conn.execute("INSERT INTO payments (user_id, amount, date, phone, tariff) VALUES (?,?,?,?,?)", (user_id, amount, pay_date, phone, action))
        
    conn.commit()
    conn.close()
    
    send_telegram_msg(user_id, f"✅ Tabriklaymiz! Sizga Yuksak Academy saytida **{action.upper()}** tarifi faollashtirildi!")
    
    return redirect(request.referrer or '/admin')

@app.route('/unban', methods=['POST'])
@requires_auth
def unban_user():
    user_id = request.form.get('user_id')
    conn = get_db_connection()
    conn.execute("UPDATE users SET banned=0, violations=0, sub='none', extra_ai=0 WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return redirect('/admin')

@app.route('/reject_payment', methods=['POST'])
@requires_auth
def reject_payment():
    user_id = request.form.get('user_id')
    conn = get_db_connection()
    user = conn.execute("SELECT lang FROM users WHERE id=?", (user_id,)).fetchone()
    lang = user['lang'] if user and user['lang'] else 'ru'
    
    msgs = {
        'ru': "❌ Ваш платеж отклонен. Пожалуйста, проверьте данные или свяжитесь с поддержкой.",
        'uz': "❌ To'lovingiz rad etildi. Iltimos, ma'lumotlarni tekshiring yoki qo'llab-quvvatlash xizmatiga murojaat qiling.",
        'en': "❌ Your payment was rejected. Please check the details or contact support."
    }
    send_telegram_msg(user_id, msgs.get(lang, msgs['ru']))
    conn.execute("UPDATE users SET step='main' WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return redirect('/admin')

@app.route('/fake_payment', methods=['POST'])
@requires_auth
def fake_payment():
    user_id = request.form.get('user_id')
    conn = get_db_connection()
    
    msg = (
        "⚠️ *ВНИМАНИЕ / DIQQAT / ATTENTION*\n\n"
        "🇷🇺 Вы отправили фальшивый чек. По закону Узбекистана это называется мошенничеством, и ваш аккаунт был зафиксирован.\n\n"
        "🇺🇿 Siz soxta chek yubordingiz. O'zbekiston qonunchiligiga ko'ra bu firibgarlik deb ataladi va sizning hisobingiz qayd etildi."
    )
    send_telegram_msg(user_id, msg)
    
    conn.execute("UPDATE users SET banned=1, step='banned' WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return redirect('/admin')

# Create required folders on server startup
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'templates'), exist_ok=True)


# =========================================================================
# SCHOOLS & STUDENT MANAGEMENT API
# =========================================================================
@app.route('/api/schools', methods=['GET'])
def api_get_schools():
    conn = get_db_connection()
    schools = conn.execute("SELECT id, name, city FROM schools ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify({"success": True, "schools": [dict(s) for s in schools]})

@app.route('/admin/add_school', methods=['POST'])
@requires_auth
def admin_add_school():
    name = request.form.get('name', '').strip()
    city = request.form.get('city', '').strip()
    if name:
        conn = get_db_connection()
        now = time.strftime('%Y-%m-%d %H:%M:%S')
        try:
            conn.execute("INSERT INTO schools (name, city, created_at) VALUES (?, ?, ?)", (name, city, now))
            conn.commit()
        except:
            pass
        conn.close()
    return redirect('/admin#schools-management')

@app.route('/admin/delete_school', methods=['POST'])
@requires_auth
def admin_delete_school():
    school_id = request.form.get('school_id')
    if school_id:
        conn = get_db_connection()
        conn.execute("UPDATE users SET school_id = NULL, school_name = '' WHERE school_id = ?", (school_id,))
        conn.execute("DELETE FROM directors WHERE school_id=?", (school_id,))
        conn.execute("DELETE FROM schools WHERE id=?", (school_id,))
        conn.commit()
        conn.close()
    return redirect('/admin#schools-management')

# =========================================================================
# SCHOOL DIRECTORS MANAGEMENT (ADMIN) & ISOLATED DIRECTOR PORTAL (/director)
# =========================================================================
def _get_director_secret(conn):
    env_sec = (os.getenv("DIRECTOR_SECRET") or ADMIN_PASS or "").strip()
    if env_sec:
        return hashlib.sha256(f"dir:{env_sec}".encode('utf-8')).hexdigest()
    row = conn.execute("SELECT value FROM settings WHERE key='director_secret'").fetchone()
    if row and row['value']:
        return row['value']
    sec = secrets.token_hex(32)
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('director_secret', ?)", (sec,))
    conn.commit()
    return sec

def _sign_director_cookie(director_id, school_id, secret):
    payload = f"{director_id}:{school_id}"
    sig = hmac.new(secret.encode('utf-8'), payload.encode('utf-8'), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"

def _verify_director_cookie(cookie_val, secret):
    if not cookie_val:
        return None
    parts = cookie_val.split(':')
    if len(parts) != 3:
        return None
    dir_id_s, school_id_s, sig = parts
    expected = hmac.new(secret.encode('utf-8'), f"{dir_id_s}:{school_id_s}".encode('utf-8'), hashlib.sha256).hexdigest()
    if not secrets.compare_digest(sig, expected):
        return None
    try:
        return int(dir_id_s), int(school_id_s)
    except ValueError:
        return None

@app.route('/admin/save_director', methods=['POST'])
@requires_auth
def admin_save_director():
    school_id = request.form.get('school_id', '').strip()
    name = request.form.get('name', '').strip()
    login = request.form.get('login', '').strip()
    password = request.form.get('password', '').strip()

    if school_id and name and login and password:
        conn = get_db_connection()
        now_str = time.strftime('%Y-%m-%d %H:%M:%S')
        pw_hash = generate_password_hash(password)
        existing = conn.execute("SELECT id FROM directors WHERE LOWER(login)=LOWER(?)", (login,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE directors SET school_id=?, name=?, login=?, password_hash=? WHERE id=?",
                (int(school_id), name, login, pw_hash, existing['id'])
            )
        else:
            conn.execute(
                "INSERT INTO directors (school_id, name, login, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                (int(school_id), name, login, pw_hash, now_str)
            )
        conn.commit()
        conn.close()
    return redirect(f'/admin#school-card-{school_id}')

@app.route('/admin/delete_director', methods=['POST'])
@requires_auth
def admin_delete_director():
    director_id = request.form.get('director_id', '').strip()
    school_id = request.form.get('school_id', '').strip()
    if director_id:
        conn = get_db_connection()
        conn.execute("DELETE FROM directors WHERE id=?", (int(director_id),))
        conn.commit()
        conn.close()
    return redirect(f'/admin#school-card-{school_id}')

@app.route('/director', methods=['GET'])
def director_portal():
    conn = get_db_connection()
    secret = _get_director_secret(conn)
    verified = _verify_director_cookie(request.cookies.get('yuksak_dir_session', ''), secret)

    if not verified:
        conn.close()
        return render_template('director.html', director=None, school=None, error=request.args.get('err', ''))

    dir_id, school_id = verified
    dir_row = conn.execute("SELECT id, school_id, name, login FROM directors WHERE id=? AND school_id=?", (dir_id, school_id)).fetchone()
    school_row = conn.execute("SELECT * FROM schools WHERE id=?", (school_id,)).fetchone()
    if not dir_row or not school_row:
        conn.close()
        resp = redirect('/director')
        resp.delete_cookie('yuksak_dir_session')
        return resp

    total_platform_lessons = conn.execute("SELECT count(*) FROM lessons").fetchone()[0] or 0
    school_stats = build_school_stats(conn, school_row, school_row['id'], total_platform_lessons)
    conn.close()

    return render_template(
        'director.html',
        director=dict(dir_row),
        school=school_stats,
        total_platform_lessons=total_platform_lessons,
        error=''
    )

@app.route('/director/login', methods=['POST'])
def director_login():
    login = (request.form.get('login') or '').strip()
    password = (request.form.get('password') or '').strip()

    if not login or not password:
        return render_template('director.html', director=None, school=None, error='Введите логин и пароль')

    conn = get_db_connection()
    dir_row = conn.execute("SELECT * FROM directors WHERE LOWER(login)=LOWER(?)", (login,)).fetchone()
    if not dir_row or not check_password_hash(dir_row['password_hash'], password):
        conn.close()
        return render_template('director.html', director=None, school=None, error='Неверный логин или пароль директора')

    secret = _get_director_secret(conn)
    token = _sign_director_cookie(dir_row['id'], dir_row['school_id'], secret)
    conn.close()

    resp = redirect('/director')
    resp.set_cookie('yuksak_dir_session', token, httponly=True, samesite='Lax', max_age=30*86400)
    return resp

@app.route('/director/logout', methods=['POST'])
def director_logout():
    resp = redirect('/director')
    resp.delete_cookie('yuksak_dir_session')
    return resp

@app.route('/admin/add_student_to_school', methods=['POST'])
@requires_auth
def admin_add_student_to_school():
    school_id = request.form.get('school_id')
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    password = request.form.get('password', '123456').strip() or '123456'
    status_mode = request.form.get('status_mode', 'studying')

    if school_id and name and phone:
        conn = get_db_connection()
        s_row = conn.execute("SELECT id, name FROM schools WHERE id=?", (school_id,)).fetchone()
        if s_row:
            existing = conn.execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone()
            sub_val = 'standard' if status_mode == 'studying' else 'none'
            expire_val = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() + 30 * 86400)) if status_mode == 'studying' else ''
            if existing:
                conn.execute(
                    "UPDATE users SET school_id=?, school_name=?, sub=?, sub_expire=? WHERE id=?",
                    (s_row['id'], s_row['name'], sub_val, expire_val, existing['id'])
                )
            else:
                uid = str(int(time.time() * 1000) % 100000000)
                conn.execute(
                    "INSERT INTO users (id, name, phone, password, step, sub, sub_expire, lang, school_id, school_name, rating_points, tests_passed) VALUES (?, ?, ?, ?, 'main', ?, ?, 'ru', ?, ?, 0, 0)",
                    (uid, name, phone, password, sub_val, expire_val, s_row['id'], s_row['name'])
                )
                if status_mode == 'studying':
                    conn.execute(
                        "INSERT INTO payments (user_id, amount, date, phone, tariff) VALUES (?,?,?,?,?)",
                        (uid, 60000, time.strftime('%Y-%m-%d %H:%M:%S'), phone, 'standard')
                    )
            conn.commit()
        conn.close()
    return redirect(f'/admin#school-card-{school_id}')

@app.route('/admin/assign_student_school', methods=['POST'])
@requires_auth
def admin_assign_student_school():
    user_id = request.form.get('user_id', '').strip()
    school_id = request.form.get('school_id', '').strip()
    if user_id and school_id:
        conn = get_db_connection()
        s_row = conn.execute("SELECT id, name FROM schools WHERE id=?", (school_id,)).fetchone()
        if s_row:
            conn.execute("UPDATE users SET school_id=?, school_name=? WHERE id=?", (s_row['id'], s_row['name'], user_id))
            conn.commit()
        conn.close()
    return redirect(f'/admin#school-card-{school_id}')

# =========================================================================
# STUDENT RATING, LEVELS & LEADERBOARD API (0-1000 scale, 400+ exam pass)
# =========================================================================
@app.route('/api/leaderboard', methods=['GET'])
def api_leaderboard():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT u.id, u.name, u.school_name, u.rating_points, u.tests_passed, u.selected_tariff, u.sub,
               COALESCE((SELECT COUNT(*) FROM user_homework_results hr WHERE hr.user_id = u.id AND hr.passed = 1), 0) AS hw_passed,
               COALESCE((SELECT ROUND(AVG(hr.best_grade), 1) FROM user_homework_results hr WHERE hr.user_id = u.id), 0) AS avg_hw_grade,
               COALESCE((SELECT MAX(er.exam_score) FROM user_exam_results er WHERE er.user_id = u.id), 0) AS best_exam_score
        FROM users u
        WHERE u.name IS NOT NULL AND u.name != ''
        ORDER BY u.rating_points DESC, best_exam_score DESC, u.tests_passed DESC
        LIMIT 50
    """).fetchall()
    conn.close()

    students = []
    for idx, r in enumerate(rows):
        pts = r["rating_points"] or 0
        lvl = compute_level_info(pts)
        best_exam = r["best_exam_score"] or 0
        students.append({
            "rank": idx + 1,
            "id": r["id"],
            "name": r["name"],
            "school_name": r["school_name"] or "Yuksak Academy",
            "rating_points": pts,
            "max_points": EXAM_MAX_POINTS,
            "tests_passed": r["tests_passed"] or 0,
            "hw_passed": r["hw_passed"] or 0,
            "avg_hw_grade": r["avg_hw_grade"] or 0,
            "best_exam_score": best_exam,
            "exam_passed": (best_exam >= EXAM_PASS_POINTS),
            "direction": r["selected_tariff"] or r["sub"] or "",
            "level": lvl["level"],
            "level_info": lvl,
            "ready_for_final": (pts >= EXAM_PASS_POINTS),
            "required_points": EXAM_PASS_POINTS
        })
    return jsonify({
        "success": True,
        "required_points": EXAM_PASS_POINTS,
        "max_points": EXAM_MAX_POINTS,
        "students": students
    })

@app.route('/api/user_rating/<user_id>', methods=['GET'])
def api_user_rating(user_id):
    conn = get_db_connection()
    user = conn.execute(
        "SELECT id, name, school_name, rating_points, tests_passed, selected_tariff, sub FROM users WHERE id=?",
        (user_id,)
    ).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "error": "User not found"}), 404

    pts = user['rating_points'] or 0
    lvl = compute_level_info(pts)
    rank_row = conn.execute("SELECT count(*) + 1 FROM users WHERE rating_points > ?", (pts,)).fetchone()
    rank = rank_row[0] if rank_row else 1
    total_students = conn.execute("SELECT count(*) FROM users WHERE name IS NOT NULL AND name != ''").fetchone()[0] or 1
    hw_stats = conn.execute(
        "SELECT COUNT(*) AS attempts_cnt, SUM(CASE WHEN passed=1 THEN 1 ELSE 0 END) AS passed_cnt, ROUND(AVG(best_grade), 1) AS avg_grade FROM user_homework_results WHERE user_id=?",
        (str(user_id),)
    ).fetchone()
    best_exam_row = conn.execute(
        "SELECT MAX(exam_score) AS best_score FROM user_exam_results WHERE user_id=?",
        (str(user_id),)
    ).fetchone()
    conn.close()

    best_exam = (best_exam_row['best_score'] or 0) if best_exam_row else 0
    return jsonify({
        "success": True,
        "rating_points": pts,
        "max_points": EXAM_MAX_POINTS,
        "tests_passed": user['tests_passed'] or 0,
        "hw_completed": (hw_stats['passed_cnt'] or 0) if hw_stats else 0,
        "hw_attempted": (hw_stats['attempts_cnt'] or 0) if hw_stats else 0,
        "avg_hw_grade": (hw_stats['avg_grade'] or 0) if hw_stats else 0,
        "best_exam_score": best_exam,
        "exam_passed": (best_exam >= EXAM_PASS_POINTS),
        "direction": user['selected_tariff'] or user['sub'] or '',
        "level": lvl["level"],
        "level_info": lvl,
        "rank": rank,
        "total_students": total_students,
        "school_name": user['school_name'] or "Yuksak Academy",
        "ready_for_final": (pts >= EXAM_PASS_POINTS),
        "required_points": EXAM_PASS_POINTS
    })

@app.route('/api/reward_points', methods=['POST'])
def api_reward_points():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', ''))
    points = int(data.get('points', 0))
    test_passed = bool(data.get('test_passed', False))

    if not user_id or points <= 0 or points > 500:
        return jsonify({"success": False}), 400

    conn = get_db_connection()
    add_passed = 1 if test_passed else 0
    conn.execute("UPDATE users SET rating_points = rating_points + ?, tests_passed = tests_passed + ? WHERE id=?",
                 (points, add_passed, user_id))
    conn.commit()
    user = conn.execute("SELECT rating_points, tests_passed FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()

    pts = user['rating_points'] if user else 0
    lvl = compute_level_info(pts)
    return jsonify({
        "success": True,
        "new_points": pts,
        "tests_passed": user['tests_passed'] if user else 0,
        "level": lvl["level"],
        "level_info": lvl,
        "ready_for_final": (pts >= EXAM_PASS_POINTS),
        "required_points": EXAM_PASS_POINTS
    })

# =========================================================================
# HOMEWORK SYSTEM API (10-point grading for lang, english, prog, pdd)
# =========================================================================
def _load_homework_set_questions(conn, set_row, lang='ru'):
    """Return questions for a homework set (from DB or pdd_questions for PDD)."""
    if set_row['course_id'] == 'pdd' and set_row['bilet_num']:
        rows = conn.execute(
            "SELECT * FROM pdd_questions WHERE bilet=? ORDER BY q_num ASC LIMIT 10",
            (int(set_row['bilet_num']),)
        ).fetchall()
        questions = []
        for idx, r in enumerate(rows, 1):
            use_ru = (lang == 'ru' and bool(r['question_ru']))
            q_text = r['question_ru'] if use_ru else r['question_uz']
            opts_uz = [o for o in [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']] if o]
            opts_ru = [o for o in [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']] if o]
            opts = opts_ru if (use_ru and opts_ru) else opts_uz
            questions.append({
                "id": r['id'],
                "q_num": r['q_num'] or idx,
                "question": q_text,
                "options": opts,
                "correct": int(r['correct']),
                "explanation": (
                    f"Правильный ответ: {chr(65 + int(r['correct']))}." if use_ru
                    else f"To'g'ri javob: {chr(65 + int(r['correct']))}."
                ),
            })
        return questions

    rows = conn.execute(
        "SELECT * FROM homework_questions WHERE set_id=? ORDER BY q_num ASC",
        (set_row['id'],)
    ).fetchall()
    questions = []
    for r in rows:
        cid = r['course_id']
        # Strictly keep Russian homework in Russian and English homework in English!
        if cid == 'lang':
            q_text = r['question_ru']
            opts = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
            exp = r['explanation_ru'] or ''
        elif cid == 'english':
            q_text = r['question_en'] or r['question_uz']
            opts = [r['opt_a_en'] or r['opt_a_uz'], r['opt_b_en'] or r['opt_b_uz'],
                    r['opt_c_en'] or r['opt_c_uz'], r['opt_d_en'] or r['opt_d_uz']]
            exp = r['explanation_en'] or r['explanation_uz'] or ''
        else:
            if lang == 'ru':
                q_text = r['question_ru']
                opts = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
                exp = r['explanation_ru'] or ''
            elif lang == 'en':
                q_text = r['question_en'] or r['question_ru']
                opts = [r['opt_a_en'] or r['opt_a_ru'], r['opt_b_en'] or r['opt_b_ru'],
                        r['opt_c_en'] or r['opt_c_ru'], r['opt_d_en'] or r['opt_d_ru']]
                exp = r['explanation_en'] or r['explanation_ru'] or ''
            else:
                q_text = r['question_uz']
                opts = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
                exp = r['explanation_uz'] or ''
        questions.append({
            "id": r['id'],
            "q_num": r['q_num'],
            "question": q_text,
            "options": [o for o in opts if o != ''],
            "correct": int(r['correct']),
            "explanation": exp,
        })
    return questions

@app.route('/api/homework/courses', methods=['GET'])
def api_homework_courses():
    user_id = request.args.get('user_id', '').strip()
    lang = request.args.get('lang', 'ru').strip().lower()

    conn = get_db_connection()
    sets_rows = conn.execute("SELECT * FROM homework_sets ORDER BY course_id ASC, hw_order ASC").fetchall()

    results_map = {}
    user_row = None
    best_exam_map = {}
    if user_id:
        for r in conn.execute("SELECT * FROM user_homework_results WHERE user_id=?", (user_id,)).fetchall():
            results_map[r['set_id']] = dict(r)
        user_row = conn.execute(
            "SELECT id, rating_points, tests_passed, sub, selected_tariff FROM users WHERE id=?",
            (user_id,)
        ).fetchone()
        for r in conn.execute(
            "SELECT course_id, MAX(exam_score) AS best_score FROM user_exam_results WHERE user_id=? GROUP BY course_id",
            (user_id,)
        ).fetchall():
            best_exam_map[r['course_id']] = r['best_score'] or 0
    conn.close()

    course_meta = [
        {
            "id": "lang", "icon": "🇷🇺", "color": "#2563eb",
            "title_ru": "Русский язык (ДЗ на русском)",
            "title_uz": "Rus tili (Uyga vazifa rus tilida)",
            "title_en": "Russian Language (Homework in Russian)",
        },
        {
            "id": "english", "icon": "🇬🇧", "color": "#dc2626",
            "title_ru": "Английский язык (ДЗ на английском)",
            "title_uz": "Ingliz tili (Uyga vazifa ingliz tilida)",
            "title_en": "English Language (Homework in English)",
        },
        {
            "id": "prog", "icon": "🤖", "color": "#7c3aed",
            "title_ru": "Создание Telegram-ботов",
            "title_uz": "Telegram botlar yaratish",
            "title_en": "Telegram Bot Creation",
        },
        {
            "id": "pdd", "icon": "🚗", "color": "#0d9488",
            "title_ru": "ПДД Тесты (Билеты 1–5)",
            "title_uz": "PDD Testlar (1–5 biletlar)",
            "title_en": "Driving Rules PDD (Tickets 1–5)",
        },
    ]

    by_course = {m["id"]: [] for m in course_meta}
    for s in sets_rows:
        cid = s['course_id']
        if cid not in by_course:
            continue
        res = results_map.get(s['id'])
        if res:
            g, passed, lbl_ru, lbl_uz, lbl_en, badge_color = evaluate_homework_grade(res['best_grade'], 10)
            result_info = {
                "attempted": True,
                "last_grade": res['grade'],
                "best_grade": res['best_grade'],
                "passed": bool(res['passed']),
                "xp_awarded": res['xp_awarded'],
                "attempts": res['attempts'],
                "label_ru": lbl_ru,
                "label_uz": lbl_uz,
                "label_en": lbl_en,
                "badge_color": badge_color,
            }
        else:
            result_info = {
                "attempted": False,
                "last_grade": None,
                "best_grade": None,
                "passed": False,
                "xp_awarded": 0,
                "attempts": 0,
                "label_ru": "Не решено",
                "label_uz": "Yechilmagan",
                "label_en": "Not started",
                "badge_color": "#64748b",
            }
        title = s['title_ru'] if lang == 'ru' else (s['title_en'] if lang == 'en' else s['title_uz'])
        desc = s['description_ru'] if lang == 'ru' else (s['description_en'] if lang == 'en' else s['description_uz'])
        by_course[cid].append({
            "id": s['id'],
            "course_id": cid,
            "hw_order": s['hw_order'],
            "title": title,
            "title_ru": s['title_ru'],
            "title_uz": s['title_uz'],
            "title_en": s['title_en'],
            "description": desc,
            "bilet_num": s['bilet_num'],
            "total_questions": 10,
            "result": result_info,
        })

    user_sub = (user_row['sub'] if user_row else '') or ''
    user_tariff = (user_row['selected_tariff'] if user_row else '') or ''
    enrolled_all = user_sub in ('bundle_all', 'standard')

    courses_out = []
    for m in course_meta:
        cid = m["id"]
        hw_list = by_course[cid]
        completed_cnt = sum(1 for h in hw_list if h["result"]["passed"])
        grades = [h["result"]["best_grade"] for h in hw_list if h["result"]["attempted"] and h["result"]["best_grade"] is not None]
        avg_grade = round(sum(grades) / len(grades), 1) if grades else 0
        total_xp = sum(h["result"]["xp_awarded"] for h in hw_list)
        courses_out.append({
            **m,
            "title": m[f"title_{lang}"] if f"title_{lang}" in m else m["title_ru"],
            "enrolled": (enrolled_all or user_sub == cid or user_tariff == cid),
            "completed_count": completed_cnt,
            "total_sets": len(hw_list),
            "avg_grade": avg_grade,
            "xp_earned": total_xp,
            "best_exam_score": best_exam_map.get(cid, 0),
            "homework_sets": hw_list,
        })

    pts = (user_row['rating_points'] or 0) if user_row else 0
    return jsonify({
        "success": True,
        "required_points": EXAM_PASS_POINTS,
        "max_points": EXAM_MAX_POINTS,
        "user_rating": pts,
        "level_info": compute_level_info(pts),
        "ready_for_final": (pts >= EXAM_PASS_POINTS),
        "user_sub": user_sub,
        "user_tariff": user_tariff,
        "courses": courses_out,
    })

@app.route('/api/homework/<set_id>', methods=['GET'])
def api_get_homework_set(set_id):
    lang = request.args.get('lang', 'ru').strip().lower()
    conn = get_db_connection()
    set_row = conn.execute("SELECT * FROM homework_sets WHERE id=?", (set_id,)).fetchone()
    if not set_row:
        conn.close()
        return jsonify({"success": False, "error": "Homework set not found"}), 404

    questions = _load_homework_set_questions(conn, set_row, lang)
    conn.close()

    # Do not leak correct indices before submission; server grades authoritatively on submit.
    public_questions = [
        {"id": q["id"], "q_num": q["q_num"], "question": q["question"], "options": q["options"]}
        for q in questions
    ]
    title = set_row['title_ru'] if lang == 'ru' else (set_row['title_en'] if lang == 'en' else set_row['title_uz'])
    return jsonify({
        "success": True,
        "set": {
            "id": set_row['id'],
            "course_id": set_row['course_id'],
            "hw_order": set_row['hw_order'],
            "title": title,
            "total_questions": len(public_questions),
        },
        "questions": public_questions,
    })

@app.route('/api/homework/submit', methods=['POST'])
def api_submit_homework():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', '')).strip()
    set_id = str(data.get('set_id', '')).strip()
    lang = str(data.get('lang', 'ru')).strip().lower()
    answers = data.get('answers') or {}

    if not user_id or not set_id:
        return jsonify({"success": False, "error": "Missing user_id or set_id"}), 400

    conn = get_db_connection()
    set_row = conn.execute("SELECT * FROM homework_sets WHERE id=?", (set_id,)).fetchone()
    if not set_row:
        conn.close()
        return jsonify({"success": False, "error": "Homework set not found"}), 404

    questions = _load_homework_set_questions(conn, set_row, lang)
    total = len(questions)
    correct_count = 0
    breakdown = []
    for q in questions:
        chosen_raw = answers.get(str(q["id"]))
        try:
            chosen = int(chosen_raw) if chosen_raw is not None else -1
        except (TypeError, ValueError):
            chosen = -1
        is_ok = (chosen == q["correct"])
        if is_ok:
            correct_count += 1
        breakdown.append({
            "id": q["id"],
            "q_num": q["q_num"],
            "chosen": chosen,
            "correct": q["correct"],
            "is_correct": is_ok,
            "explanation": q["explanation"],
        })

    grade, passed, lbl_ru, lbl_uz, lbl_en, badge_color = evaluate_homework_grade(correct_count, total)
    target_xp = (grade * 10) if passed else 0
    now_str = time.strftime('%Y-%m-%d %H:%M:%S')

    existing = conn.execute(
        "SELECT * FROM user_homework_results WHERE user_id=? AND set_id=?",
        (user_id, set_id)
    ).fetchone()

    prev_best = existing['best_grade'] if existing else 0
    prev_xp = existing['xp_awarded'] if existing else 0
    prev_passed = existing['passed'] if existing else 0
    new_best = max(prev_best, grade)
    new_passed = 1 if (prev_passed or passed) else 0
    xp_delta = max(0, target_xp - prev_xp)
    new_xp_total = max(prev_xp, target_xp)
    attempts = (existing['attempts'] + 1) if existing else 1
    first_pass_bonus = 1 if (passed and not prev_passed) else 0

    if existing:
        conn.execute("""
            UPDATE user_homework_results
            SET score_raw=?, total_questions=?, grade=?, passed=?, best_grade=?, xp_awarded=?, attempts=?, updated_at=?
            WHERE user_id=? AND set_id=?
        """, (correct_count, total, grade, new_passed, new_best, new_xp_total, attempts, now_str, user_id, set_id))
    else:
        conn.execute("""
            INSERT INTO user_homework_results
                (user_id, course_id, set_id, score_raw, total_questions, grade, passed, best_grade, xp_awarded, attempts, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (user_id, set_row['course_id'], set_id, correct_count, total, grade, 1 if passed else 0, grade, new_xp_total, 1, now_str))

    conn.execute(
        "UPDATE users SET rating_points = rating_points + ?, tests_passed = tests_passed + ?, last_activity=? WHERE id=?",
        (xp_delta, first_pass_bonus, now_str, user_id)
    )
    conn.commit()
    u = conn.execute("SELECT rating_points, tests_passed FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()

    pts = (u['rating_points'] or 0) if u else 0
    lvl = compute_level_info(pts)
    return jsonify({
        "success": True,
        "set_id": set_id,
        "course_id": set_row['course_id'],
        "score_raw": correct_count,
        "total": total,
        "grade": grade,
        "best_grade": new_best,
        "passed": passed,
        "label_ru": lbl_ru,
        "label_uz": lbl_uz,
        "label_en": lbl_en,
        "badge_color": badge_color,
        "xp_earned": xp_delta,
        "new_rating_points": pts,
        "tests_passed": (u['tests_passed'] or 0) if u else 0,
        "level": lvl["level"],
        "level_info": lvl,
        "ready_for_final": (pts >= EXAM_PASS_POINTS),
        "required_points": EXAM_PASS_POINTS,
        "breakdown": breakdown,
    })

# =========================================================================
# MISTAKES TRACKING API (Xatolar ustida ishlash / Работа над ошибками)
# =========================================================================
@app.route('/api/mistakes/record', methods=['POST'])
def api_record_mistake():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', ''))
    course_id = data.get('course_id', 'pdd')
    question_id = int(data.get('question_id', 0))
    is_correct = bool(data.get('is_correct', False))
    
    if not user_id or not question_id:
        return jsonify({"error": "Missing params"}), 400
        
    conn = get_db_connection()
    now = time.strftime('%Y-%m-%d %H:%M:%S')
    
    if not is_correct:
        existing = conn.execute("SELECT id, mistake_count FROM user_mistakes WHERE user_id=? AND course_id=? AND question_id=?", 
                                (user_id, course_id, question_id)).fetchone()
        if existing:
            conn.execute("UPDATE user_mistakes SET mistake_count = mistake_count + 1, resolved = 0, last_mistake_date=? WHERE id=?", 
                         (now, existing['id']))
        else:
            conn.execute("INSERT INTO user_mistakes (user_id, course_id, question_id, mistake_count, last_mistake_date, resolved) VALUES (?,?,?,1,?,0)",
                         (user_id, course_id, question_id, now))
    else:
        conn.execute("UPDATE user_mistakes SET resolved = 1 WHERE user_id=? AND course_id=? AND question_id=?", 
                     (user_id, course_id, question_id))
        
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/mistakes/questions', methods=['GET'])
def api_get_mistakes():
    user_id = request.args.get('user_id', '')
    course_id = request.args.get('course_id', 'pdd')
    lang = request.args.get('lang', 'uz')
    
    if not user_id:
        return jsonify({"success": True, "questions": [], "count": 0})
        
    conn = get_db_connection()
    if course_id == 'pdd':
        rows = conn.execute("""
            SELECT q.* FROM pdd_questions q
            JOIN user_mistakes m ON q.id = m.question_id
            WHERE m.user_id = ? AND m.course_id = 'pdd' AND m.resolved = 0
            ORDER BY m.mistake_count DESC, m.last_mistake_date DESC
            LIMIT 50
        """, (str(user_id),)).fetchall()
        
        questions = []
        for r in rows:
            q_text = r['question_ru'] if lang == 'ru' and r['question_ru'] else r['question_uz']
            opts_uz = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
            opts_uz = [o for o in opts_uz if o]
            opts_ru = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
            opts_ru = [o for o in opts_ru if o]
            opts = opts_ru if lang == 'ru' and opts_ru else opts_uz
            questions.append({
                'id': r['id'],
                'bilet': r['bilet'],
                'q_num': r['q_num'],
                'question': q_text,
                'question_uz': r['question_uz'],
                'question_ru': r['question_ru'] if r['question_ru'] else r['question_uz'],
                'options': opts,
                'options_uz': opts_uz,
                'options_ru': opts_ru if opts_ru else opts_uz,
                'correct': r['correct']
            })
    else:
        questions = []
        
    conn.close()
    return jsonify({"success": True, "count": len(questions), "questions": questions})

# =========================================================================
# FINAL QUALIFICATION CERTIFICATION EXAM API
# =========================================================================
@app.route('/api/final_exam/<course_id>', methods=['GET'])
def api_final_exam(course_id):
    user_id = request.args.get('user_id', '')
    lang = request.args.get('lang', 'uz')
    
    conn = get_db_connection()
    
    # Check rating eligibility if user_id provided
    if user_id:
        u = conn.execute("SELECT rating_points FROM users WHERE id=?", (user_id,)).fetchone()
        pts = u['rating_points'] if u else 0
        if pts < EXAM_PASS_POINTS:
            conn.close()
            return jsonify({
                "success": False,
                "eligible": False,
                "required_points": EXAM_PASS_POINTS,
                "max_points": EXAM_MAX_POINTS,
                "current_points": pts,
                "message_uz": f"Yakuniy imtihonga kirish uchun kamida {EXAM_PASS_POINTS} ball reyting kerak. Sizning balingiz: {pts}. Uyga vazifalar va testlarni yechib darajangizni oshiring!",
                "message_ru": f"Для допуска к финальному экзамену требуется минимум {EXAM_PASS_POINTS} баллов рейтинга. У вас: {pts}. Решайте домашние задания и тесты для повышения уровня!"
            })
            
    if course_id == 'pdd':
        # Final Official Driving Exam: 20 random questions
        rows = conn.execute("SELECT * FROM pdd_questions ORDER BY RANDOM() LIMIT 20").fetchall()
        questions = []
        for r in rows:
            q_text = r['question_ru'] if lang == 'ru' and r['question_ru'] else r['question_uz']
            opts_uz = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
            opts_uz = [o for o in opts_uz if o]
            opts_ru = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
            opts_ru = [o for o in opts_ru if o]
            opts = opts_ru if lang == 'ru' and opts_ru else opts_uz
            questions.append({
                'id': r['id'],
                'bilet': r['bilet'],
                'q_num': r['q_num'],
                'question': q_text,
                'question_uz': r['question_uz'],
                'question_ru': r['question_ru'] if r['question_ru'] else r['question_uz'],
                'options': opts,
                'options_uz': opts_uz,
                'options_ru': opts_ru if opts_ru else opts_uz,
                'correct': r['correct']
            })
    else:
        # Final qualification questions for prog, design, lang
        rows = conn.execute("SELECT * FROM course_final_questions WHERE course_id=? ORDER BY q_num ASC", (course_id,)).fetchall()
        questions = []
        for r in rows:
            q_text = r['question_ru'] if lang == 'ru' and r['question_ru'] else r['question_uz']
            opts_uz = [r['opt_a_uz'], r['opt_b_uz'], r['opt_c_uz'], r['opt_d_uz']]
            opts_uz = [o for o in opts_uz if o]
            opts_ru = [r['opt_a_ru'], r['opt_b_ru'], r['opt_c_ru'], r['opt_d_ru']]
            opts_ru = [o for o in opts_ru if o]
            opts = opts_ru if lang == 'ru' and opts_ru else opts_uz
            questions.append({
                'id': r['id'],
                'course_id': r['course_id'],
                'q_num': r['q_num'],
                'question': q_text,
                'question_uz': r['question_uz'],
                'question_ru': r['question_ru'],
                'options': opts,
                'options_uz': opts_uz,
                'options_ru': opts_ru if opts_ru else opts_uz,
                'correct': r['correct']
            })
            
    conn.close()
    return jsonify({
        "success": True, 
        "eligible": True,
        "course_id": course_id,
        "total": len(questions), 
        "questions": questions
    })

@app.route('/api/submit_final_exam', methods=['POST'])
def api_submit_final_exam():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', '')).strip()
    course_id = str(data.get('course_id', 'pdd')).strip()
    answers = data.get('answers')

    conn = get_db_connection()
    # Authoritative server-side scoring if answers map is provided
    if isinstance(answers, dict) and len(answers) > 0:
        q_ids = []
        for k in answers.keys():
            try:
                q_ids.append(int(k))
            except (TypeError, ValueError):
                pass
        if course_id == 'pdd' and q_ids:
            placeholders = ','.join(['?'] * len(q_ids))
            rows = conn.execute(f"SELECT id, correct FROM pdd_questions WHERE id IN ({placeholders})", q_ids).fetchall()
        elif q_ids:
            placeholders = ','.join(['?'] * len(q_ids))
            rows = conn.execute(f"SELECT id, correct FROM course_final_questions WHERE course_id=? AND id IN ({placeholders})", [course_id] + q_ids).fetchall()
        else:
            rows = []
        total = max(int(data.get('total', len(rows)) or len(rows)), len(rows))
        score = 0
        for r in rows:
            try:
                if int(answers.get(str(r['id']), -1)) == int(r['correct']):
                    score += 1
            except (TypeError, ValueError):
                pass
    else:
        score = int(data.get('score', 0))
        total = int(data.get('total', 10))

    percentage = int((score / total) * 100) if total > 0 else 0
    exam_score, grade_10, is_passed, lbl_ru, lbl_uz, lbl_en, badge_color = evaluate_exam_score(score, total)
    status = f"{lbl_uz} / {lbl_ru}"
    cert_code = f"YUKSAK-{course_id.upper()}-{uuid.uuid4().hex[:8].upper()}" if is_passed else None

    xp_delta = 0
    new_pts = 0
    if user_id:
        prev_best_row = conn.execute(
            "SELECT MAX(exam_score) AS best_score FROM user_exam_results WHERE user_id=? AND course_id=?",
            (user_id, course_id)
        ).fetchone()
        prev_best = (prev_best_row['best_score'] or 0) if prev_best_row else 0
        now_str = time.strftime('%Y-%m-%d %H:%M:%S')
        conn.execute("""
            INSERT INTO user_exam_results
                (user_id, course_id, exam_score, raw_correct, total_questions, grade_10, passed, cert_code, created_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (user_id, course_id, exam_score, score, total, grade_10, 1 if is_passed else 0, cert_code or '', now_str))

        if is_passed:
            # Bonus XP scaled so 400 HW XP + 1000/1000 exam (600 bonus) = 1000 XP max level!
            new_bonus = round(exam_score * 0.6)
            prev_bonus = round(prev_best * 0.6) if prev_best >= EXAM_PASS_POINTS else 0
            xp_delta = max(0, new_bonus - prev_bonus)
            first_pass = 1 if prev_best < EXAM_PASS_POINTS else 0
            conn.execute(
                "UPDATE users SET rating_points = rating_points + ?, tests_passed = tests_passed + ?, last_activity=? WHERE id=?",
                (xp_delta, first_pass, now_str, user_id)
            )
        conn.commit()
        u = conn.execute("SELECT rating_points FROM users WHERE id=?", (user_id,)).fetchone()
        new_pts = (u['rating_points'] or 0) if u else 0
    conn.close()

    lvl = compute_level_info(new_pts)
    return jsonify({
        "success": True,
        "passed": is_passed,
        "score": score,
        "total": total,
        "exam_score": exam_score,
        "max_points": EXAM_MAX_POINTS,
        "pass_points": EXAM_PASS_POINTS,
        "grade_10": grade_10,
        "percentage": percentage,
        "label_ru": lbl_ru,
        "label_uz": lbl_uz,
        "label_en": lbl_en,
        "badge_color": badge_color,
        "status": status,
        "certificate_code": cert_code,
        "xp_earned": xp_delta,
        "new_rating_points": new_pts,
        "level": lvl["level"],
        "level_info": lvl,
    })


if __name__ == '__main__':
    print("YUKSAK ACADEMY Web Server starting on http://localhost:5000")
    print("Admin Panel available at http://localhost:5000/admin")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True, use_reloader=False)

