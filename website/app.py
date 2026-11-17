import os
import re
import sqlite3
import urllib.request
import urllib.parse
import json
import time
import sys
import uuid
from functools import wraps
from flask import Flask, render_template, request, Response, send_from_directory, redirect, jsonify
from werkzeug.utils import secure_filename

# Add parent directory to import bot module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from bot import get_ai_resp

app = Flask(__name__, static_folder='.', static_url_path='', template_folder='templates')

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads', 'receipts')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

UPLOAD_VIDEOS_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads', 'videos')
os.makedirs(UPLOAD_VIDEOS_FOLDER, exist_ok=True)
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

ADMIN_USER = "aziz67876578"
ADMIN_PASS = "67596854903876584"

# Robust DB Path resolution for development and standalone EXE packaging
if getattr(sys, 'frozen', False):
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
    DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "yuksak.db")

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

    # Create courses table for dynamic courses
    c.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            title_ru TEXT DEFAULT '',
            description TEXT DEFAULT '',
            description_ru TEXT DEFAULT '',
            price INTEGER DEFAULT 50000,
            icon TEXT DEFAULT '🎬',
            badge TEXT DEFAULT 'ONLINE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Ensure image_url column in courses table
    c.execute("PRAGMA table_info(courses)")
    cols_c = [col[1] for col in c.fetchall()]
    if 'image_url' not in cols_c:
        try:
            c.execute("ALTER TABLE courses ADD COLUMN image_url TEXT DEFAULT ''")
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

def check_auth(username, password):
    return username == ADMIN_USER and password == ADMIN_PASS

def authenticate():
    return Response(
    'Вход в Админ-панель YUKSAK ACADEMY\n'
    'Пожалуйста, введите логин и пароль.', 401,
    {'WWW-Authenticate': 'Basic realm="Admin Access"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

@app.after_request
def optimize_high_concurrency(response):
    # Force Chrome to wipe old service worker, cache and storage
    response.headers['Clear-Site-Data'] = '"cache", "storage"'
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/uploads/receipts/<filename>')
def serve_receipt(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/uploads/videos/<path:filename>')
def serve_uploaded_video(filename):
    return send_from_directory(app.config['UPLOAD_VIDEOS_FOLDER'], filename, conditional=True)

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

# Registration Endpoint
@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()
    
    if not name or not phone or not password:
        return jsonify({"error": "Barcha maydonlarni to'ldiring / Заполните все поля"}), 400
    
    conn = get_db_connection()
    existing = conn.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "Ushbu telefon raqami ro'yxatdan o'tgan / Этот номер уже зарегистрирован"}), 400
    
    user_id = str(int(time.time() * 1000) % 100000000)
    school_id = data.get('school_id')
    school_name = ''
    if school_id:
        s_row = conn.execute("SELECT name FROM schools WHERE id=?", (school_id,)).fetchone()
        if s_row:
            school_name = s_row['name']
    
    conn.execute(
        "INSERT INTO users (id, name, phone, password, step, sub, lang, school_id, school_name, rating_points, tests_passed) VALUES (?, ?, ?, ?, 'main', 'none', 'uz', ?, ?, 0, 0)",
        (user_id, name, phone, password, school_id, school_name)
    )
    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    
    return jsonify({"success": True, "user": dict(user)})

# Login Endpoint
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True) or {}
    phone = data.get('phone', '').strip()
    password = data.get('password', '').strip()
    
    if not phone or not password:
        return jsonify({"error": "Telefon va parolni kiriting"}), 400
    
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE phone=? OR id=?", (phone, phone)).fetchone()
    conn.close()
    
    if not user:
        return jsonify({"error": "Foydalanuvchi topilmadi / Пользователь не найден"}), 404
    
    user_dict = dict(user)
    if user_dict.get('password') and user_dict['password'] != password:
        return jsonify({"error": "Parol noto'g'ri / Неверный пароль"}), 401
    
    return jsonify({"success": True, "user": user_dict})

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
        
    return jsonify({"success": True, "user": dict(user)})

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
        "user": dict(user) if user else {}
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
            "price": row['price'] or 50000,
            "icon": row['icon'] or '🎬',
            "image_url": row['image_url'] if 'image_url' in row.keys() else '',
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
        price = int(request.form.get('price', 50000) or 50000)
    except:
        price = 50000
    icon = request.form.get('icon', '🎬').strip() or '🎬'
    badge = request.form.get('badge', 'ONLINE').strip() or 'ONLINE'

    if not course_id:
        course_id = f"course_{uuid.uuid4().hex[:6]}"
    course_id = re.sub(r'[^a-zA-Z0-9_\-]', '', course_id)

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
            INSERT OR REPLACE INTO courses (id, title, title_ru, description, description_ru, price, icon, badge, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (course_id, title, title_ru, description, description_ru, price, icon, badge, image_url))
        conn.commit()
        conn.close()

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
        conn.execute(
            "INSERT INTO lessons (course_id, title, duration, video_url, summary, assignment) VALUES (?,?,?,?,?,?)",
            (course_id, title, duration, video_url, summary, assignment)
        )
        conn.commit()
        conn.close()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
        return jsonify({"success": True, "message": "Video dars muvaffaqiyatli yuklandi!", "video_url": video_url})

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

@app.route('/admin')
@requires_auth
def admin_panel():
    conn = get_db_connection()
    users_count = conn.execute("SELECT count(*) FROM users").fetchone()[0]
    banned_count = conn.execute("SELECT count(*) FROM users WHERE banned=1").fetchone()[0]
    payments_total = conn.execute("SELECT sum(amount) FROM payments").fetchone()[0] or 0
    hacker_logs = conn.execute("SELECT * FROM hacker_logs ORDER BY id DESC LIMIT 15").fetchall()
    
    users = conn.execute("SELECT * FROM users ORDER BY rowid DESC LIMIT 50").fetchall()
    schools_list = conn.execute("""
        SELECT s.*, count(u.id) as student_count 
        FROM schools s 
        LEFT JOIN users u ON s.id = u.school_id 
        GROUP BY s.id 
        ORDER BY s.id DESC
    """).fetchall()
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
    sub_standard = conn.execute("SELECT count(*) FROM users WHERE sub='standard'").fetchone()[0]
    sub_platinum = conn.execute("SELECT count(*) FROM users WHERE sub='platinum'").fetchone()[0]
    sub_free = conn.execute("SELECT count(*) FROM users WHERE sub='none' OR sub IS NULL").fetchone()[0]
    
    rev_standard = conn.execute("SELECT sum(amount) FROM payments WHERE tariff='standard'").fetchone()[0] or 0
    rev_platinum = conn.execute("SELECT sum(amount) FROM payments WHERE tariff='platinum'").fetchone()[0] or 0
    
    conn.close()
    
    chart_sub_data = [sub_standard, sub_platinum, sub_free]
    chart_rev_data = [rev_standard, rev_platinum]
    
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
                           schools_list=schools_list)

@app.route('/grant_access', methods=['POST'])
@requires_auth
def grant_access():
    user_id = request.form.get('user_id')
    action = request.form.get('action')
    
    conn = get_db_connection()
    if action in ['standard', 'platinum', 'russian_test']:
        expire_date = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() + 30 * 86400))
        conn.execute("UPDATE users SET sub=?, sub_expire=?, unlocked='[]', ai_count=0, step='main' WHERE id=?", (action, expire_date, user_id))
        
        u = conn.execute("SELECT phone FROM users WHERE id=?", (user_id,)).fetchone()
        phone = u['phone'] if u and u['phone'] else '-'
        if action == 'russian_test':
            amount = 20000
        else:
            amount = 50000
            
        pay_date = time.strftime('%Y-%m-%d %H:%M:%S')
        conn.execute("INSERT INTO payments (user_id, amount, date, phone, tariff) VALUES (?,?,?,?,?)", (user_id, amount, pay_date, phone, action))
    elif action == 'extra100':
        conn.execute("UPDATE users SET extra_ai = extra_ai + 100 WHERE id=?", (user_id,))
    elif action == 'extra200':
        conn.execute("UPDATE users SET extra_ai = extra_ai + 200 WHERE id=?", (user_id,))
        
    conn.commit()
    conn.close()
    
    send_telegram_msg(user_id, f"✅ Tabriklaymiz! Sizga Yuksak Academy saytida **{action.upper()}** tarifi faollashtirildi!")
    
    return redirect('/admin')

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
os.makedirs('templates', exist_ok=True)


# =========================================================================
# SCHOOLS & STUDENT MANAGEMENT API
# =========================================================================
@app.route('/api/schools', methods=['GET'])
def api_get_schools():
    conn = get_db_connection()
    schools = conn.execute("SELECT id, name, city FROM schools ORDER BY name ASC").fetchall()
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
    return redirect('/admin')

@app.route('/admin/delete_school', methods=['POST'])
@requires_auth
def admin_delete_school():
    school_id = request.form.get('school_id')
    if school_id:
        conn = get_db_connection()
        conn.execute("DELETE FROM schools WHERE id=?", (school_id,))
        conn.commit()
        conn.close()
    return redirect('/admin')

# =========================================================================
# STUDENT RATING & LEADERBOARD API
# =========================================================================
@app.route('/api/leaderboard', methods=['GET'])
def api_leaderboard():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT u.id, u.name, u.school_name, u.rating_points, u.tests_passed
        FROM users u 
        WHERE u.name IS NOT NULL AND u.name != ''
        ORDER BY u.rating_points DESC, u.tests_passed DESC 
        LIMIT 50
    """).fetchall()
    conn.close()
    
    students = []
    for idx, r in enumerate(rows):
        pts = r["rating_points"] or 0
        students.append({
            "rank": idx + 1,
            "id": r["id"],
            "name": r["name"],
            "school_name": r["school_name"] or "Yuksak Academy",
            "rating_points": pts,
            "tests_passed": r["tests_passed"] or 0,
            "ready_for_final": (pts >= 300)
        })
    return jsonify({"success": True, "students": students})

@app.route('/api/user_rating/<user_id>', methods=['GET'])
def api_user_rating(user_id):
    conn = get_db_connection()
    user = conn.execute("SELECT id, name, school_name, rating_points, tests_passed FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "error": "User not found"}), 404
        
    pts = user['rating_points'] or 0
    # Calculate user rank overall
    rank_row = conn.execute("SELECT count(*) + 1 FROM users WHERE rating_points > ?", (pts,)).fetchone()
    rank = rank_row[0] if rank_row else 1
    total_students = conn.execute("SELECT count(*) FROM users WHERE name IS NOT NULL AND name != ''").fetchone()[0] or 1
    
    conn.close()
    return jsonify({
        "success": True,
        "rating_points": pts,
        "tests_passed": user['tests_passed'] or 0,
        "rank": rank,
        "total_students": total_students,
        "school_name": user['school_name'] or "Yuksak Academy",
        "ready_for_final": (pts >= 300),
        "required_points": 300
    })

@app.route('/api/reward_points', methods=['POST'])
def api_reward_points():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get('user_id', ''))
    points = int(data.get('points', 0))
    test_passed = bool(data.get('test_passed', False))
    
    if not user_id or points <= 0:
        return jsonify({"success": False}), 400
        
    conn = get_db_connection()
    add_passed = 1 if test_passed else 0
    conn.execute("UPDATE users SET rating_points = rating_points + ?, tests_passed = tests_passed + ? WHERE id=?", 
                 (points, add_passed, user_id))
    conn.commit()
    user = conn.execute("SELECT rating_points, tests_passed FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    
    pts = user['rating_points'] if user else 0
    return jsonify({
        "success": True, 
        "new_points": pts,
        "tests_passed": user['tests_passed'] if user else 0,
        "ready_for_final": (pts >= 300)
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
# FINAL QUALIFICATION CERTIFICATION EXAM API (Except 3D Modeling)
# =========================================================================
@app.route('/api/final_exam/<course_id>', methods=['GET'])
def api_final_exam(course_id):
    user_id = request.args.get('user_id', '')
    lang = request.args.get('lang', 'uz')
    
    if course_id == '3d':
        return jsonify({
            "success": False, 
            "error": "3D Modellashtirish kursi uchun yakuniy test mavjud emas / Для курса 3D Моделирование финальный тест исключён"
        }), 400
        
    conn = get_db_connection()
    
    # Check rating eligibility if user_id provided
    if user_id:
        u = conn.execute("SELECT rating_points FROM users WHERE id=?", (user_id,)).fetchone()
        pts = u['rating_points'] if u else 0
        if pts < 300:
            conn.close()
            return jsonify({
                "success": False,
                "eligible": False,
                "required_points": 300,
                "current_points": pts,
                "message_uz": f"Yakuniy attestatsiyaga kirish uchun kamida 300 ball reyting kerak. Sizning balingiz: {pts}. Testlarni yechib reytingingizni oshiring!",
                "message_ru": f"Для допуска к финальному экзамену требуется минимум 300 баллов рейтинга. У вас: {pts}. Решайте тесты для повышения рейтинга!"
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
    user_id = str(data.get('user_id', ''))
    course_id = data.get('course_id', 'pdd')
    score = int(data.get('score', 0))
    total = int(data.get('total', 20))
    
    percentage = int((score / total) * 100) if total > 0 else 0
    # Driving PDD requires >= 18/20 (90%), others >= 80%
    if course_id == 'pdd':
        is_passed = (score >= 18)
    else:
        is_passed = (percentage >= 80)
        
    status = "TAYYOR (MALAKASI TASDIQLANDI) / ГОТОВ (КВАЛИФИЦИРОВАН)" if is_passed else "TAYYOR EMAS (QAYTA TOPSHIRING) / НЕ ГОТОВ"
    cert_code = f"YUKSAK-{course_id.upper()}-{uuid.uuid4().hex[:8].upper()}" if is_passed else None
    
    if is_passed and user_id:
        conn = get_db_connection()
        conn.execute("UPDATE users SET rating_points = rating_points + 100, tests_passed = tests_passed + 1 WHERE id=?", (user_id,))
        conn.commit()
        conn.close()
        
    return jsonify({
        "success": True,
        "passed": is_passed,
        "score": score,
        "total": total,
        "percentage": percentage,
        "status": status,
        "certificate_code": cert_code
    })


if __name__ == '__main__':
    print("YUKSAK ACADEMY Web Server starting on http://localhost:5000")
    print("Admin Panel available at http://localhost:5000/admin")
    app.run(host='0.0.0.0', port=5000, debug=True)

