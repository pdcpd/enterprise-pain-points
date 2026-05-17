import sqlite3
import os
import json
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, jsonify, g,
    send_file, Response
)
from dotenv import load_dotenv
from marketing import marketing_bp, init_marketing_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', os.urandom(24).hex())

# ── Database helpers ──────────────────────────────────────────

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'app.db')


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.executescript('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            industry TEXT,
            contact_name TEXT NOT NULL,
            contact_phone TEXT,
            contact_email TEXT,
            pain_point_1 TEXT NOT NULL,
            pain_point_2 TEXT,
            pain_point_3 TEXT,
            ai_wish TEXT,
            pain_category TEXT,
            status TEXT DEFAULT 'pending',
            reward_level TEXT,
            reward_status TEXT DEFAULT 'none',
            admin_notes TEXT,
            is_public INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS site_config (
            key TEXT PRIMARY KEY,
            value TEXT
        );

        INSERT OR IGNORE INTO admin_users (username, password_hash)
        VALUES ('admin', 'pbkdf2:sha256:600000$' || 'setup' || '$change_this_password');
    ''')
    db.commit()
    db.close()


# Ensure admin user can login with default credentials on first run
def setup_admin():
    db = get_db()
    admin = db.execute("SELECT * FROM admin_users WHERE username='admin'").fetchone()
    if admin and admin['password_hash'] == 'pbkdf2:sha256:600000$setup$change_this_password':
        # Set a default password using werkzeug if available, else a simple hash
        try:
            from werkzeug.security import generate_password_hash
            db.execute(
                "UPDATE admin_users SET password_hash=? WHERE username='admin'",
                (generate_password_hash('admin123'),)
            )
            db.commit()
        except ImportError:
            pass


# ── Auth decorator ────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('请先登录', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# ── Routes ────────────────────────────────────────────────────

@app.route('/')
def index():
    db = get_db()
    public_count = db.execute("SELECT COUNT(*) as c FROM submissions WHERE is_public=1").fetchone()['c']
    total_count = db.execute("SELECT COUNT(*) as c FROM submissions").fetchone()['c']
    recent_public = db.execute(
        "SELECT * FROM submissions WHERE is_public=1 ORDER BY created_at DESC LIMIT 10"
    ).fetchall()
    # Stats by category
    categories = db.execute(
        "SELECT pain_category, COUNT(*) as c FROM submissions WHERE pain_category IS NOT NULL GROUP BY pain_category ORDER BY c DESC"
    ).fetchall()

    # Load site config for prize info
    config = {}
    rows = db.execute("SELECT key, value FROM site_config").fetchall()
    for row in rows:
        config[row['key']] = row['value']

    return render_template(
        'index.html',
        total_count=total_count,
        public_count=public_count,
        recent_public=recent_public,
        categories=categories,
        config=config
    )


@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        company = request.form.get('company_name', '').strip()
        contact = request.form.get('contact_name', '').strip()
        phone = request.form.get('contact_phone', '').strip()
        email = request.form.get('contact_email', '').strip()
        p1 = request.form.get('pain_point_1', '').strip()
        p2 = request.form.get('pain_point_2', '').strip()
        p3 = request.form.get('pain_point_3', '').strip()
        wish = request.form.get('ai_wish', '').strip()
        industry = request.form.get('industry', '').strip()

        errors = []
        if not company:
            errors.append('请输入企业名称')
        if not contact:
            errors.append('请输入联系人姓名')
        if not p1:
            errors.append('请至少填写一个痛点')

        if errors:
            return jsonify({'ok': False, 'errors': errors}), 400

        db = get_db()
        db.execute(
            '''INSERT INTO submissions
               (company_name, industry, contact_name, contact_phone, contact_email,
                pain_point_1, pain_point_2, pain_point_3, ai_wish)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (company, industry, contact, phone, email, p1, p2, p3, wish)
        )
        db.commit()

        return jsonify({'ok': True, 'message': '提交成功！感谢您参与企业痛点征集活动。'})

    return render_template('submit.html')


@app.route('/list')
def public_list():
    db = get_db()
    page = request.args.get('page', 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page

    submissions = db.execute(
        "SELECT * FROM submissions WHERE is_public=1 ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (per_page, offset)
    ).fetchall()

    total = db.execute("SELECT COUNT(*) as c FROM submissions WHERE is_public=1").fetchone()['c']
    total_pages = max(1, (total + per_page - 1) // per_page)

    return render_template('public_list.html', submissions=submissions, page=page, total_pages=total_pages)


# ── Admin routes ──────────────────────────────────────────────

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        db = get_db()
        user = db.execute("SELECT * FROM admin_users WHERE username=?", (username,)).fetchone()

        if user:
            try:
                from werkzeug.security import check_password_hash
                if check_password_hash(user['password_hash'], password):
                    session['admin_logged_in'] = True
                    session['admin_username'] = username
                    flash('登录成功', 'success')
                    return redirect(url_for('admin_dashboard'))
            except ImportError:
                if password == user['password_hash']:
                    session['admin_logged_in'] = True
                    session['admin_username'] = username
                    return redirect(url_for('admin_dashboard'))

        flash('用户名或密码错误', 'danger')

    return render_template('admin/login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('admin_login'))


@app.route('/admin')
@login_required
def admin_dashboard():
    db = get_db()

    # Stats
    total = db.execute("SELECT COUNT(*) as c FROM submissions").fetchone()['c']
    pending = db.execute("SELECT COUNT(*) as c FROM submissions WHERE status='pending'").fetchone()['c']
    reviewed = db.execute("SELECT COUNT(*) as c FROM submissions WHERE status='reviewed'").fetchone()['c']
    solved = db.execute("SELECT COUNT(*) as c FROM submissions WHERE status='solved'").fetchone()['c']

    today_count = db.execute(
        "SELECT COUNT(*) as c FROM submissions WHERE date(created_at)=date('now')"
    ).fetchone()['c']

    # Recent
    recent = db.execute("SELECT * FROM submissions ORDER BY created_at DESC LIMIT 10").fetchall()

    # Category breakdown
    categories = db.execute(
        "SELECT pain_category, COUNT(*) as c FROM submissions WHERE pain_category IS NOT NULL GROUP BY pain_category ORDER BY c DESC"
    ).fetchall()

    return render_template(
        'admin/dashboard.html',
        total=total, pending=pending, reviewed=reviewed, solved=solved,
        today_count=today_count, recent=recent, categories=categories
    )


@app.route('/admin/submissions')
@login_required
def admin_submissions():
    db = get_db()
    status_filter = request.args.get('status', '')
    category_filter = request.args.get('category', '')
    search = request.args.get('search', '').strip()

    query = "SELECT * FROM submissions WHERE 1=1"
    params = []

    if status_filter:
        query += " AND status=?"
        params.append(status_filter)
    if category_filter:
        query += " AND pain_category=?"
        params.append(category_filter)
    if search:
        query += " AND (company_name LIKE ? OR contact_name LIKE ? OR pain_point_1 LIKE ?)"
        s = f'%{search}%'
        params.extend([s, s, s])

    query += " ORDER BY created_at DESC"

    submissions = db.execute(query, params).fetchall()
    categories = db.execute(
        "SELECT DISTINCT pain_category FROM submissions WHERE pain_category IS NOT NULL ORDER BY pain_category"
    ).fetchall()

    return render_template('admin/submissions.html', submissions=submissions, categories=categories,
                           status_filter=status_filter, category_filter=category_filter, search=search)


@app.route('/admin/submission/<int:id>', methods=['GET', 'POST'])
@login_required
def admin_submission_detail(id):
    db = get_db()
    sub = db.execute("SELECT * FROM submissions WHERE id=?", (id,)).fetchone()
    if not sub:
        flash('记录不存在', 'danger')
        return redirect(url_for('admin_submissions'))

    if request.method == 'POST':
        pain_category = request.form.get('pain_category', '').strip()
        status = request.form.get('status', 'pending')
        reward_level = request.form.get('reward_level', '').strip()
        reward_status = request.form.get('reward_status', 'none')
        admin_notes = request.form.get('admin_notes', '').strip()
        is_public = 1 if request.form.get('is_public') else 0

        db.execute(
            '''UPDATE submissions SET
               pain_category=?, status=?, reward_level=?, reward_status=?,
               admin_notes=?, is_public=?, updated_at=CURRENT_TIMESTAMP
               WHERE id=?''',
            (pain_category, status, reward_level, reward_status, admin_notes, is_public, id)
        )
        db.commit()
        flash('更新成功', 'success')
        return redirect(url_for('admin_submission_detail', id=id))

    all_categories = [
        '营销获客', '生产管理', '财务税务', '客户服务',
        '内部管理', '技术研发', '人力资源', '供应链物流',
        'IT信息化', '融资贷款', '其他'
    ]
    return render_template('admin/submission_detail.html', sub=sub, all_categories=all_categories)


@app.route('/admin/export')
@login_required
def admin_export():
    db = get_db()
    rows = db.execute("SELECT * FROM submissions ORDER BY created_at DESC").fetchall()

    import csv, io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'ID', '企业名称', '行业', '联系人', '电话', '邮箱',
        '痛点1', '痛点2', '痛点3', 'AI期望', '分类',
        '状态', '奖项等级', '奖励状态', '公开', '创建时间'
    ])
    for r in rows:
        writer.writerow([
            r['id'], r['company_name'], r['industry'], r['contact_name'],
            r['contact_phone'], r['contact_email'], r['pain_point_1'],
            r['pain_point_2'], r['pain_point_3'], r['ai_wish'],
            r['pain_category'], r['status'], r['reward_level'],
            r['reward_status'], r['is_public'], r['created_at']
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv; charset=utf-8-sig',
        headers={'Content-Disposition': 'attachment; filename=enterprise_pain_points.csv'}
    )


@app.route('/admin/make-public/<int:id>')
@login_required
def make_public(id):
    db = get_db()
    db.execute("UPDATE submissions SET is_public=1, updated_at=CURRENT_TIMESTAMP WHERE id=?", (id,))
    db.commit()
    return jsonify({'ok': True})


@app.route('/admin/delete/<int:id>', methods=['POST'])
@login_required
def delete_submission(id):
    db = get_db()
    db.execute("DELETE FROM submissions WHERE id=?", (id,))
    db.commit()
    flash('已删除', 'success')
    return redirect(url_for('admin_submissions'))


# ── Stats API ─────────────────────────────────────────────────

@app.route('/api/stats')
def api_stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) as c FROM submissions").fetchone()['c']
    categories = db.execute(
        "SELECT pain_category, COUNT(*) as c FROM submissions WHERE pain_category IS NOT NULL GROUP BY pain_category"
    ).fetchall()

    # Last 7 days
    daily = db.execute(
        '''SELECT date(created_at) as d, COUNT(*) as c
           FROM submissions
           WHERE created_at >= date('now', '-7 days')
           GROUP BY date(created_at) ORDER BY d'''
    ).fetchall()

    return jsonify({
        'total': total,
        'categories': [{'name': r['pain_category'], 'count': r['c']} for r in categories],
        'daily': [{'date': r['d'], 'count': r['c']} for r in daily]
    })


# ── Template context processor ────────────────────────────

@app.context_processor
def inject_now():
    return {'now': datetime.now}


# ── Register blueprints ──────────────────────────────────────

app.register_blueprint(marketing_bp)


# ── Init and run ──────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    with app.app_context():
        setup_admin()
        init_marketing_db()
    port = int(os.getenv('PORT', 5000))
    print(f' * 启动成功！端口: {port}')
    print(' * 公开访问: http://localhost:{}'.format(port))
    print(' * 管理后台: http://localhost:{}/admin/login'.format(port))
    print(' * 默认账号: admin / admin123')
    app.run(debug=True, host='0.0.0.0', port=port)
