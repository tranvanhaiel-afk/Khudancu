# -*- coding: utf-8 -*-
"""
PHAN MEM QUAN LY KHU DAN CU 2.0
Chay tren Android bang Pydroid 3:
1. Cai Flask: pip install flask
2. Mo file nay trong Pydroid 3 va bam Run.
3. Mo Chrome: http://127.0.0.1:5000

Du lieu duoc luu trong khu_pho_v2.db (tach rieng voi ban cu).
"""
from flask import Flask, request, redirect, url_for, render_template_string, flash, send_file, Response
import sqlite3
import csv
import io
import os
from datetime import datetime
from contextlib import closing

app = Flask(__name__)
app.secret_key = "doi_chuoi_bao_mat_nay_sau_khi_cai_dat"
BASE_DIR = os.environ.get("ANDROID_PRIVATE") or os.path.dirname(os.path.abspath(__file__))
os.makedirs(BASE_DIR, exist_ok=True)
DB_PATH = os.path.join(BASE_DIR, "khu_pho_v2.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with closing(get_db()) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS households (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            house_number TEXT,
            address TEXT,
            head_name TEXT,
            phone TEXT,
            notes TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS residents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            household_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            dob TEXT,
            gender TEXT,
            ethnicity TEXT,
            religion TEXT,
            education TEXT,
            marital_status TEXT,
            previous_residence TEXT,
            relation TEXT,
            occupation TEXT,
            citizen_id TEXT,
            phone TEXT,
            residence_status TEXT DEFAULT 'Thường trú',
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(household_id) REFERENCES households(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_resident_name ON residents(full_name);
        CREATE INDEX IF NOT EXISTS idx_resident_cccd ON residents(citizen_id);
        CREATE INDEX IF NOT EXISTS idx_household_code ON households(code);
        """)
        db.commit()

BASE = """
<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quản lý khu dân cư 2.0</title>
<style>
*{box-sizing:border-box}body{font-family:Arial,sans-serif;background:#f3f5f8;margin:0;color:#202733}
header{background:#145b9e;color:white;padding:16px;text-align:center}
header h2{margin:0 0 6px;font-size:21px}nav{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:12px}
a.btn,button{background:#1769aa;color:white;border:0;border-radius:7px;padding:10px 13px;text-decoration:none;display:inline-block;font-size:14px;cursor:pointer}
a.gray{background:#566575}a.green,button.green{background:#18834b}a.red,button.red{background:#b83232}
main{max-width:1050px;margin:18px auto;padding:0 12px}.card{background:white;border-radius:10px;padding:15px;margin-bottom:14px;box-shadow:0 1px 5px #0001}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.stat{background:#e8f2fc;padding:15px;border-radius:9px;text-align:center}
.stat b{font-size:25px;color:#145b9e;display:block;margin-top:5px}
input,select,textarea{width:100%;padding:11px;border:1px solid #cbd2da;border-radius:6px;margin:5px 0 12px;font-size:15px;background:white}
label{font-weight:bold;font-size:14px}h3{margin-top:0;color:#145b9e}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px 7px;border-bottom:1px solid #e5e8ec;text-align:left;vertical-align:top}th{background:#edf3f8}
.small{font-size:13px;color:#5e6873}.actions{display:flex;gap:6px;flex-wrap:wrap}.notice{padding:10px;background:#fff3cd;border-radius:6px;margin-bottom:10px}
@media(max-width:600px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:repeat(3,1fr)}.stat{padding:10px 4px;font-size:12px}.stat b{font-size:20px}table{font-size:12px}th,td{padding:7px 4px}.hide-mobile{display:none}}
</style></head><body>
<header><h2>PHẦN MỀM QUẢN LÝ KHU DÂN CƯ</h2><div>Phiên bản 2.0</div>
<nav><a class="btn" href="/">Trang chủ</a><a class="btn" href="/household/add">Thêm hộ</a>
<a class="btn" href="/search">Tìm kiếm</a><a class="btn" href="/export.csv">Xuất CSV</a>
<a class="btn gray" href="/backup">Sao lưu</a></nav></header>
<main>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="notice">{{m}}</div>{% endfor %}{% endwith %}
{{content|safe}}
</main></body></html>
"""

def page(content, **kwargs):
    return render_template_string(BASE, content=render_template_string(content, **kwargs))

@app.route("/")
def home():
    with closing(get_db()) as db:
        households = db.execute("SELECT COUNT(*) FROM households").fetchone()[0]
        residents = db.execute("SELECT COUNT(*) FROM residents").fetchone()[0]
        men = db.execute("SELECT COUNT(*) FROM residents WHERE gender='Nam'").fetchone()[0]
        women = db.execute("SELECT COUNT(*) FROM residents WHERE gender='Nữ'").fetchone()[0]
        rows = db.execute("""
            SELECT h.*, COUNT(r.id) AS member_count
            FROM households h LEFT JOIN residents r ON r.household_id=h.id
            GROUP BY h.id ORDER BY h.id DESC LIMIT 100
        """).fetchall()
    content = """
    <div class="card"><div class="stats">
    <div class="stat">Số hộ<b>{{households}}</b></div>
    <div class="stat">Nhân khẩu<b>{{residents}}</b></div>
    <div class="stat">Nam / Nữ<b>{{men}} / {{women}}</b></div></div></div>
    <div class="card"><h3>Danh sách hộ gia đình</h3>
    <p><a class="btn green" href="/household/add">+ Thêm hộ gia đình</a></p>
    {% if rows %}<table><tr><th>Mã hộ</th><th>Địa chỉ / Chủ hộ</th><th>Số người</th><th></th></tr>
    {% for h in rows %}<tr><td>{{h.code}}</td><td>{{h.house_number or ''}} {{h.address or ''}}<br><b>{{h.head_name or ''}}</b></td>
    <td>{{h.member_count}}</td><td><a class="btn" href="/household/{{h.id}}">Mở</a></td></tr>{% endfor %}</table>
    {% else %}<p>Chưa có hộ gia đình. Hãy bấm “Thêm hộ”.</p>{% endif %}</div>
    """
    return page(content, households=households, residents=residents, men=men, women=women, rows=rows)

@app.route("/household/add", methods=["GET", "POST"])
def household_add():
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if not code:
            flash("Vui lòng nhập mã hộ.")
        else:
            try:
                with closing(get_db()) as db:
                    db.execute("""INSERT INTO households(code,house_number,address,head_name,phone,notes,created_at)
                    VALUES(?,?,?,?,?,?,?)""", (code, request.form.get("house_number","").strip(),
                    request.form.get("address","").strip(), request.form.get("head_name","").strip(),
                    request.form.get("phone","").strip(), request.form.get("notes","").strip(),
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                    db.commit()
                flash("Đã thêm hộ gia đình.")
                return redirect(url_for("home"))
            except sqlite3.IntegrityError:
                flash("Mã hộ này đã tồn tại. Hãy nhập mã khác.")
    return page(FORM_HOUSEHOLD, title="Thêm hộ gia đình", action="Thêm hộ")

FORM_HOUSEHOLD = """
<div class="card"><h3>{{title}}</h3><form method="post">
<div class="grid">
<div><label>Mã hộ *</label><input name="code" required placeholder="Ví dụ: KP001"></div>
<div><label>Số nhà</label><input name="house_number"></div>
<div><label>Địa chỉ</label><input name="address"></div>
<div><label>Họ tên chủ hộ</label><input name="head_name"></div>
<div><label>Số điện thoại liên hệ</label><input name="phone" inputmode="tel"></div>
</div><label>Ghi chú</label><textarea name="notes" rows="2"></textarea>
<button class="green">{{action}}</button> <a class="btn gray" href="/">Quay lại</a></form></div>
"""

@app.route("/household/<int:hid>")
def household_detail(hid):
    with closing(get_db()) as db:
        h = db.execute("SELECT * FROM households WHERE id=?", (hid,)).fetchone()
        people = db.execute("SELECT * FROM residents WHERE household_id=? ORDER BY full_name", (hid,)).fetchall()
    if not h:
        flash("Không tìm thấy hộ.")
        return redirect(url_for("home"))
    content = """
    <div class="card"><h3>Thông tin hộ gia đình</h3>
    <p><b>Mã hộ:</b> {{h.code}}<br><b>Số nhà:</b> {{h.house_number or ''}}<br>
    <b>Địa chỉ:</b> {{h.address or ''}}<br><b>Chủ hộ:</b> {{h.head_name or ''}}<br>
    <b>Điện thoại:</b> {{h.phone or ''}}<br><b>Ghi chú:</b> {{h.notes or ''}}</p>
    <div class="actions"><a class="btn green" href="/household/{{h.id}}/resident/add">+ Thêm nhân khẩu</a>
    <a class="btn" href="/household/{{h.id}}/edit">Sửa thông tin hộ</a></div></div>
    <div class="card"><h3>Danh sách nhân khẩu ({{people|length}})</h3>
    {% if people %}<table><tr><th>Họ tên / Quan hệ</th><th>Ngày sinh / Giới tính</th><th class="hide-mobile">CCCD / Điện thoại</th><th></th></tr>
    {% for p in people %}<tr><td><b>{{p.full_name}}</b><br>{{p.relation or ''}}<br><span class="small">{{p.residence_status or ''}}</span></td>
    <td>{{p.dob or ''}}<br>{{p.gender or ''}}</td><td class="hide-mobile">{{p.citizen_id or ''}}<br>{{p.phone or ''}}</td>
    <td><a class="btn" href="/resident/{{p.id}}/edit">Sửa</a></td></tr>{% endfor %}</table>
    {% else %}<p>Hộ này chưa có nhân khẩu.</p>{% endif %}</div>
    """
    return page(content, h=h, people=people)

@app.route("/household/<int:hid>/edit", methods=["GET","POST"])
def household_edit(hid):
    with closing(get_db()) as db:
        h = db.execute("SELECT * FROM households WHERE id=?", (hid,)).fetchone()
        if not h:
            flash("Không tìm thấy hộ.")
            return redirect(url_for("home"))
        if request.method == "POST":
            code = request.form.get("code","").strip()
            try:
                db.execute("""UPDATE households SET code=?,house_number=?,address=?,head_name=?,phone=?,notes=? WHERE id=?""",
                (code,request.form.get("house_number",""),request.form.get("address",""),
                 request.form.get("head_name",""),request.form.get("phone",""),request.form.get("notes",""),hid))
                db.commit()
                flash("Đã cập nhật hộ.")
                return redirect(url_for("household_detail",hid=hid))
            except sqlite3.IntegrityError:
                flash("Mã hộ đã được sử dụng.")
    return page(FORM_HOUSEHOLD_EDIT, h=h)

FORM_HOUSEHOLD_EDIT = """
<div class="card"><h3>Sửa thông tin hộ</h3><form method="post"><div class="grid">
<div><label>Mã hộ *</label><input name="code" required value="{{h.code}}"></div>
<div><label>Số nhà</label><input name="house_number" value="{{h.house_number or ''}}"></div>
<div><label>Địa chỉ</label><input name="address" value="{{h.address or ''}}"></div>
<div><label>Chủ hộ</label><input name="head_name" value="{{h.head_name or ''}}"></div>
<div><label>Điện thoại</label><input name="phone" value="{{h.phone or ''}}"></div></div>
<label>Ghi chú</label><textarea name="notes">{{h.notes or ''}}</textarea>
<button class="green">Lưu thay đổi</button> <a class="btn gray" href="/household/{{h.id}}">Quay lại</a>
</form></div>
"""

RESIDENT_FIELDS = [
    ("full_name","Họ và tên *"),("dob","Ngày sinh"),("gender","Giới tính"),
    ("ethnicity","Dân tộc"),("religion","Tôn giáo"),("education","Trình độ học vấn"),
    ("marital_status","Tình trạng hôn nhân"),("previous_residence","Nơi thường trú trước đây"),
    ("relation","Quan hệ với chủ hộ"),("occupation","Nghề nghiệp"),
    ("citizen_id","Số CCCD"),("phone","Số điện thoại"),("residence_status","Tình trạng cư trú"),
    ("notes","Ghi chú")
]

RESIDENT_FORM = """
<div class="card"><h3>{{title}}</h3><form method="post"><div class="grid">
<div><label>Họ và tên *</label><input name="full_name" required value="{{p.full_name if p else ''}}"></div>
<div><label>Ngày sinh</label><input type="date" name="dob" value="{{p.dob if p else ''}}"></div>
<div><label>Giới tính</label><select name="gender"><option value="">-- Chọn --</option>{% for x in ['Nam','Nữ','Khác'] %}<option {% if p and p.gender==x %}selected{% endif %}>{{x}}</option>{% endfor %}</select></div>
<div><label>Dân tộc</label><input name="ethnicity" value="{{p.ethnicity if p else ''}}"></div>
<div><label>Tôn giáo</label><input name="religion" value="{{p.religion if p else ''}}"></div>
<div><label>Trình độ học vấn</label><input name="education" value="{{p.education if p else ''}}"></div>
<div><label>Tình trạng hôn nhân</label><select name="marital_status"><option value="">-- Chọn --</option>{% for x in ['Chưa kết hôn','Đã kết hôn','Ly hôn','Góa'] %}<option {% if p and p.marital_status==x %}selected{% endif %}>{{x}}</option>{% endfor %}</select></div>
<div><label>Nơi thường trú trước đây</label><input name="previous_residence" value="{{p.previous_residence if p else ''}}"></div>
<div><label>Quan hệ với chủ hộ</label><input name="relation" value="{{p.relation if p else ''}}" placeholder="Chủ hộ, vợ, chồng, con..."></div>
<div><label>Nghề nghiệp</label><input name="occupation" value="{{p.occupation if p else ''}}"></div>
<div><label>Số CCCD</label><input name="citizen_id" inputmode="numeric" value="{{p.citizen_id if p else ''}}"></div>
<div><label>Số điện thoại</label><input name="phone" inputmode="tel" value="{{p.phone if p else ''}}"></div>
<div><label>Tình trạng cư trú</label><select name="residence_status">{% for x in ['Thường trú','Tạm trú','Tạm vắng','Đã chuyển đi'] %}<option {% if p and p.residence_status==x %}selected{% endif %}>{{x}}</option>{% endfor %}</select></div>
</div><label>Ghi chú</label><textarea name="notes" rows="2">{{p.notes if p else ''}}</textarea>
<button class="green">Lưu nhân khẩu</button> <a class="btn gray" href="{{back}}">Quay lại</a></form></div>
"""

@app.route("/household/<int:hid>/resident/add", methods=["GET","POST"])
def resident_add(hid):
    with closing(get_db()) as db:
        h = db.execute("SELECT id FROM households WHERE id=?", (hid,)).fetchone()
        if not h:
            flash("Không tìm thấy hộ.")
            return redirect(url_for("home"))
        if request.method == "POST":
            vals = [request.form.get(k,"").strip() for k,_ in RESIDENT_FIELDS]
            with closing(get_db()) as db2:
                db2.execute("""INSERT INTO residents(household_id,full_name,dob,gender,ethnicity,religion,education,
                marital_status,previous_residence,relation,occupation,citizen_id,phone,residence_status,notes,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (hid,*vals,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                db2.commit()
            flash("Đã thêm nhân khẩu.")
            return redirect(url_for("household_detail",hid=hid))
    return page(RESIDENT_FORM,title="Thêm nhân khẩu",p=None,back=url_for("household_detail",hid=hid))

@app.route("/resident/<int:rid>/edit", methods=["GET","POST"])
def resident_edit(rid):
    with closing(get_db()) as db:
        p = db.execute("SELECT * FROM residents WHERE id=?", (rid,)).fetchone()
        if not p:
            flash("Không tìm thấy nhân khẩu.")
            return redirect(url_for("home"))
        hid = p["household_id"]
        if request.method == "POST":
            vals = [request.form.get(k,"").strip() for k,_ in RESIDENT_FIELDS]
            db.execute("""UPDATE residents SET full_name=?,dob=?,gender=?,ethnicity=?,religion=?,education=?,
            marital_status=?,previous_residence=?,relation=?,occupation=?,citizen_id=?,phone=?,residence_status=?,notes=?
            WHERE id=?""", (*vals,rid))
            db.commit()
            flash("Đã cập nhật nhân khẩu.")
            return redirect(url_for("household_detail",hid=hid))
    return page(RESIDENT_FORM,title="Sửa hồ sơ nhân khẩu",p=p,back=url_for("household_detail",hid=hid))

@app.route("/resident/<int:rid>/delete", methods=["POST"])
def resident_delete(rid):
    with closing(get_db()) as db:
        p = db.execute("SELECT household_id FROM residents WHERE id=?", (rid,)).fetchone()
        if p:
            hid = p["household_id"]
            db.execute("DELETE FROM residents WHERE id=?", (rid,))
            db.commit()
            flash("Đã xóa nhân khẩu.")
            return redirect(url_for("household_detail",hid=hid))
    return redirect(url_for("home"))

@app.route("/household/<int:hid>/delete", methods=["POST"])
def household_delete(hid):
    with closing(get_db()) as db:
        db.execute("DELETE FROM households WHERE id=?", (hid,))
        db.commit()
    flash("Đã xóa hộ và toàn bộ nhân khẩu thuộc hộ.")
    return redirect(url_for("home"))

@app.route("/search", methods=["GET","POST"])
def search():
    q = request.values.get("q","").strip()
    rows = []
    if q:
        like = "%" + q + "%"
        with closing(get_db()) as db:
            rows = db.execute("""
            SELECT r.*,h.code,h.house_number,h.address FROM residents r
            JOIN households h ON h.id=r.household_id
            WHERE r.full_name LIKE ? OR r.citizen_id LIKE ? OR r.phone LIKE ?
            OR h.code LIKE ? OR h.house_number LIKE ? OR h.address LIKE ?
            ORDER BY r.full_name LIMIT 500
            """,(like,like,like,like,like,like)).fetchall()
    content = """
    <div class="card"><h3>Tìm kiếm hộ gia đình / nhân khẩu</h3><form method="get">
    <input name="q" value="{{q}}" placeholder="Nhập họ tên, CCCD, điện thoại, mã hộ, số nhà...">
    <button class="green">Tìm kiếm</button></form>
    {% if q %}<p>Kết quả: {{rows|length}}</p>{% endif %}
    {% if rows %}<table><tr><th>Họ tên</th><th>Mã hộ / Địa chỉ</th><th>CCCD / Điện thoại</th><th></th></tr>
    {% for r in rows %}<tr><td>{{r.full_name}}</td><td>{{r.code}}<br>{{r.house_number or ''}} {{r.address or ''}}</td>
    <td>{{r.citizen_id or ''}}<br>{{r.phone or ''}}</td><td><a class="btn" href="/household/{{r.household_id}}">Mở hộ</a></td></tr>{% endfor %}</table>
    {% elif q %}<p>Không tìm thấy kết quả.</p>{% endif %}</div>
    """
    return page(content,q=q,rows=rows)

@app.route("/export.csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Ma ho","So nha","Dia chi","Chu ho","Ho ten","Ngay sinh","Gioi tinh","Dan toc","Ton giao",
    "Hoc van","Hon nhan","Noi thuong tru truoc day","Quan he","Nghe nghiep","CCCD","Dien thoai","Tinh trang cu tru"])
    with closing(get_db()) as db:
        rows = db.execute("""SELECT h.code,h.house_number,h.address,h.head_name,r.full_name,r.dob,r.gender,
        r.ethnicity,r.religion,r.education,r.marital_status,r.previous_residence,r.relation,r.occupation,
        r.citizen_id,r.phone,r.residence_status FROM households h LEFT JOIN residents r ON h.id=r.household_id
        ORDER BY h.code,r.full_name""").fetchall()
        for row in rows:
            writer.writerow(list(row))
    data = "\ufeff" + output.getvalue()
    return Response(data, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition":"attachment; filename=danhsach_khudancu.csv"})

@app.route("/backup")
def backup():
    if not os.path.exists(DB_PATH):
        flash("Chưa có cơ sở dữ liệu để sao lưu.")
        return redirect(url_for("home"))
    return send_file(DB_PATH, as_attachment=True, download_name="sao_luu_khu_pho_v2.db")

@app.route("/restore", methods=["GET","POST"])
def restore():
    if request.method == "POST":
        f = request.files.get("backup_file")
        if not f or not f.filename.endswith(".db"):
            flash("Vui lòng chọn tệp sao lưu có đuôi .db.")
        else:
            # Tao ban du phong truoc khi thay the
            if os.path.exists(DB_PATH):
                import shutil
                shutil.copy2(DB_PATH, DB_PATH + ".before_restore")
            f.save(DB_PATH)
            flash("Đã nạp tệp sao lưu. Hãy kiểm tra dữ liệu.")
            return redirect(url_for("home"))
    return page("""<div class="card"><h3>Phục hồi dữ liệu</h3>
    <p>Chỉ chọn tệp sao lưu của phần mềm Quản lý khu dân cư 2.0.</p>
    <form method="post" enctype="multipart/form-data"><input type="file" name="backup_file" accept=".db" required>
    <button class="green">Phục hồi</button></form></div>""")

def run_server():
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)

if __name__ == "__main__":
    run_server()
