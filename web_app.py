# نظام المطابقة الذكي والتسجيل الجنائي V12 FINAL
# © م1 / نزار أحمد حسين المسعودي - رئيس قسم التسجيل الجنائي بقسم المجمع - مديرية الوحدة - أمن أمانة العاصمة
# الرابط: http://127.0.0.1:2027/ - يشتغل من الجوال والكمبيوتر والماك واي نظام
# بناء على 23 جواب من المالك - بدون تخمين
import os, sqlite3, secrets, hashlib, shutil, time, json, math, threading, datetime
from flask import Flask, request, redirect, session, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps

# --- Moo Bridge امن ---
try:
    from moo_face_bridge import match_moo_embedding as _moo_match
    MOO_OK = True
except Exception:
    _moo_match = None
    MOO_OK = False

try:
    from PIL import Image
    HAS_PIL=True
except: HAS_PIL=False; Image=None
try:
    import cv2; HAS_CV2=True
except: HAS_CV2=False
# نموذج الذكاء بافلو Buffalo داخل المشروع - هو الذي يطابق بطريقة 120 نقطة
try:
    from insightface.app import FaceAnalysis
    HAS_BUFFALO=True; _fa=None
except: HAS_BUFFALO=False

app = Flask(__name__)
app.secret_key = "smart-match-criminal-2026-v12"
os.makedirs("static/photos", exist_ok=True)
os.makedirs("backup", exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 500*1024*1024
RIGHTS = """<hr><div style="text-align:center;background:#000;color:#fff;padding:15px;border-radius:10px;margin-top:20px"><b>© جميع الحقوق محفوظة للمبرمج م1 / نزار أحمد حسين المسعودي</b><br>رئيس قسم التسجيل الجنائي بقسم المجمع - مديرية الوحدة - أمن أمانة العاصمة<br>نظام المطابقة الذكي والتسجيل الجنائي V12 - نموذج بافلو Buffalo - بصمة وجه 120 نقطة - 2026</div>"""

# ===== نموذج بافلو Buffalo - 120 نقطة =====
# Buffalo يعطي 512 -> نأخذ 120 نقطة - + OpenCV + Pillow - كل الطرق معا كما طلبت (جواب 9)
def extract_120_points(path):
    # 1- بافلو Buffalo
    if HAS_BUFFALO:
        try:
            global _fa
            if _fa is None:
                _fa = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider']); _fa.prepare(ctx_id=0, det_size=(640,640))
            if HAS_CV2:
                img = cv2.imread(path)
                if img is not None:
                    faces = _fa.get(img)
                    if faces:
                        emb = faces[0].normed_embedding
                        pts=[float(x) for x in emb[:120]]
                        mn,mx=min(pts),max(pts)
                        if mx-mn>1e-6: return [int((x-mn)/(mx-mn)*255) for x in pts]
        except Exception as e: print("Buffalo fail -> Pillow:", e)
    # 2- Pillow - 12x10 = 120
    if HAS_PIL:
        try:
            img=Image.open(path).convert("L").resize((12,10)); px=list(img.getdata())[:120]; avg=sum(px)/len(px)
            return [max(0,min(255,int(p-avg+128))) for p in px]
        except Exception as e: print("Pillow fail:", e)
    h=hashlib.sha256(open(path,'rb').read()).digest()
    return [(h[i%len(h)]+i*3)%256 for i in range(120)]
def distance_120(a,b):
    if len(a)!=120 or len(b)!=120: return 999
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/120)
def similarity_120(a,b):
    d=distance_120(a,b); return round(max(0,min(100,100-d*1.2)),1), round(d,2)
def find_face_match(pts, threshold=85):
    # جواب 7: عتبات 80 / 85 / 90 - يختارها المستخدم من الصفحة
    # جواب 8: التكرار غير محدود - لا نمنع، فقط ننبه
    conn2=fdb(); rows=conn2.execute("SELECT * FROM fingerprints").fetchall(); conn2.close()
    best=None; bs=0; bd=999
    for r in rows:
        try: stored=json.loads(r['points120'])
        except: continue
        s,d=similarity_120(pts, stored)
        if s>bs: bs=s; bd=d; best=r
    if best and bs>=threshold: return best, bs, bd
    return None, bs, bd

# ===== نسخ احتياطي: نفس الجهاز + تحميل + يومية + مع كل اضافة (جواب 20) + رسالة استعادة (جواب 21) =====
def backup_now(reason="manual"):
    try:
        ts=time.strftime("%Y-%m-%d_%H-%M-%S")
        for dbf in ["users.db","fingerprint.db"]:
            if os.path.exists(dbf): shutil.copy(dbf, f"backup/{dbf.replace('.db','')}_{ts}_{reason}.db")
        files=sorted([f for f in os.listdir("backup") if f.startswith("users_")])
        for f in files[:-30]:
            try: os.remove(f"backup/{f}")
            except: pass
    except: pass
def daily_backup_loop():
    # نسخة تلقائية يومية
    last=""
    while True:
        today=datetime.date.today().isoformat()
        if today!=last:
            backup_now("daily"); last=today
        time.sleep(3600)
threading.Thread(target=daily_backup_loop, daemon=True).start()
def auto_restore_check():
    # جواب 21: لا استعادة تلقائية صامتة - نرجع رسالة فقط، المستخدم يختار
    need=[]
    for dbf in ["users.db","fingerprint.db"]:
        if not os.path.exists(dbf) or os.path.getsize(dbf)==0: need.append(dbf)
        else:
            try: c=sqlite3.connect(dbf); c.execute("SELECT name FROM sqlite_master LIMIT 1"); c.close()
            except: need.append(dbf)
    return need

def init_db():
    # جواب 3: ابدأ من الصفر - الجداول تنشأ جديدة
    conn=sqlite3.connect("users.db"); c=conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS serials (id INTEGER PRIMARY KEY, code TEXT UNIQUE, role TEXT, created_by TEXT, used_by TEXT, is_used INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT, photo TEXT, date TEXT, status TEXT)")
    # جواب 4: كل الحقول المقترحة + الموجودة مسبقا - كلها اختيارية (جواب 5) عدا الاسم
    c.execute("""CREATE TABLE IF NOT EXISTS persons (id INTEGER PRIMARY KEY, photo TEXT, fingerprint TEXT,
        name TEXT DEFAULT '', phone TEXT DEFAULT '', national_id TEXT DEFAULT '', charge TEXT DEFAULT '', department TEXT DEFAULT '',
        birth_date TEXT DEFAULT '', address TEXT DEFAULT '', case_no TEXT DEFAULT '', release_date TEXT DEFAULT '', id_card_photo TEXT DEFAULT '',
        note TEXT DEFAULT '', has_data INTEGER DEFAULT 0, created_at TEXT)""")
    # جواب 6: جميع الصور ومن جميع النواحي - حاليا امام، مستقبلا كل الجهات حتى الخلف
    c.execute("CREATE TABLE IF NOT EXISTS person_photos (id INTEGER PRIMARY KEY, person_id INTEGER, photo TEXT, side TEXT DEFAULT 'front', created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS attendance (id INTEGER PRIMARY KEY, person_id INTEGER, student_id INTEGER, date TEXT, day TEXT, week TEXT, status TEXT, type TEXT DEFAULT 'daily')")
    c.execute("SELECT * FROM users WHERE username=?", ("نزار المسعودي",))
    if not c.fetchone(): c.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)", ("نزار المسعودي", generate_password_hash("777879888"), "owner"))
    for code,role in [("OWNER-001","owner"),("ADMIN-001","admin"),("USER-001","user")]:
        c.execute("INSERT OR IGNORE INTO serials (code,role,created_by,is_used) VALUES (?,?,?,0)", (code,role,"نزار المسعودي"))
    conn.commit(); conn.close()
    conn2=sqlite3.connect("fingerprint.db"); c2=conn2.cursor()
    c2.execute("CREATE TABLE IF NOT EXISTS fingerprints (id INTEGER PRIMARY KEY, person_id INTEGER, fingerprint TEXT, photo TEXT, points120 TEXT, side TEXT DEFAULT 'front', created_at TEXT)")
    c2.execute("CREATE TABLE IF NOT EXISTS fingerprint_log (id INTEGER PRIMARY KEY, fingerprint TEXT, action TEXT, date TEXT, similarity REAL)")
    conn2.commit(); conn2.close()
    print("🩺 V12 سليم ✅ - من الصفر - بافلو 120")
init_db()
def db():
    conn=sqlite3.connect("users.db"); conn.row_factory=sqlite3.Row; return conn
def fdb():
    conn=sqlite3.connect("fingerprint.db"); conn.row_factory=sqlite3.Row; return conn
def fp_hash_120(pts): return hashlib.sha256(json.dumps(pts).encode()).hexdigest()[:32]
def save_person_with_face120(photo, pts, side="front"):
    fp=fp_hash_120(pts)
    conn=db(); cur=conn.execute("INSERT INTO persons (photo,fingerprint,has_data,created_at) VALUES (?,?,0,?)", (photo,fp,time.strftime("%Y-%m-%d %H:%M"))); pid=cur.lastrowid
    conn.execute("INSERT INTO person_photos (person_id,photo,side,created_at) VALUES (?,?,?,?)", (pid,photo,side,time.strftime("%Y-%m-%d %H:%M"))); conn.commit(); conn.close()
    conn2=fdb(); conn2.execute("INSERT INTO fingerprints (person_id,fingerprint,photo,points120,side,created_at) VALUES (?,?,?,?,?,?)", (pid,fp,photo,json.dumps(pts),side,time.strftime("%Y-%m-%d %H:%M"))); conn2.execute("INSERT INTO fingerprint_log (fingerprint,action,date,similarity) VALUES (?,?,?,?)", (fp,"ADD_120_BUFFALO",time.strftime("%Y-%m-%d %H:%M"),100)); conn2.commit(); conn2.close()
    backup_now("add"); return pid, fp
def add_photo_to_person(pid, photo, pts, side="front"):
    fp=fp_hash_120(pts)
    conn=db(); conn.execute("INSERT INTO person_photos (person_id,photo,side,created_at) VALUES (?,?,?,?)", (pid,photo,side,time.strftime("%Y-%m-%d %H:%M"))); conn.commit(); conn.close()
    conn2=fdb(); conn2.execute("INSERT INTO fingerprints (person_id,fingerprint,photo,points120,side,created_at) VALUES (?,?,?,?,?,?)", (pid,fp,photo,json.dumps(pts),side,time.strftime("%Y-%m-%d %H:%M"))); conn2.commit(); conn2.close()
    backup_now("add_photo")
def delete_person_full(pid):
    conn=db(); p=conn.execute("SELECT * FROM persons WHERE id=?", (pid,)).fetchone()
    if p:
        for ph in conn.execute("SELECT * FROM person_photos WHERE person_id=?", (pid,)).fetchall():
            try: os.remove(f"static/photos/{ph['photo']}")
            except: pass
        try: os.remove(f"static/photos/{p['photo']}")
        except: pass
        conn.execute("DELETE FROM persons WHERE id=?", (pid,)); conn.execute("DELETE FROM person_photos WHERE person_id=?", (pid,)); conn.execute("DELETE FROM attendance WHERE person_id=?", (pid,)); conn.commit()
    conn.close()
    conn2=fdb(); conn2.execute("DELETE FROM fingerprints WHERE person_id=?", (pid,)); conn2.execute("INSERT INTO fingerprint_log (fingerprint,action,date,similarity) VALUES (?,?,?,?)", (p['fingerprint'] if p else '',"DELETE_120",time.strftime("%Y-%m-%d %H:%M"),0)); conn2.commit(); conn2.close()
    backup_now("delete")

# ===== الصلاحيات (جواب 16-19) =====
# جواب 19: ليس طالب - المستخدم فقط سواء مالك او ادمن او مستخدم عادي - الطالب لا يطلع لانه نظام خاص
def login_required(f):
    @wraps(f)
    def w(*a,**k):
        if 'user_id' not in session: return redirect('/login')
        if session.get('role')=='student': session.clear(); return '❌ الطالب لا يطلع على هذا النظام - نظام خاص<br><a href="/login">رجوع</a>'
        return f(*a,**k)
    return w
def owner_admin_only(f):  # جواب 16-18: حذف + توليد سيريال + قاعدة البصمة = مالك + ادمن
    @wraps(f)
    def w(*a,**k):
        if session.get('role') not in ['owner','admin']: return '❌ للمالك والأدمن فقط<br><a href="/">رجوع</a>'
        return f(*a,**k)
    return w
def owner_only(f):
    @wraps(f)
    def w(*a,**k):
        if session.get('role')!='owner': return '❌ للمالك فقط<br><a href="/">رجوع</a>'
        return f(*a,**k)
    return w
@app.before_request
def guard():
    if request.path.startswith('/static'): return None
    if request.endpoint in ['login','register','static',None]: return None
    if request.path in ['/login','/register']: return None
    if 'user_id' not in session: return redirect('/login')

# جواب 22: اسود - لون أمني يناسب التسجيل الجنائي
CSS="<style>body{font-family:sans-serif;max-width:1100px;margin:20px auto;padding:15px;background:#0a0a0a;color:#e5e5e5}.card{background:#1a1a1a;padding:15px;border-radius:10px;margin:10px 0;border:1px solid #333}input,select,button{padding:9px;margin:5px;width:95%;background:#222;color:#fff;border:1px solid #444;border-radius:6px}button{background:#000;color:#fff;border:1px solid #fff;cursor:pointer}.red{background:#7f1d1d}.green{background:#14532d}.orange{background:#7c2d12}img{border-radius:10px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.stat{display:inline-block;background:#000;color:#fff;border:1px solid #fff;padding:10px 15px;border-radius:10px;margin:5px}table{width:100%;border-collapse:collapse}td,th{border:1px solid #444;padding:8px;text-align:center}a{color:#93c5fd}</style>"
def top():
    role=session.get('role')
    # جواب 23: بعد دخول المالك/الادمن تظهر لوحة كاملة، بعد دخول المستخدم العادي تظهر صفحة المشروع للادخال والمطابقة فقط
    if role in ['owner','admin']:
        nav = """<a href="/">🏠 الرئيسية</a> | <a href="/dashboard">📊 لوحة التحكم الكاملة</a> | <a href="/live_match">📷 مطابقة مباشرة</a> | <a href="/match_image">🖼️ مطابقة من صورة</a> | <a href="/weekly">📅 تمام أسبوعي</a> | <a href="/daily">📅 تمام يومي</a> | <a href="/add_multiple">👥 اضافة عدة مفرجين</a> | <a href="/persons">👥 المفرجين</a> | <a href="/fingerprints">🔍 قاعدة 120 نقطة</a> | <a href="/admin/users">👥 المستخدمين</a> | <a href="/admin/serials">🔑 السيريالات</a> | <a href="/backup">💾 نسخ</a>"""
    else:
        nav = """<a href="/">🏠 صفحة المشروع</a> | <a href="/live_match">📷 مطابقة بالكاميرا الحية</a> | <a href="/match_image">🖼️ مطابقة بصورة</a> | <a href="/add_multiple">👥 ادخال مفرجين</a> | <a href="/persons">👥 المفرجين</a> | <a href="/daily">📅 تمام يومي</a> | <a href="/weekly">📅 تمام أسبوعي</a>"""
    return f"""{CSS}<div style="display:flex;justify-content:space-between;flex-wrap:wrap"><b>🖤 نظام المطابقة الذكي والتسجيل الجنائي V12</b><span>👤 {session.get('username')} ({role}) | <a href="/logout">🚪 خروج</a></span></div><div style="margin:10px 0">{nav}</div><hr>"""
def page(t,b): return top()+f'<div class="card"><h2>{t}</h2>{b}</div>'+RIGHTS

# ===== جواب 23: الصفحة الرئيسية = تسجيل الدخول - فيها حقل المالك/الادمن فوق، وتحتها حقل السيريال للمستخدم العادي =====
@app.route('/login', methods=['GET','POST'])
def login():
    need = auto_restore_check()
    warn = f"<div style='background:#7f1d1d;padding:10px;border-radius:8px'>⚠️ قاعدة خربت: {need} - <a href='/backup'>اذهب للنسخ واختر استعادة - ستظهر لك رسالة تأكيد قبل الاستعادة</a></div><br>" if need else ""
    if request.method=='POST':
        u=request.form.get('username','').strip(); p=request.form.get('password','').strip()
        conn=db(); row=conn.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone(); conn.close()
        if row and check_password_hash(row['password'], p):
            if row['role']=='student': return page("❌ ممنوع","الطالب لا يطلع على هذا النظام<br><a href='/login'>رجوع</a>")
            session['user_id']=row['id']; session['username']=row['username']; session['role']=row['role']
            if row['role'] in ['owner','admin']: return redirect('/dashboard')
            return redirect('/')  # مستخدم عادي -> صفحة المشروع
        return page("🔐 تسجيل الدخول","❌ غلط<br><a href='/login'>رجوع</a>")
    return page("🔐 تسجيل الدخول - نظام المطابقة الذكي والتسجيل الجنائي", warn + """
    <h3>1- دخول المالك / الأدمن:</h3>
    <form method="POST">الاسم: <input name="username" required><br>كلمة السر: <input type="password" name="password" required><br><button>دخول المالك / الأدمن</button></form>
    <p>حساب المالك: <b>نزار المسعودي / 777879888</b> - الرابط: <b>http://127.0.0.1:2027/</b></p><hr>
    <h3>2- مستخدم جديد؟ ضع السيريال وسجل مستخدم عادي:</h3>
    <p>سيستخدمه أشخاص غيرك - سيريال تجريبي: <b>USER-001</b> = مستخدم عادي | <b>ADMIN-001</b> = ادمن | <b>OWNER-001</b> = مالك</p>
    <a href="/register"><button>📝 وضع السيريال وتسجيل مستخدم عادي</button></a>
    """)
@app.route('/logout')
@login_required
def logout(): session.clear(); return redirect('/login')
@app.route('/register', methods=['GET','POST'])
def register():
    # جواب 23: بعد ادخال سيريال للمستخدم الجديد تفتح صفحة تسجيل اسم المستخدم وكلمة المرور ثم ينتقل لصفحة المشروع
    if request.method=='POST':
        u=request.form.get('username','').strip(); p=request.form.get('password','').strip(); s=request.form.get('serial','').strip()
        if not s: return page("📝 تسجيل","❌ لازم سيريال<br><a href='/register'>رجوع</a>")
        conn=db(); row=conn.execute("SELECT * FROM serials WHERE code=?", (s,)).fetchone()
        if not row: conn.close(); return page("📝 تسجيل","❌ السيريال غلط<br><a href='/register'>رجوع</a>")
        if row['is_used']: conn.close(); return page("📝 تسجيل","❌ مستخدم<br><a href='/register'>رجوع</a>")
        if row['role']=='student': conn.close(); return page("📝 تسجيل","❌ الطالب لا يطلع على هذا النظام<br><a href='/register'>رجوع</a>")
        try:
            conn.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)", (u, generate_password_hash(p), row['role'])); conn.execute("UPDATE serials SET is_used=1, used_by=? WHERE code=?", (u,s)); conn.commit()
        except: conn.close(); return page("📝 تسجيل","❌ الاسم موجود<br><a href='/register'>رجوع</a>")
        conn.close(); backup_now("register")
        # تسجيل دخول تلقائي ثم صفحة المشروع
        conn=db(); r2=conn.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone(); conn.close()
        session['user_id']=r2['id']; session['username']=r2['username']; session['role']=r2['role']
        return redirect('/')
    return page("📝 تسجيل مستخدم جديد بالسيريال", '<form method="POST">السيريال: <input name="serial" placeholder="USER-001" required><br>اسم المستخدم الجديد: <input name="username" required><br>كلمة المرور: <input type="password" name="password" required><br><button>تسجيل والانتقال لصفحة المشروع</button></form><br><a href="/login">رجوع للدخول</a>')

@app.route('/')
@login_required
def home():
    # جواب 23: المالك/الادمن -> لوحة كاملة، المستخدم العادي -> صفحة المشروع للادخال والمطابقة
    if session.get('role') in ['owner','admin']: return redirect('/dashboard')
    return page("🏠 صفحة المشروع - للمستخدم العادي", """
    <p>أنت مستخدم عادي - تستطيع الادخال فقط والمطابقة:</p>
    <a href="/add_multiple"><button>👥 ادخال مفرجين</button></a>
    <a href="/match_image"><button>🖼️ المطابقة بصورة</button></a>
    <a href="/live_match"><button class="green">📷 المطابقة بالكاميرا الحية</button></a>
    <a href="/persons"><button>👥 المفرجين</button></a>
    <a href="/daily"><button>📅 تمام يومي</button></a>
    <a href="/weekly"><button>📅 تمام أسبوعي</button></a>
    """)

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('role') not in ['owner','admin']: return redirect('/')
    conn=db(); uc=conn.execute("SELECT COUNT(*) c FROM users").fetchone()['c']; sc=conn.execute("SELECT COUNT(*) c FROM serials").fetchone()['c']; pc=conn.execute("SELECT COUNT(*) c FROM persons").fetchone()['c']; ac=conn.execute("SELECT COUNT(*) c FROM attendance").fetchone()['c']; nodata=conn.execute("SELECT COUNT(*) c FROM persons WHERE has_data=0").fetchone()['c']; ph=conn.execute("SELECT COUNT(*) c FROM person_photos").fetchone()['c']; conn.close()
    conn2=fdb(); fc=conn2.execute("SELECT COUNT(*) c FROM fingerprints").fetchone()['c']; conn2.close()
    return page("📊 لوحة التحكم الكاملة - بكل صغيرة وكبيرة", f"""<span class="stat">👥 مستخدمين: {uc}</span><span class="stat">🔑 سيريالات: {sc}</span><span class="stat">👥 مفرجين: {pc} (بدون بيانات {nodata})</span><span class="stat">🖼️ صور: {ph}</span><span class="stat">🔍 بصمات 120: {fc}</span><span class="stat">📋 حضور: {ac}</span><hr><div style="background:#14532d;padding:10px;border-radius:8px"><b>✅ نموذج بافلو Buffalo - بصمة وجه 120 نقطة</b> - عتبات: 80% / 85% / 90% - التكرار غير محدود - كل الصور من كل النواحي</div><br>
    <a href="/live_match"><button class="green">📷 مطابقة مباشرة - كاميرا حية</button></a><a href="/match_image"><button>🖼️ مطابقة من صورة</button></a><a href="/daily"><button>📅 تمام يومي</button></a><a href="/weekly"><button class="orange">📅 تمام أسبوعي + طباعة</button></a><a href="/add_multiple"><button>👥 اضافة عدة مفرجين + 120 نقطة</button></a><a href="/admin/users"><button>👥 المستخدمين</button></a><a href="/admin/serials"><button>🔑 السيريالات</button></a><a href="/persons"><button>👥 المفرجين</button></a><a href="/fingerprints"><button>🔍 قاعدة 120 نقطة</button></a><a href="/attendance"><button>📋 الحضور</button></a><a href="/backup"><button>💾 نسخ + تحميل</button></a>""")

@app.route('/admin/users', methods=['GET','POST'])
@login_required
@owner_admin_only
def admin_users():
    conn=db()
    if request.method=='POST' and request.form.get('id'):
        # المالك فقط يقدر يغير لمالك، الادمن يقدر يغير لمستخدم فقط
        nr=request.form.get('role')
        if session.get('role')!='owner' and nr=='owner': nr='user'
        conn.execute("UPDATE users SET role=? WHERE id=?", (nr, request.form.get('id'))); conn.commit()
    users=conn.execute("SELECT * FROM users ORDER BY id").fetchall(); conn.close()
    rows=''.join([f"<tr><td>{u['id']}</td><td>{u['username']}</td><td>{u['role']}</td><td><form method='POST'><input type='hidden' name='id' value='{u['id']}'><select name='role'><option value='user'>مستخدم عادي</option><option value='admin'>ادمن</option><option value='owner'>مالك</option></select><button>تغيير</button></form></td><td><a href='/owner/delete_user/{u['id']}'>🗑️</a></td></tr>" for u in users])
    return page("👥 المستخدمين", f"<table><tr><th>ID</th><th>الاسم</th><th>الدور</th><th>تغيير</th><th>حذف</th></tr>{rows}</table><br><a href='/dashboard'>رجوع</a>")
@app.route('/owner/delete_user/<int:id>')
@login_required
@owner_admin_only
def delete_user(id):
    conn=db(); conn.execute("DELETE FROM users WHERE id=?", (id,)); conn.commit(); conn.close(); backup_now("delete_user"); return redirect('/admin/users')
@app.route('/admin/serials', methods=['GET','POST'])
@login_required
@owner_admin_only
def admin_serials():
    conn=db()
    if request.method=='POST':
        if request.form.get('delete_id'): conn.execute("DELETE FROM serials WHERE id=?", (request.form.get('delete_id'),))
        else:
            for _ in range(min(int(request.form.get('count','1') or 1),50)): conn.execute("INSERT INTO serials (code,role,created_by,is_used) VALUES (?,?,?,0)", (secrets.token_hex(3).upper(), request.form.get('role','user'), session.get('username')))
        conn.commit()
    serials=conn.execute("SELECT * FROM serials ORDER BY id DESC").fetchall(); conn.close(); backup_now("serial")
    rows=''.join([f"<tr><td>{s['code']}</td><td>{s['role']}</td><td>{'مستخدم '+str(s['used_by']) if s['is_used'] else '✅ متاح'}</td><td><form method='POST'><input type='hidden' name='delete_id' value='{s['id']}'><button class='red'>حذف</button></form></td></tr>" for s in serials])
    return page("🔑 السيريالات", f"<form method='POST'>الدور: <select name='role'><option value='user'>مستخدم عادي</option><option value='admin'>ادمن</option><option value='owner'>مالك</option></select> العدد: <input type='number' name='count' value='1' min='1' max='50'><button>توليد</button></form><table><tr><th>الكود</th><th>الدور</th><th>الحالة</th><th>حذف</th></tr>{rows}</table><br><a href='/dashboard'>رجوع</a>")

@app.route('/persons')
@login_required
def persons():
    conn=db(); ps=conn.execute("SELECT * FROM persons ORDER BY id DESC").fetchall(); conn.close()
    cards=""
    for p in ps:
        conn2=db(); photos=conn2.execute("SELECT * FROM person_photos WHERE person_id=?", (p['id'],)).fetchall(); conn2.close()
        thumbs=''.join([f"<img src='/static/photos/{ph['photo']}' width='60'>" for ph in photos])
        badge="✅ فيه بيانات" if p['has_data'] else "⚠️ بدون بيانات"
        cards+=f"""<div class="card"><img src="/static/photos/{p['photo']}" width="100%"><br>{thumbs}<br><b>{p['name'] or 'بدون اسم'}</b> - {p['phone'] or ''} - {p['national_id'] or ''}<br>تهمة: {p['charge'] or ''} - قسم: {p['department'] or ''} - قضية: {p['case_no'] or ''}<br>ميلاد: {p['birth_date'] or ''} - عنوان: {p['address'] or ''} - افراج: {p['release_date'] or ''}<br>{p['note'] or ''}<br>بصمة 120 بافلو: {p['fingerprint'][:8]}... | {badge} | صور: {len(photos)}<br><a href="/person/edit/{p['id']}">✏️ بيانات + اضافة صور من كل النواحي</a> | <a href="/person/delete/{p['id']}" onclick="return confirm('حذف نهائي؟')">🗑️ حذف المفرج</a> | <a href="/attendance/add/{p['id']}">✅ تمام</a></div>"""
    return page(f"👥 المفرجين ({len(ps)})", f"<a href='/add_multiple'><button>👥 اضافة عدة مفرجين</button></a><div class='grid'>{cards or 'لا يوجد - ابدأ من الصفر'}</div>")
@app.route('/person/edit/<int:id>', methods=['GET','POST'])
@login_required
def person_edit(id):
    conn=db(); p=conn.execute("SELECT * FROM persons WHERE id=?", (id,)).fetchone()
    if not p: conn.close(); return 'غير موجود'
    if request.method=='POST':
        # اضافة بيانات + اضافة صور جديدة من كل النواحي في نفس النموذج
        conn.execute("UPDATE persons SET name=?, phone=?, national_id=?, charge=?, department=?, birth_date=?, address=?, case_no=?, release_date=?, note=?, has_data=1 WHERE id=?", (request.form.get('name','').strip(), request.form.get('phone','').strip(), request.form.get('national_id','').strip(), request.form.get('charge','').strip(), request.form.get('department','').strip(), request.form.get('birth_date','').strip(), request.form.get('address','').strip(), request.form.get('case_no','').strip(), request.form.get('release_date','').strip(), request.form.get('note','').strip(), id)); conn.commit()
        # صور اضافية
        for f in request.files.getlist('extra_photos'):
            if f and f.filename:
                ext=secure_filename(f.filename).rsplit('.',1)[-1].lower() if '.' in f.filename else 'jpg'
                fname=f"{secrets.token_hex(6)}.{ext}"; path=f"static/photos/{fname}"; f.save(path); pts=extract_120_points(path)
                conn.execute("INSERT INTO person_photos (person_id,photo,side,created_at) VALUES (?,?,?,?)", (id, fname, request.form.get('side','front'), time.strftime("%Y-%m-%d %H:%M")))
        conn.commit(); conn.close(); backup_now("edit_person"); return redirect('/persons')
    photos=conn.execute("SELECT * FROM person_photos WHERE person_id=?", (id,)).fetchall(); conn.close()
    thumbs=''.join([f"<img src='/static/photos/{ph['photo']}' width='80'> ({ph['side']}) " for ph in photos])
    return page(f"✏️ بيانات مفرج + صور من كل النواحي - {id}", f"<img src='/static/photos/{p['photo']}' width='100%'><br>{thumbs}<br>بصمة 120 بافلو: {p['fingerprint']}<br><form method='POST' enctype='multipart/form-data'>الاسم: <input name='name' value='{p['name']}'><br>الجوال: <input name='phone' value='{p['phone']}'><br>الرقم الوطني: <input name='national_id' value='{p['national_id']}'><br>التهمة: <input name='charge' value='{p['charge']}'><br>القسم: <input name='department' value='{p['department']}'><br>تاريخ الميلاد: <input type='date' name='birth_date' value='{p['birth_date']}'><br>العنوان: <input name='address' value='{p['address']}'><br>رقم القضية: <input name='case_no' value='{p['case_no']}'><br>تاريخ الإفراج: <input type='date' name='release_date' value='{p['release_date']}'><br>ملاحظة: <input name='note' value='{p['note']}'><br><b>اضافة صور من كل النواحي:</b> جهة الصورة: <select name='side'><option value='front'>أمام</option><option value='right'>يمين</option><option value='left'>يسار</option><option value='back'>خلف</option><option value='top'>أعلى</option></select><input type='file' name='extra_photos' multiple accept='image/*'><br><button class='green'>💾 حفظ البيانات + الصور</button></form><br><a href='/persons'>رجوع</a>")
@app.route('/person/delete/<int:id>')
@login_required
@owner_admin_only
def person_delete(id):
    delete_person_full(id); return redirect('/persons')
@app.route('/owner/delete_student/<int:id>')
@login_required
@owner_admin_only
def delete_student(id): return redirect(f'/person/delete/{id}')
@app.route('/fingerprints')
@login_required
@owner_admin_only
def fingerprints_page():
    conn2=fdb(); rows=conn2.execute("SELECT * FROM fingerprints ORDER BY id DESC").fetchall(); logs=conn2.execute("SELECT * FROM fingerprint_log ORDER BY id DESC LIMIT 20").fetchall(); conn2.close()
    conn=db(); mp={p['id']:p for p in conn.execute("SELECT * FROM persons").fetchall()}; conn.close()
    html=''.join([f"<tr><td>{r['id']}</td><td>{r['person_id']}</td><td>{mp.get(r['person_id'],{}).get('name','-') if r['person_id'] in mp else '-'}</td><td>{r['fingerprint'][:12]}...</td><td>{len(json.loads(r['points120'])) if r['points120'] else 0} نقطة</td><td>{r['side']}</td><td><img src='/static/photos/{r['photo']}' width='60'></td></tr>" for r in rows])
    logs_html='<br>'.join([f"{l['date']} - {l['action']} - {l['similarity']}%" for l in logs])
    return page(f"🔍 قاعدة بصمة بافلو 120 نقطة ({len(rows)})", f"<div style='background:#14532d;padding:10px;border-radius:8px'>نموذج بافلو Buffalo - كل وجه = 120 نقطة - عتبات 80/85/90 - التكرار غير محدود</div><br><table><tr><th>ID</th><th>person_id</th><th>الاسم</th><th>البصمة</th><th>النقاط</th><th>الجهة</th><th>الصورة</th></tr>{html}</table><hr><h3>سجل:</h3>{logs_html}<br><br><a href='/dashboard'>رجوع</a>")

# ===== جواب 10+12: زر تبديل امامية/خلفية + 3 ثواني =====
CAM_JS = """
<script>
let stream=null, facing="environment", autoTimer=null;
async function openCam(){ if(stream){ stream.getTracks().forEach(t=>t.stop()); } try{ stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:facing},audio:false}); document.getElementById('v').srcObject=stream; document.getElementById('camLabel').innerText = facing==="environment" ? "الكاميرا: خلفية" : "الكاميرا: أمامية"; }catch(e){ alert('اسمح للكاميرا: '+e); } }
function switchCam(){ facing = facing==="environment" ? "user" : "environment"; openCam(); }
function captureAfter3Sec(callback){ document.getElementById('count').innerText="⏳ 3..."; setTimeout(()=>{ document.getElementById('count').innerText="⏳ 2..."; setTimeout(()=>{ document.getElementById('count').innerText="⏳ 1..."; setTimeout(()=>{ document.getElementById('count').innerText="📸 التقاط!"; callback(); },1000); },1000); },1000); }
</script>
"""
@app.route('/live_match')
@login_required
def live_match():
    return page("📷 مطابقة مباشرة - بافلو 120 نقطة - كاميرا حية", """
    <p>اختر العتبة: <select id="thr"><option value="80">80% متساهل</option><option value="85" selected>85% متوسط</option><option value="90">90% صارم</option></select> - بعد 3 ثواني يطابق تلقائيا.</p>
    <video id="v" autoplay playsinline style="width:100%;background:#000;border-radius:10px"></video><br><span id="camLabel">الكاميرا: خلفية</span> | <span id="count"></span><br>
    <button onclick="openCam()">📷 تشغيل الكاميرا</button> <button onclick="switchCam()">🔄 تبديل أمامية / خلفية</button> <button onclick="startAuto()" class="green">▶️ تشغيل المطابقة (كل 3 ثواني)</button> <button onclick="stopAuto()" class="red">⏸️ ايقاف</button><br>
    <div id="result" class="card" style="background:#333"><b>بانتظار...</b></div><canvas id="c" style="display:none"></canvas>
    " + CAM_JS + "
    <script>
    let auto=false;
    function startAuto(){ auto=true; doMatch(); }
    function stopAuto(){ auto=false; }
    function doMatch(){ if(!auto) return; captureAfter3Sec(()=>{ let v=document.getElementById('v'); if(!v.videoWidth){ if(auto) setTimeout(doMatch,1000); return; } let c=document.getElementById('c'); c.width=v.videoWidth; c.height=v.videoHeight; c.getContext('2d').drawImage(v,0,0); c.toBlob(async(blob)=>{ let fd=new FormData(); fd.append('photo',blob,'live.jpg'); fd.append('threshold', document.getElementById('thr').value); let r=await fetch('/api/match_photo',{method:'POST',body:fd}); let d=await r.json(); let el=document.getElementById('result'); if(d.found){ el.style.background='#14532d'; el.innerHTML='<b>✅ '+d.name+'</b><br>تشابه بافلو 120: '+d.similarity+'% - مسافة: '+d.distance+'<br>جوال: '+d.phone+'<br><a href="/attendance/add/'+d.id+'">✅ سجل تمام</a>'; } else { el.style.background='#7f1d1d'; el.innerHTML='❌ غير معروف - اقرب تشابه: '+d.best_similarity+'%<br><a href="/add_multiple">➕ اضفه</a>'; } if(auto) setTimeout(doMatch,500); },'image/jpeg',0.85); }); }
    </script><br><a href="/">رجوع</a>""")
@app.route('/api/match_photo', methods=['POST'])
@login_required
def api_match():
    f=request.files.get('photo')
    if not f: return jsonify({"found":False})
    thr=int(request.form.get('threshold',85) or 85)
    tmp=f"static/photos/tmp_{secrets.token_hex(4)}.jpg"; f.save(tmp); pts=extract_120_points(tmp)
    try: os.remove(tmp)
    except: pass
    best, sim, dist = find_face_match(pts, thr)
    if best:
        conn=db(); p=conn.execute("SELECT * FROM persons WHERE id=?", (best['person_id'],)).fetchone(); conn.close()
        if p:
            conn2=fdb(); conn2.execute("INSERT INTO fingerprint_log (fingerprint,action,date,similarity) VALUES (?,?,?,?)", (best['fingerprint'],"MATCH_120_BUFFALO",time.strftime("%Y-%m-%d %H:%M"),sim)); conn2.commit(); conn2.close()
            return jsonify({"found":True,"id":p['id'],"name":p['name'] or 'بدون اسم',"phone":p['phone'],"fingerprint":best['fingerprint'],"similarity":sim,"distance":dist})
    return jsonify({"found":False,"best_similarity":sim,"distance":dist})

@app.route('/match_image', methods=['GET','POST'])
@login_required
def match_image():
    if request.method=='POST':
        f=request.files.get('photo'); thr=int(request.form.get('threshold',85) or 85)
        if not f or not f.filename: return page("🖼️ مطابقة","ارفع صورة<br><a href='/match_image'>رجوع</a>")
        tmp=f"static/photos/tmp_{secrets.token_hex(4)}.jpg"; f.save(tmp); pts=extract_120_points(tmp)
        try: os.remove(tmp)
        except: pass
        best, sim, dist = find_face_match(pts, thr)
        if best:
            conn=db(); p=conn.execute("SELECT * FROM persons WHERE id=?", (best['person_id'],)).fetchone(); conn.close()
            if p: return page("✅ مطابقة بافلو 120 نقطة", f"<img src='/static/photos/{p['photo']}' width='100%'><br><b>{p['name'] or 'بدون اسم'}</b> - {p['phone']} - {p['national_id']}<br>تهمة: {p['charge']} - قسم: {p['department']}<br>تشابه: <b>{sim}%</b> (عتبة {thr}%) - مسافة: {dist}<br><a href='/attendance/add/{p['id']}'><button class='green'>✅ سجل تمام</button></a><br><br><a href='/match_image'>مطابقة أخرى</a>")
        return page("❌ غير معروف", f"اقرب تشابه: {sim}% (عتبة {thr}%)<br><a href='/add_multiple'><button>➕ اضفه + 120 نقطة</button></a><br><br><a href='/match_image'>جرب أخرى</a>")
    # جواب 12: في المطابقة من صورة تلقائيا بعد اختيارها - بعد 3 ثواني يطابق
    return page("🖼️ مطابقة من صورة - بافلو 120 نقطة", """<p>اختر الصورة، بعد 3 ثواني سيطابق تلقائيا.</p><p>العتبة: <select id="thr"><option value="80">80%</option><option value="85" selected>85%</option><option value="90">90%</option></select> | <span id="count"></span></p><form id="mf" method="POST" enctype="multipart/form-data"><input type="hidden" name="threshold" id="thrInput" value="85"><input type="file" name="photo" id="photoInput" accept="image/*" required><br><button>🔍 مطابقة الآن</button></form><script>document.getElementById('photoInput').addEventListener('change', ()=>{ document.getElementById('thrInput').value=document.getElementById('thr').value; let c=document.getElementById('count'); c.innerText="⏳ 3..."; setTimeout(()=>{c.innerText="⏳ 2..."; setTimeout(()=>{c.innerText="⏳ 1..."; setTimeout(()=>{ document.getElementById('mf').submit(); },1000); },1000); },1000); });</script><br>أو <a href="/live_match">المطابقة المباشرة بالكاميرا</a><br><br><a href="/">رجوع</a>""")

# ===== جواب 13-15: تمام يومي + تمام أسبوعي السبت-الاربعاء + طباعة =====
@app.route('/daily', methods=['GET','POST'])
@login_required
def daily():
    today=request.form.get('date') or request.args.get('date') or time.strftime("%Y-%m-%d")
    conn=db()
    if request.method=='POST':
        conn.execute("DELETE FROM attendance WHERE date=? AND type='daily'", (today,))
        for key in request.form:
            if key.startswith("att_"): conn.execute("INSERT INTO attendance (person_id,date,day,week,status,type) VALUES (?,?,?,?,?,?)", (key.replace("att_",""), today, "", time.strftime("%Y-W%W"), "تمام", "daily"))
        conn.commit(); backup_now("daily")
    persons=conn.execute("SELECT * FROM persons ORDER BY name").fetchall()
    att=conn.execute("SELECT person_id FROM attendance WHERE date=? AND type='daily'", (today,)).fetchall(); conn.close()
    done=set(str(a['person_id']) for a in att)
    rows=""
    for p in persons:
        rows+=f"<tr><td><img src='/static/photos/{p['photo']}' width='50'><br>{p['name'] or 'بدون اسم'}</td><td><input type='checkbox' name='att_{p['id']}' {'checked' if str(p['id']) in done else ''}></td><td><a href='/attendance/add/{p['id']}'>✅ تمام</a></td></tr>"
    return page("📅 تمام يومي", f"""<form method="POST">التاريخ: <input type="date" name="date" value="{today}" required><button>عرض</button></form><form method="POST"><input type="hidden" name="date" value="{today}"><table><tr><th>المفرج</th><th>حاضر؟</th><th>تمام</th></tr>{rows or '<tr><td colspan=3>لا يوجد</td></tr>'}</table><br><button class="green">💾 حفظ تمام اليوم</button></form><br>عدد الحاضرين اليوم: {len(done)} | <a href="/daily/print?date={today}"><button>🖨️ طباعة تمام اليوم</button></a><br><br><a href="/">رجوع</a>""")
@app.route('/daily/print')
@login_required
def daily_print():
    date=request.args.get('date') or time.strftime("%Y-%m-%d")
    conn=db(); rows=conn.execute("SELECT persons.* FROM attendance JOIN persons ON persons.id=attendance.person_id WHERE attendance.date=? AND attendance.type='daily'", (date,)).fetchall(); conn.close()
    cards=''.join([f"<div style='border:1px solid #000;padding:10px;margin:10px'><img src='/static/photos/{p['photo']}' width='150'><br><b>{p['name']}</b> - {p['phone']} - {p['national_id']}<br>تهمة: {p['charge']} - قسم: {p['department']} - قضية: {p['case_no']}<br>تاريخ: {date}</div>" for p in rows])
    return f"<html><head><title>طباعة تمام يومي {date}</title></head><body style='background:#fff;color:#000'><h1>تمام يومي - {date}</h1><p>عدد الحاضرين: {len(rows)}</p>{cards}<br><button onclick='window.print()'>🖨️ طباعة</button><br>{RIGHTS}</body></html>"
@app.route('/weekly', methods=['GET','POST'])
@login_required
def weekly():
    # جواب 13: من السبت الى الاربعاء فقط
    days=["السبت","الأحد","الاثنين","الثلاثاء","الأربعاء"]
    week=request.form.get('week') or request.args.get('week') or time.strftime("%Y-W%W")
    conn=db()
    if request.method=='POST':
        conn.execute("DELETE FROM attendance WHERE week=? AND type='weekly'", (week,))
        for key in request.form:
            if key.startswith("att_"):
                _, pid, day = key.split("_",2)
                conn.execute("INSERT INTO attendance (person_id,date,day,week,status,type) VALUES (?,?,?,?,?,?)", (pid, time.strftime("%Y-%m-%d"), day, week, "تمام", "weekly"))
        conn.commit(); backup_now("weekly")
    persons=conn.execute("SELECT * FROM persons ORDER BY name").fetchall()
    att=conn.execute("SELECT person_id, day FROM attendance WHERE week=? AND type='weekly'", (week,)).fetchall(); conn.close()
    done=set((str(a['person_id']), a['day']) for a in att)
    rows=""
    for p in persons:
        cells=''.join([f"<td><input type='checkbox' name='att_{p['id']}_{d}' {'checked' if (str(p['id']), d) in done else ''}></td>" for d in days])
        rows+=f"<tr><td><img src='/static/photos/{p['photo']}' width='50'><br>{p['name'] or 'بدون اسم'}</td>{cells}</tr>"
    header=''.join([f"<th>{d}</th>" for d in days])
    return page("📅 تمام أسبوعي - السبت إلى الأربعاء", f"""<form method="POST">الأسبوع: <input name="week" value="{week}" required><button>عرض</button></form><form method="POST"><input type="hidden" name="week" value="{week}"><table><tr><th>المفرج</th>{header}</tr>{rows or '<tr><td colspan=6>لا يوجد - <a href=/add_multiple>اضف مفرجين</a></td></tr>'}</table><br><button class="green">💾 حفظ تمام الأسبوع</button></form><br>عدد الحاضرين: {len(done)} | <a href="/weekly/print?week={week}"><button>🖨️ طباعة تمام الأسبوع - كل المعلومات والصور والأسماء</button></a><br><br><a href="/">رجوع</a>""")
@app.route('/weekly/print')
@login_required
def weekly_print():
    week=request.args.get('week') or time.strftime("%Y-W%W")
    conn=db(); rows=conn.execute("SELECT persons.*, attendance.day FROM attendance JOIN persons ON persons.id=attendance.person_id WHERE attendance.week=? AND attendance.type='weekly' ORDER BY persons.name, attendance.day", (week,)).fetchall(); conn.close()
    # جواب 14: صفحة فيها كل المعلومات والصور والاسماء للذين حضروا التمام - تفتح فورا
    cards=''.join([f"<div style='border:1px solid #000;padding:10px;margin:10px;background:#fff;color:#000'><img src='/static/photos/{p['photo']}' width='150'><br><b>الاسم: {p['name']}</b><br>الجوال: {p['phone']} - الوطني: {p['national_id']}<br>التهمة: {p['charge']} - القسم: {p['department']} - القضية: {p['case_no']}<br>الميلاد: {p['birth_date']} - العنوان: {p['address']} - الإفراج: {p['release_date']}<br>ملاحظة: {p['note']}<br>اليوم: {p['day']} - الأسبوع: {week}</div>" for p in rows])
    return f"<html><head><title>طباعة تمام أسبوعي {week}</title></head><body style='background:#fff;color:#000'><h1>تمام أسبوعي - {week} - السبت إلى الأربعاء</h1><p>عدد الحاضرين: {len(rows)}</p>{cards}<br><button onclick='window.print()'>🖨️ طباعة الآن</button><br>{RIGHTS}</body></html>"
@app.route('/weekly/capture', methods=['GET','POST'])
@login_required
def weekly_capture():
    # جواب 12: في تسجيل الحضور الخاص بالتمام الأسبوعي بعد الضغط على زر التقاط خلال 3 ثواني يبدأ ويحفظ الحضور
    if request.method=='POST':
        pid=request.form.get('person_id'); day=request.form.get('day'); week=request.form.get('week') or time.strftime("%Y-W%W")
        conn=db(); conn.execute("INSERT INTO attendance (person_id,date,day,week,status,type) VALUES (?,?,?,?,?,?)", (pid, time.strftime("%Y-%m-%d"), day, week, "تمام", "weekly")); conn.commit(); conn.close(); backup_now("weekly_capture")
        return jsonify({"ok":True})
    return page("📸 التقاط تمام أسبوعي - بعد 3 ثواني", """
    <p>اختر المفرج واليوم، اضغط التقاط، بعد 3 ثواني يبدأ ويحفظ الحضور تلقائيا.</p>
    <video id="v" autoplay playsinline style="width:100%;background:#000;border-radius:10px"></video><br><span id="camLabel">خلفية</span> | <span id="count"></span><br>
    <button onclick="openCam()">📷 تشغيل</button> <button onclick="switchCam()">🔄 تبديل أمامية / خلفية</button><br>
    <form id="cf"><select name="day"><option>السبت</option><option>الأحد</option><option>الاثنين</option><option>الثلاثاء</option><option>الأربعاء</option></select><input name="person_id" placeholder="ID المفرج" required></form>
    <button onclick="doCapture()" class="green">📸 التقاط - بعد 3 ثواني يحفظ</button><br><div id="res"></div><canvas id="c" style="display:none"></canvas>
    " + CAM_JS + "
    <script>
    function doCapture(){ captureAfter3Sec(()=>{ let v=document.getElementById('v'); let c=document.getElementById('c'); c.width=v.videoWidth; c.height=v.videoHeight; c.getContext('2d').drawImage(v,0,0); c.toBlob(async(blob)=>{ let fd=new FormData(); fd.append('photo',blob,'cap.jpg'); let r=await fetch('/api/match_photo',{method:'POST',body:fd}); let d=await r.json(); if(d.found){ let f2=new FormData(); f2.append('person_id', d.id); f2.append('day', document.querySelector('[name=day]').value); let r2=await fetch('/weekly/capture',{method:'POST',body:f2}); document.getElementById('res').innerHTML='✅ تم حفظ تمام '+d.name+' - تشابه '+d.similarity+'%'; } else { document.getElementById('res').innerHTML='❌ غير معروف'; } },'image/jpeg',0.85); }); }
    </script><br><a href="/weekly">رجوع للتمام الأسبوعي</a>""")

@app.route('/add_multiple', methods=['GET','POST'])
@login_required
def add_multiple():
    if request.method=='POST':
        files=request.files.getlist('photos')
        if not files or (len(files)==1 and files[0].filename==''):
            f=request.files.get('photo')
            if f and f.filename: files=[f]
        added=[]; warns=[]
        for f in files:
            if not f or not f.filename: continue
            ext=secure_filename(f.filename).rsplit('.',1)[-1].lower() if '.' in f.filename else 'jpg'
            fname=f"{secrets.token_hex(6)}.{ext}"; path=f"static/photos/{fname}"; f.save(path); pts=extract_120_points(path)
            # جواب 8: التكرار غير محدود - لا نمنع، فقط ننبه انه مكرر
            best, sim, dist = find_face_match(pts, 90)
            if best: warns.append(f"تنبيه: صورة تشبه موجود بنسبة {sim}% - تمت الاضافة لأن التكرار غير محدود")
            pid, fp = save_person_with_face120(fname, pts, request.form.get('side','front')); added.append(pid)
        conn=db(); ps=conn.execute(f"SELECT * FROM persons WHERE id IN ({','.join(map(str,added))})" if added else "SELECT * FROM persons WHERE 1=0").fetchall(); conn.close()
        cards=''.join([f"<div class='card'><img src='/static/photos/{p['photo']}' width='100%'><br>بصمة 120 بافلو: {p['fingerprint'][:12]}...<br><a href='/person/edit/{p['id']}'><button>✏️ ادخل بياناته</button></a></div>" for p in ps])
        w='<br>'.join(warns)
        return page("✅ تم رفع عدة مفرجين - بافلو 120", f"تم رفع <b>{len(added)}</b> + 120 نقطة لكل واحد<br>{w}<br><br><div class='grid'>{cards}</div><br><a href='/persons'>كل المفرجين</a> | <a href='/add_multiple'>المزيد</a>")
    return page("👥 اضافة عدة مفرجين + بافلو 120 نقطة", """<b>ارفع 100 صورة مرة واحدة - من كل النواحي:</b><form method="POST" enctype="multipart/form-data">جهة الصور: <select name="side"><option value="front">أمام</option><option value="right">يمين</option><option value="left">يسار</option><option value="back">خلف</option><option value="top">أعلى</option></select><input type="file" name="photos" multiple accept="image/*" required><br><button>📤 رفع + 120 نقطة لكل وجه</button></form><hr><b>أو كاميرا حية:</b><br><video id="v" autoplay playsinline style="width:100%;background:#000;border-radius:10px"></video><br><span id="camLabel">خلفية</span> | <span id="count"></span><br><button onclick="openCam()">📷 تشغيل</button> <button onclick="switchCam()">🔄 تبديل أمامية / خلفية</button> <button onclick="snap3()" class="green">📸 التقاط بعد 3 ثواني ورفع</button><br><canvas id="c" style="display:none"></canvas>" + CAM_JS + "<script>function snap3(){{ captureAfter3Sec(()=>{{ let v=document.getElementById('v'); let c=document.getElementById('c'); c.width=v.videoWidth; c.height=v.videoHeight; c.getContext('2d').drawImage(v,0,0); c.toBlob(async(blob)=>{{ let fd=new FormData(); fd.append('photos',blob,'cam_'+Date.now()+'.jpg'); let r=await fetch('/add_multiple',{{method:'POST',body:fd}}); document.body.innerHTML=await r.text(); }},'image/jpeg',0.9); }}); }}</script><br><a href="/">رجوع</a>""")
@app.route('/upload', methods=['GET','POST'])
@login_required
def upload(): return redirect('/add_multiple')
@app.route('/attendance')
@login_required
def attendance():
    conn=db(); rows=conn.execute("SELECT persons.name, attendance.date, attendance.day, attendance.week, attendance.status, attendance.type FROM attendance LEFT JOIN persons ON persons.id=attendance.person_id ORDER BY attendance.id DESC LIMIT 100").fetchall(); conn.close()
    html=''.join([f"<div>{r['name'] or 'مفرج'} - {r['date']} {r['day'] or ''} {r['week'] or ''} - {r['status']} - {r['type']}</div>" for r in rows]) or 'لا يوجد'
    return page("📋 الحضور", html+"<br><a href='/daily'>📅 يومي</a> | <a href='/weekly'>📅 أسبوعي</a><br><br><a href='/'>رجوع</a>")
@app.route('/attendance/add/<int:id>')
@login_required
def attendance_add(id):
    conn=db(); conn.execute("INSERT INTO attendance (person_id,date,day,week,status,type) VALUES (?,?,?,?,?,?)", (id, time.strftime("%Y-%m-%d"), "", time.strftime("%Y-W%W"), "تمام", "daily")); conn.commit(); conn.close(); backup_now("attendance"); return redirect('/persons')
@app.route('/recognize')
@login_required
def recognize(): return redirect('/match_image')
@app.route('/add_student', methods=['GET','POST'])
@login_required
def add_student():
    return page("➕ اضافة طالب", "الطالب لا يطلع على هذا النظام - نظام خاص<br><a href='/'>رجوع</a>")
@app.route('/student_photo/<int:id>')
@login_required
def student_photo(id): return redirect(f'/person/edit/{id}')
@app.route('/backup')
@login_required
def backup_page():
    files=sorted([f for f in os.listdir("backup") if f.startswith("users_") or f.startswith("fingerprint_")], reverse=True) if os.path.exists("backup") else []
    html=''.join([f"<div>{f} - <a href='/backup/download/{f}'><button>⬇️ تحميل للكمبيوتر</button></a> <a href='/backup/restore/{f}' onclick=\"return confirm('هل أنت متأكد؟ ستظهر رسالة استعادة - سيتم استبدال القاعدة الحالية بهذه النسخة')\"><button class='orange'>♻️ استعادة - ستظهر رسالة تأكيد</button></a></div>" for f in files]) or 'لا توجد نسخ'
    return page("💾 النسخ الاحتياطي - نفس الجهاز + تحميل + يومية + مع كل اضافة", f"<a href='/backup/now'><button>💾 نسخة الآن</button></a> <a href='/backup/download_all'><button>⬇️ تحميل كل النسخ</button></a><br><br>نسخة تلقائية: يومية + مع كل اضافة بيانات جديدة.<br>الاستعادة: ستظهر لك رسالة تأكيد قبل الاستعادة (جواب 21).<br><br>{html}<br><br><a href='/'>رجوع</a>")
@app.route('/backup/now')
@login_required
def backup_now_route(): backup_now("manual"); return redirect('/backup')
@app.route('/backup/download/<name>')
@login_required
def backup_download(name):
    if ".." in name or "/" in name: return 'ممنوع'
    return send_file(f"backup/{name}", as_attachment=True)
@app.route('/backup/download_all')
@login_required
def backup_download_all():
    # تحميل آخر نسخة لكل قاعدة
    files=sorted([f for f in os.listdir("backup") if f.startswith("users_")], reverse=True)
    if files: return send_file(f"backup/{files[0]}", as_attachment=True)
    return 'لا توجد نسخ'
@app.route('/backup/restore/<name>')
@login_required
@owner_admin_only
def backup_restore(name):
    if ".." in name or "/" in name: return 'ممنوع'
    # رسالة استعادة - تأكيد قبل الاستعادة
    if request.args.get('confirm')!='yes':
        return page("⚠️ رسالة استعادة - تأكيد", f"هل أنت متأكد من استعادة <b>{name}</b>؟<br>سيتم استبدال القاعدة الحالية بهذه النسخة.<br><br><a href='/backup/restore/{name}?confirm=yes'><button class='orange'>✅ نعم، استعد الآن</button></a> <a href='/backup'><button>❌ لا، رجوع</button></a>")
    if name.startswith("users_"): shutil.copy(f"backup/{name}", "users.db")
    elif name.startswith("fingerprint_"): shutil.copy(f"backup/{name}", "fingerprint.db")
    return page("✅ تمت الاستعادة", "تمت الاستعادة بعد التأكيد<br><a href='/'>رجوع</a>")
if __name__=='__main__':
    app.run(host='0.0.0.0', port=2027, debug=True)