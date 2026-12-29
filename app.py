import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user

app= Flask(__name__)
app.config['SECRET_KEY'] = '@2026Yekyawtun4488'

# ပုံများ သိမ်းဆည်းမည့် Folder လမ်းကြောင်းနှင့် ခွင့်ပြုထားသော File Type များ
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Upload folder မရှိသေးပါက အလိုအလျောက် ဆောက်ပေးခြင်း
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_NAME = 'portfolio.db'

def get_db_connection():
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blog_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            category TEXT DEFAULT 'General',
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            image TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('SELECT * FROM users WHERE username = ?', ('ykt4488',))
    if not cursor.fetchone():
        cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)', ('ykt4488', 'Yekyawtun4488'))
    
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# LOGIN SETUP
# ---------------------------------------------------------
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username, password):
        self.id = id
        self.username = username
        self.password = password

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    user_data = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if user_data:
        return User(id=user_data['id'], username=user_data['username'], password=user_data['password'])
    return None

# ---------------------------------------------------------
# PUBLIC BLOG ROUTES
# ---------------------------------------------------------
@app.route('/blog')
def blog_list():
    conn = get_db_connection()
    posts = conn.execute('SELECT * FROM blog_posts ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('blog/index.html', posts=posts)

@app.route('/blog/<slug>')
def blog_detail(slug):
    conn = get_db_connection()
    post = conn.execute('SELECT * FROM blog_posts WHERE slug = ?', (slug,)).fetchone()
    conn.close()
    if post is None:
        return "Post Not Found", 404
    return render_template('blog/detail.html', post=post)

# ---------------------------------------------------------
# ADMIN ROUTES (POST WITH IMAGE UPLOAD)
# ---------------------------------------------------------
@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        if user and user['password'] == password:
            login_user(User(id=user['id'], username=user['username'], password=user['password']))
            return redirect(url_for('admin_dashboard'))
        flash('Invalid Username or Password', 'error')
    return render_template('admin/login.html')

@app.route('/admin/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('blog_list'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    conn = get_db_connection()
    posts = conn.execute('SELECT * FROM blog_posts ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin/dashboard.html', posts=posts)

@app.route('/admin/post/new', methods=['GET', 'POST'])
@login_required
def new_post():
    if request.method == 'POST':
        title = request.form.get('title')
        slug = request.form.get('slug').lower().replace(' ', '-')
        category = request.form.get('category')
        summary = request.form.get('summary')
        content = request.form.get('content')
        
        # Image Upload ကို ကိုင်တွယ်ခြင်း
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # ဖိုင်နာမည်တူရင် မထပ်အောင် Timestamp ပေါင်းပေးခြင်း
                import time
                filename = f"{int(time.time())}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_filename = filename

        conn = get_db_connection()
        # SQL Query ဖြင့် Image Filename ပါဝင်အောင် INSERT လုပ်ခြင်း
        conn.execute(
            'INSERT INTO blog_posts (title, slug, category, summary, content, image) VALUES (?, ?, ?, ?, ?, ?)',
            (title, slug, category, summary, content, image_filename)
        )
        conn.commit()
        conn.close()
        return redirect(url_for('admin_dashboard'))
        
    return render_template('admin/new_post.html')

@app.route('/admin/post/delete/<int:id>', methods=['POST'])
@login_required
def delete_post(id):
    conn = get_db_connection()
    # ပုံရှိပါက static/uploads/ ထဲမှ ဖိုင်ပါ ဖျက်ပေးခြင်း
    post = conn.execute('SELECT image FROM blog_posts WHERE id = ?', (id,)).fetchone()
    if post and post['image']:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], post['image'])
        if os.path.exists(image_path):
            os.remove(image_path)

    conn.execute('DELETE FROM blog_posts WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/')
def home():
    return render_template('index.html')

@app.route('/education')
def education():
    return render_template('education.html')

@app.route('/work-gallery')
def work_gallery():
    return render_template('work-gallery.html')

@app.route('/skills')
def skills():
    return render_template('skills.html')

@app.route('/about')
def personal_information():
    return render_template('personal-information.html')



@app.route('/osha-professional')
def osha_professional():
    return render_template('osha-professional.html')

@app.route('/internal-audit-training')
def internal_audit_training():
    return render_template('internal-audit-training.html')

@app.route('/osha-rm')
def osha_rm():
    return render_template('osha-rm.html')

@app.route('/electrical-equipment-control')
def electrical_equipment_control():
    return render_template('electrical-equipment-control.html')

@app.route('/m-e-working-drawing-training')
def m_e_working_drawing_training():
    return render_template('m-e-working-drawing-training.html')

@app.route('/m-e-theory-design-calculation-revit')
def m_e_theory_design_calculation_revit():
    return render_template('m-e-theory-design-calculation-revit.html')

@app.route('/frp-tank-replacement')
def frp_tank_replacement():
    return render_template('frp-tank-replacement.html')

@app.route('/conveyor-installation')
def conveyor_installation():
    return render_template('conveyor_installation.html')

@app.route('/motor-replacement')
def motor_replacement():
    return render_template('motor-replacement.html')

@app.route('/layout-relocation')
def layout_relocation():
    return render_template('layout-relocation.html')

@app.route('/duct-cleaning')
def duct_cleaning():
    return render_template('flexible-duct-cleaning.html')

@app.route('/cip-machine-modification')
def cip_machine_modification():
    return render_template('cip-machine-modification.html')

@app.route('/magnet-wheel-replacement')
def magnet_wheel_replacement():
    return render_template('magnet wheel replacement.html')

@app.route('/chiller-and-ice-bank-installation')
def chiller_and_ice_bank_installation():
    return render_template('chiller-and-ice-bank-installation.html')

@app.route('/machine-installation')
def machine_installation():
    return render_template('machine-installation.html')

@app.route('/machine-modification')
def machine_modification():
    return render_template('machine-modification.html')

@app.route('/quality-inspection')
def quality_inspection():
    return render_template('quality-inspection.html')

@app.route('/maintenance-work')
def maintenance_work():
    return render_template('maintenance-work.html')

@app.route('/share-chemical-safety')
def share_chemical_safety():
    return render_template('share-chemical-safety.html')

@app.route('/inspection-by-FGLLID')
def inspection_by_FGLLID():
    return render_template('inspection-by-FGLLID.html')

@app.route('/morning-meeting')
def morning_meeting():
    return render_template('morning-meeting.html')

@app.route('/training')
def training():
    return render_template('training.html')

@app.route('/P&S-model')
def ps_model():
    return render_template('P&S model.html')

@app.route('/ACMV')
def acmv():
    return render_template('ACMV.html')

@app.route('/plumbing')
def plumbing():
    return render_template('plumbing.html')

@app.route('/fire-fighting')
def fire_fighting():
    return render_template('fire-fighting.html')

@app.route('/lighting-and-power')
def lighting_and_power():
    return render_template('lighting-and-power.html')

if __name__ == '__main__':
    app.run(debug=True)