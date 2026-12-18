import os, sqlite3, csv, io
from functools import wraps
from datetime import datetime
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "scrapsense.db")
UPLOAD_DIR = os.path.join(BASE, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SCRAPSENSE_SECRET", "change-this-demo-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
ALLOWED = {"png", "jpg", "jpeg", "webp"}

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
          password TEXT NOT NULL, phone TEXT DEFAULT '', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS addresses(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          label TEXT DEFAULT 'Home', recipient TEXT NOT NULL, phone TEXT DEFAULT '', line1 TEXT NOT NULL,
          line2 TEXT DEFAULT '', city TEXT NOT NULL, state TEXT NOT NULL, pin TEXT NOT NULL,
          country TEXT DEFAULT 'India', is_default INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS scraps(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          material TEXT NOT NULL, color TEXT NOT NULL, length_cm REAL DEFAULT 0, width_cm REAL DEFAULT 0,
          weight_kg REAL DEFAULT 0, condition TEXT DEFAULT 'Good', quantity INTEGER DEFAULT 1,
          status TEXT DEFAULT 'Available', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS listings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          title TEXT NOT NULL, material TEXT NOT NULL, color TEXT DEFAULT '', weight_kg REAL DEFAULT 0,
          price REAL DEFAULT 0, location TEXT DEFAULT '', description TEXT DEFAULT '',
          status TEXT DEFAULT 'Active', created_at TEXT NOT NULL);
        """)
        # A local demo account is provided only when the database is first created.
        row = c.execute("SELECT id FROM users WHERE email=?", ("demo@scrapsense.local",)).fetchone()
        if not row:
            c.execute("INSERT INTO users(name,email,password,phone,created_at) VALUES(?,?,?,?,?)",
                      ("Demo Vendor", "demo@scrapsense.local", generate_password_hash("ScrapSense123!"), "", datetime.now().isoformat(timespec="seconds")))

init_db()

def current_user():
    if "uid" not in session: return None
    with db() as c:
        return c.execute("SELECT id,name,email,phone FROM users WHERE id=?", (session["uid"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

SHELL = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} · SCRAPSENSE</title>
<style>
:root{--green:#123d32;--green2:#1e6651;--mint:#e8f3ed;--bg:#f5f7f5;--ink:#1b2924;--muted:#718078;--line:#e3eae5;--white:#fff;--gold:#d6a84f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,Segoe UI,Arial,sans-serif}
a{color:inherit;text-decoration:none}button,input,select,textarea{font:inherit}
.nav{height:68px;background:var(--green);color:white;display:flex;align-items:center;justify-content:space-between;padding:0 5%;position:sticky;top:0;z-index:5}
.brand{font-weight:850;letter-spacing:1.4px;font-size:20px}.brand span{color:#a8d5b9}.navlinks{display:flex;gap:18px;align-items:center;font-size:13px}.navlinks a{opacity:.92}.navlinks a:hover{color:#bfe4ca}
.wrap{max-width:1180px;margin:28px auto;padding:0 22px}.welcome{display:flex;justify-content:space-between;gap:20px;align-items:center;margin-bottom:24px}.eyebrow{color:var(--green2);font-weight:750;text-transform:uppercase;font-size:11px;letter-spacing:1.4px}
h1{font-size:30px;margin:5px 0 4px;line-height:1.2}h2{font-size:20px;margin:0 0 14px}h3{font-size:16px;margin:0 0 8px}.muted{color:var(--muted)}.small{font-size:12px}.grid{display:grid;gap:16px}.stats{grid-template-columns:repeat(4,1fr)}.cols{grid-template-columns:1.25fr .75fr}.three{grid-template-columns:repeat(3,1fr)}
.card{background:white;border:1px solid var(--line);border-radius:16px;padding:20px;box-shadow:0 5px 18px #173e3010}.stat{padding:18px}.stat .num{font-size:29px;font-weight:800;color:var(--green);margin-top:6px}.stat .label{font-size:12px;color:var(--muted)}
.btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:10px;padding:10px 15px;background:var(--green2);color:white;font-weight:700;cursor:pointer}.btn:hover{filter:brightness(1.08)}.btn.secondary{background:var(--mint);color:var(--green)}.btn.danger{background:#fae9e6;color:#9b352b}.btn.gold{background:#f7efd9;color:#765719}.btn.smallbtn{padding:7px 10px;font-size:12px}
.actions{display:flex;gap:8px;flex-wrap:wrap}.formgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:13px}.field{display:flex;flex-direction:column;gap:5px}.field.full{grid-column:1/-1}label{font-size:12px;font-weight:700;color:#52635a}input,select,textarea{width:100%;border:1px solid #dce5df;border-radius:9px;padding:10px 11px;background:#fff;color:var(--ink);outline:none}input:focus,select:focus,textarea:focus{border-color:#68a98b;box-shadow:0 0 0 3px #dff0e6}textarea{min-height:90px;resize:vertical}
.tablewrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:12px 10px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.6px}
.tag{display:inline-block;border-radius:99px;padding:4px 9px;background:var(--mint);color:var(--green2);font-size:11px;font-weight:750}.tag.gold{background:#f8f0dc;color:#805e1c}.tag.gray{background:#edf0ee;color:#66736b}
.flash{padding:11px 14px;border-radius:10px;margin:0 0 14px;background:#e8f3ed;color:#174d38}.flash.warning{background:#fff3d9;color:#745315}.flash.error{background:#fde9e7;color:#8c2d25}
.hero{background:linear-gradient(120deg,#123d32,#28745a);color:white;border-radius:20px;padding:28px;display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:18px}.hero h1{font-size:27px}.hero p{color:#d5e8dc;max-width:590px}.hero .orb{font-size:58px;opacity:.85}
.quick{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.quick a{padding:16px;border:1px solid var(--line);border-radius:13px;background:white}.quick strong{display:block;color:var(--green);margin:7px 0 2px}.quick .ico{font-size:23px}
.auth{min-height:calc(100vh - 68px);display:grid;place-items:center;padding:30px 18px;background:radial-gradient(circle at 20% 20%,#e1f0e6,transparent 35%),var(--bg)}.authbox{width:min(440px,100%);background:white;border:1px solid var(--line);border-radius:20px;padding:30px;box-shadow:0 18px 50px #173e3015}.authbox h1{font-size:27px}.authbox .field{margin:13px 0}.authbox .btn{width:100%;margin-top:8px}
.chatbox{height:350px;overflow:auto;background:#f7faf8;border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:12px}.bubble{padding:10px 13px;border-radius:13px;margin:8px 0;max-width:85%;background:white;border:1px solid var(--line)}.bubble.me{margin-left:auto;background:var(--mint);border-color:#d2e8da}.foot{padding:30px;text-align:center;color:var(--muted);font-size:12px}
@media(max-width:850px){.stats{grid-template-columns:repeat(2,1fr)}.cols,.three{grid-template-columns:1fr}.quick{grid-template-columns:repeat(2,1fr)}.nav{padding:0 16px}.navlinks{gap:10px;overflow:auto;max-width:70%;white-space:nowrap}.welcome{align-items:flex-start;flex-direction:column}}
@media(max-width:480px){.formgrid{grid-template-columns:1fr}.field.full{grid-column:auto}.stats{grid-template-columns:1fr 1fr}.wrap{padding:0 14px}.card{padding:16px}.navlinks{font-size:11px}.brand{font-size:16px}}
</style></head><body>
<nav class="nav"><a class="brand" href="{{ url_for('dashboard') if user else url_for('login') }}">SCRAP<span>SENSE</span></a>
<div class="navlinks">{% if user %}<a href="{{url_for('dashboard')}}">Dashboard</a><a href="{{url_for('scanner')}}">Scanner</a><a href="{{url_for('inventory')}}">Inventory</a><a href="{{url_for('recommendations')}}">Reuse ideas</a><a href="{{url_for('marketplace')}}">Marketplace</a><a href="{{url_for('analytics')}}">Analytics</a><a href="{{url_for('profile')}}">Profile</a><a href="{{url_for('chatbot')}}">Chatbot</a><a href="{{url_for('logout')}}">Logout</a>{% else %}<a href="{{url_for('login')}}">Login</a><a href="{{url_for('register')}}">Create account</a>{% endif %}</div></nav>
{% with messages=get_flashed_messages(with_categories=true) %}{% if messages %}<div class="wrap" style="margin-bottom:0">{% for category,message in messages %}<div class="flash {{category}}">{{message}}</div>{% endfor %}</div>{% endif %}{% endwith %}
{{ body|safe }}<div class="foot">SCRAPSENSE · Textile offcut intelligence and reuse platform · College demonstration prototype</div>
</body></html>
"""

def page(title, template, **ctx):
    user = current_user()
    body = render_template_string(template, user=user, **ctx)
    return render_template_string(SHELL, title=title, user=user, body=body)

@app.route("/")
def home():
    return redirect(url_for("dashboard") if current_user() else url_for("login"))

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        if not name or not email or len(password)<8:
            flash("Enter your name and email, and use a password with at least 8 characters.","error")
        else:
            try:
                with db() as c:
                    c.execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",
                              (name,email,generate_password_hash(password),datetime.now().isoformat(timespec="seconds")))
                flash("Account created. Please log in.","success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError: flash("That email already has an account. Please log in.","warning")
    return page("Create account", r"""
    <div class="auth"><div class="authbox"><div class="eyebrow">Join the circular textile network</div><h1>Create your account</h1><p class="muted">Manage offcuts, discover reuse ideas and connect with buyers.</p>
    <form method="post"><div class="field"><label>Full name</label><input name="name" required autocomplete="name"></div><div class="field"><label>Email address</label><input type="email" name="email" required autocomplete="email"></div><div class="field"><label>Password (minimum 8 characters)</label><input type="password" name="password" minlength="8" required autocomplete="new-password"></div><button class="btn">Create account</button></form><p class="small muted">Already registered? <a href="{{url_for('login')}}"><b>Log in</b></a></p></div></div>""")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
        with db() as c: u=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        if u and check_password_hash(u["password"],password):
            session.clear(); session["uid"]=u["id"]; flash("Welcome to SCRAPSENSE.","success"); return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.","error")
    return page("Login", r"""
    <div class="auth"><div class="authbox"><div class="eyebrow">Offcut intelligence platform</div><h1>Welcome back</h1><p class="muted">Sign in to manage your textile scraps.</p>
    <form method="post"><div class="field"><label>Email address</label><input type="email" name="email" required autocomplete="email"></div><div class="field"><label>Password</label><input type="password" name="password" required autocomplete="current-password"></div><button class="btn">Log in</button></form>
    <p class="small muted">New here? <a href="{{url_for('register')}}"><b>Create an account</b></a></p>
    <div class="flash" style="margin-top:18px"><b>Demo access</b><br>demo@scrapsense.local<br>ScrapSense123!</div></div></div>""")

@app.route("/logout")
def logout():
    session.clear(); flash("You have been logged out.","success"); return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    u=current_user()
    with db() as c:
        scraps=c.execute("SELECT COUNT(*) n,COALESCE(SUM(weight_kg),0) w FROM scraps WHERE user_id=?",(u["id"],)).fetchone()
        available=c.execute("SELECT COALESCE(SUM(weight_kg),0) w FROM scraps WHERE user_id=? AND status='Available'",(u["id"],)).fetchone()["w"]
        sold=c.execute("SELECT COUNT(*) n FROM listings WHERE user_id=? AND status='Sold'",(u["id"],)).fetchone()["n"]
        recent=c.execute("SELECT * FROM scraps WHERE user_id=? ORDER BY id DESC LIMIT 5",(u["id"],)).fetchall()
        active=c.execute("SELECT COUNT(*) n FROM listings WHERE user_id=? AND status='Active'",(u["id"],)).fetchone()["n"]
    return page("Dashboard", r"""
    <main class="wrap"><section class="hero"><div><div class="eyebrow" style="color:#bce3c9">Waste less. Create more.</div><h1>Hello, {{u['name']}} 👋</h1><p>Turn leftover fabric into useful resources. Track your offcuts, explore reuse opportunities and connect with local buyers.</p><div class="actions"><a class="btn" style="background:#fff;color:#164b3b" href="{{url_for('scanner')}}">＋ Scan fabric</a><a class="btn secondary" href="{{url_for('inventory')}}">Manage inventory</a></div></div><div class="orb">♻</div></section>
    <div class="grid stats">
      <div class="card stat"><div class="label">Scrap records</div><div class="num">{{scraps['n']}}</div><div class="small muted">Items tracked</div></div>
      <div class="card stat"><div class="label">Total scrap weight</div><div class="num">{{'%.2f'|format(scraps['w'])}} kg</div><div class="small muted">Across all records</div></div>
      <div class="card stat"><div class="label">Available material</div><div class="num">{{'%.2f'|format(available)}} kg</div><div class="small muted">Ready for reuse</div></div>
      <div class="card stat"><div class="label">Active listings</div><div class="num">{{active}}</div><div class="small muted">{{sold}} marked sold</div></div>
    </div>
    <h2 style="margin-top:26px">Workspace</h2><div class="quick">
      <a href="{{url_for('scanner')}}"><span class="ico">📷</span><strong>Fabric scanner</strong><span class="small muted">Upload and classify offcuts</span></a>
      <a href="{{url_for('inventory')}}"><span class="ico">🧵</span><strong>Scrap inventory</strong><span class="small muted">Record and manage stock</span></a>
      <a href="{{url_for('recommendations')}}"><span class="ico">💡</span><strong>Reuse ideas</strong><span class="small muted">Explore product suggestions</span></a>
      <a href="{{url_for('marketplace')}}"><span class="ico">🛍️</span><strong>Marketplace</strong><span class="small muted">List material for buyers</span></a>
      <a href="{{url_for('analytics')}}"><span class="ico">📊</span><strong>Analytics</strong><span class="small muted">Review waste data</span></a>
      <a href="{{url_for('chatbot')}}"><span class="ico">💬</span><strong>Scrap assistant</strong><span class="small muted">Ask textile reuse questions</span></a>
      <a href="{{url_for('profile')}}"><span class="ico">👤</span><strong>Your profile</strong><span class="small muted">Personal details and addresses</span></a>
      <a href="{{url_for('report')}}"><span class="ico">📄</span><strong>Download report</strong><span class="small muted">Export your records as CSV</span></a>
    </div>
    <div class="card" style="margin-top:18px"><div class="welcome"><div><h2>Recently added scraps</h2><div class="small muted">Your latest inventory entries</div></div><a class="btn secondary" href="{{url_for('inventory')}}">View inventory</a></div>
    {% if recent %}<div class="tablewrap"><table><tr><th>Material</th><th>Colour</th><th>Weight</th><th>Status</th></tr>{% for r in recent %}<tr><td>{{r['material']}}</td><td>{{r['color']}}</td><td>{{r['weight_kg']}} kg</td><td><span class="tag">{{r['status']}}</span></td></tr>{% endfor %}</table></div>{% else %}<p class="muted">No scraps recorded yet. Add your first fabric offcut to get started.</p>{% endif %}</div></main>
    """, u=u, scraps=scraps, available=available, sold=sold, active=active, recent=recent)

@app.route("/profile", methods=["GET","POST"])
@login_required
def profile():
    u=current_user()
    if request.method=="POST":
        name=request.form.get("name","").strip(); phone=request.form.get("phone","").strip()
        if not name: flash("Name cannot be empty.","error")
        else:
            with db() as c: c.execute("UPDATE users SET name=?,phone=? WHERE id=?",(name,phone,u["id"]))
            flash("Profile updated.","success"); return redirect(url_for("profile"))
    with db() as c: addresses=c.execute("SELECT * FROM addresses WHERE user_id=? ORDER BY is_default DESC,id DESC",(u["id"],)).fetchall()
    return page("Profile", r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Account settings</div><h1>My profile</h1><p class="muted">Manage your personal details and saved delivery or pickup addresses.</p></div></div>
    <div class="grid cols"><section class="card"><h2>Personal information</h2><form method="post" class="formgrid"><div class="field full"><label>Full name</label><input name="name" value="{{u['name']}}" required></div><div class="field full"><label>Email address</label><input value="{{u['email']}}" disabled><span class="small muted">Email is used as your account login.</span></div><div class="field full"><label>Phone number</label><input name="phone" value="{{u['phone'] or ''}}" placeholder="Enter mobile number"></div><div class="field full"><button class="btn">Save profile</button></div></form></section>
    <section class="card"><h2>Account overview</h2><p><span class="muted">Account email</span><br><b>{{u['email']}}</b></p><p><span class="muted">Saved addresses</span><br><b>{{addresses|length}}</b></p><p class="small muted">Use your addresses for marketplace pickup and delivery coordination in this prototype.</p></section></div>
    <section class="card" style="margin-top:18px"><div class="welcome"><div><h2>Address book</h2><p class="small muted">Add more than one address and choose a default address.</p></div><a class="btn" href="{{url_for('add_address')}}">＋ Add address</a></div>
    {% if addresses %}<div class="grid three">{% for a in addresses %}<div class="card" style="background:#fbfdfb"><div class="welcome"><b>{{a['label']}}</b>{% if a['is_default'] %}<span class="tag">Default</span>{% endif %}</div><b>{{a['recipient']}}</b><br>{{a['line1']}}{% if a['line2'] %}, {{a['line2']}}{% endif %}<br>{{a['city']}}, {{a['state']}} - {{a['pin']}}<br>{{a['country']}}<br><span class="small muted">{{a['phone']}}</span><div class="actions" style="margin-top:12px"><a class="btn secondary smallbtn" href="{{url_for('edit_address',aid=a['id'])}}">Edit</a><form method="post" action="{{url_for('delete_address',aid=a['id'])}}" onsubmit="return confirm('Delete this address?')"><button class="btn danger smallbtn">Delete</button></form><form method="post" action="{{url_for('default_address',aid=a['id'])}}"><button class="btn gold smallbtn">Set default</button></form></div></div>{% endfor %}</div>{% else %}<p class="muted">No saved addresses yet.</p>{% endif %}</section></main>
    """, u=u, addresses=addresses)

ADDRESS_FORM = r"""
<main class="wrap"><div class="welcome"><div><div class="eyebrow">Address book</div><h1>{{heading}}</h1><p class="muted">Enter the complete address for pickup or delivery coordination.</p></div></div>
<section class="card"><form method="post" class="formgrid">
<div class="field"><label>Address label</label><select name="label"><option {{'selected' if a and a['label']=='Home'}}>Home</option><option {{'selected' if a and a['label']=='Work'}}>Work</option><option {{'selected' if a and a['label']=='Other'}}>Other</option></select></div>
<div class="field"><label>Recipient name</label><input name="recipient" value="{{a['recipient'] if a else ''}}" required></div>
<div class="field"><label>Phone number</label><input name="phone" value="{{a['phone'] if a else ''}}"></div>
<div class="field"><label>House / building, street</label><input name="line1" value="{{a['line1'] if a else ''}}" required></div>
<div class="field full"><label>Landmark / area (optional)</label><input name="line2" value="{{a['line2'] if a else ''}}"></div>
<div class="field"><label>City</label><input name="city" value="{{a['city'] if a else ''}}" required></div>
<div class="field"><label>State</label><input name="state" value="{{a['state'] if a else ''}}" required></div>
<div class="field"><label>PIN code</label><input name="pin" value="{{a['pin'] if a else ''}}" required></div>
<div class="field"><label>Country</label><input name="country" value="{{a['country'] if a else 'India'}}" required></div>
<div class="field full"><label><input type="checkbox" name="is_default" value="1" style="width:auto" {{'checked' if a and a['is_default']}}> Set as default address</label></div>
<div class="field full"><div class="actions"><button class="btn">Save address</button><a class="btn secondary" href="{{url_for('profile')}}">Cancel</a></div></div>
</form></section></main>
"""
def address_save(aid=None):
    u=current_user(); f=request.form
    values=(f.get("label","Home"),f.get("recipient","").strip(),f.get("phone","").strip(),f.get("line1","").strip(),f.get("line2","").strip(),f.get("city","").strip(),f.get("state","").strip(),f.get("pin","").strip(),f.get("country","India").strip(),1 if f.get("is_default") else 0)
    if not all([values[1],values[3],values[5],values[6],values[7],values[8]]):
        flash("Please complete all required address fields.","error"); return None
    with db() as c:
        if values[9]: c.execute("UPDATE addresses SET is_default=0 WHERE user_id=?",(u["id"],))
        if aid:
            c.execute("""UPDATE addresses SET label=?,recipient=?,phone=?,line1=?,line2=?,city=?,state=?,pin=?,country=?,is_default=? WHERE id=? AND user_id=?""",values+(aid,u["id"]))
        else:
            c.execute("""INSERT INTO addresses(user_id,label,recipient,phone,line1,line2,city,state,pin,country,is_default) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",(u["id"],)+values)
            if c.execute("SELECT COUNT(*) FROM addresses WHERE user_id=?",(u["id"],)).fetchone()[0]==1:
                c.execute("UPDATE addresses SET is_default=1 WHERE user_id=?",(u["id"],))
    return redirect(url_for("profile"))

@app.route("/addresses/add",methods=["GET","POST"])
@login_required
def add_address():
    if request.method=="POST":
        result=address_save()
        if result: flash("Address saved.","success"); return result
    return page("Add address",ADDRESS_FORM,heading="Add a new address",a=None)

@app.route("/addresses/<int:aid>/edit",methods=["GET","POST"])
@login_required
def edit_address(aid):
    u=current_user()
    with db() as c: a=c.execute("SELECT * FROM addresses WHERE id=? AND user_id=?",(aid,u["id"])).fetchone()
    if not a: flash("Address not found.","error"); return redirect(url_for("profile"))
    if request.method=="POST":
        result=address_save(aid)
        if result: flash("Address updated.","success"); return result
    return page("Edit address",ADDRESS_FORM,heading="Edit address",a=a)

@app.route("/addresses/<int:aid>/delete",methods=["POST"])
@login_required
def delete_address(aid):
    with db() as c: c.execute("DELETE FROM addresses WHERE id=? AND user_id=?",(aid,session["uid"]))
    flash("Address deleted.","success"); return redirect(url_for("profile"))

@app.route("/addresses/<int:aid>/default",methods=["POST"])
@login_required
def default_address(aid):
    with db() as c:
        c.execute("UPDATE addresses SET is_default=0 WHERE user_id=?",(session["uid"],))
        c.execute("UPDATE addresses SET is_default=1 WHERE id=? AND user_id=?",(aid,session["uid"]))
    flash("Default address updated.","success"); return redirect(url_for("profile"))

@app.route("/inventory",methods=["GET","POST"])
@login_required
def inventory():
    u=current_user()
    if request.method=="POST":
        try:
            with db() as c:
                c.execute("""INSERT INTO scraps(user_id,material,color,length_cm,width_cm,weight_kg,condition,quantity,status,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",(u["id"],request.form["material"],request.form["color"],float(request.form.get("length_cm") or 0),float(request.form.get("width_cm") or 0),float(request.form.get("weight_kg") or 0),request.form.get("condition","Good"),int(request.form.get("quantity") or 1),request.form.get("status","Available"),datetime.now().isoformat(timespec="seconds")))
            flash("Scrap added to inventory.","success"); return redirect(url_for("inventory"))
        except (ValueError,KeyError): flash("Please check the inventory details.","error")
    with db() as c: rows=c.execute("SELECT * FROM scraps WHERE user_id=? ORDER BY id DESC",(u["id"],)).fetchall()
    return page("Inventory",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Material tracking</div><h1>Scrap inventory</h1><p class="muted">Record fabric type, dimensions, weight and condition.</p></div></div>
    <div class="grid cols"><section class="card"><h2>Add fabric scrap</h2><form method="post" class="formgrid">
    <div class="field"><label>Material</label><select name="material"><option>Cotton</option><option>Wool</option><option>Silk</option><option>Polyester</option><option>Denim</option><option>Blended</option><option>Other</option></select></div>
    <div class="field"><label>Colour</label><input name="color" required placeholder="e.g. Navy blue"></div>
    <div class="field"><label>Length (cm)</label><input type="number" step="0.1" min="0" name="length_cm"></div><div class="field"><label>Width (cm)</label><input type="number" step="0.1" min="0" name="width_cm"></div>
    <div class="field"><label>Weight (kg)</label><input type="number" step="0.01" min="0" name="weight_kg" required></div><div class="field"><label>Quantity / pieces</label><input type="number" min="1" value="1" name="quantity"></div>
    <div class="field"><label>Condition</label><select name="condition"><option>Good</option><option>Damaged</option><option>Mixed</option></select></div><div class="field"><label>Status</label><select name="status"><option>Available</option><option>Reserved</option><option>Reused</option></select></div>
    <div class="field full"><button class="btn">＋ Add to inventory</button></div></form></section>
    <section class="card"><h2>Segregation guide</h2><p><span class="tag">Cotton</span> Keep dry; group by colour and thickness.</p><p><span class="tag">Wool</span> Keep clean and separate from synthetic fibres.</p><p><span class="tag">Silk</span> Store gently to avoid damage.</p><p class="small muted">Physical segregation is performed by the vendor. This website records the category and recommends storage groups.</p></section></div>
    <section class="card" style="margin-top:18px"><h2>Recorded scraps ({{rows|length}})</h2>{% if rows %}<div class="tablewrap"><table><tr><th>Material</th><th>Colour</th><th>Size</th><th>Weight</th><th>Qty</th><th>Condition</th><th>Status</th><th></th></tr>{% for r in rows %}<tr><td>{{r['material']}}</td><td>{{r['color']}}</td><td>{{r['length_cm']}} × {{r['width_cm']}} cm</td><td>{{r['weight_kg']}} kg</td><td>{{r['quantity']}}</td><td>{{r['condition']}}</td><td><span class="tag">{{r['status']}}</span></td><td><form method="post" action="{{url_for('delete_scrap',sid=r['id'])}}" onsubmit="return confirm('Delete this scrap record?')"><button class="btn danger smallbtn">Delete</button></form></td></tr>{% endfor %}</table></div>{% else %}<p class="muted">Your inventory is empty. Add your first scrap record.</p>{% endif %}</section></main>
    """,rows=rows)

@app.route("/inventory/<int:sid>/delete",methods=["POST"])
@login_required
def delete_scrap(sid):
    with db() as c: c.execute("DELETE FROM scraps WHERE id=? AND user_id=?",(sid,session["uid"]))
    flash("Scrap record deleted.","success"); return redirect(url_for("inventory"))

@app.route("/scanner",methods=["GET","POST"])
@login_required
def scanner():
    result=None; image=None
    if request.method=="POST":
        f=request.files.get("fabric_image")
        material=request.form.get("material","Cotton")
        if f and f.filename:
            ext=f.filename.rsplit(".",1)[-1].lower() if "." in f.filename else ""
            if ext not in ALLOWED: flash("Upload JPG, PNG or WEBP image only.","error")
            else:
                filename=secure_filename(f"{session['uid']}_{int(datetime.now().timestamp())}_{f.filename}")
                f.save(os.path.join(UPLOAD_DIR,filename)); image=url_for("static",filename="uploads/"+filename)
                result={"material":material,"group":"Natural fibre" if material in ["Cotton","Wool","Silk"] else "Synthetic / blended group","advice":{"Cotton":"Group by colour and thickness; keep clean and dry.","Wool":"Keep separate from cotton and store away from moisture.","Silk":"Store gently in a clean, dry container.","Polyester":"Keep separate from natural fibres; check recycling options.","Denim":"Group by thickness and shade.","Blended":"Label as blended; avoid mixing with pure-fibre batches.","Other":"Manually verify the fibre before final segregation."}.get(material,"Manually verify the fibre."),"note":"Demonstration workflow: the material is selected by the user. This prototype does not run a trained image-recognition model."}
    return page("Fabric scanner",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Visual intake</div><h1>Fabric scanner</h1><p class="muted">Upload an offcut photo and select the material to see segregation guidance.</p></div></div>
    <div class="grid cols"><section class="card"><h2>Scan a fabric sample</h2><form method="post" enctype="multipart/form-data"><div class="field"><label>Fabric image</label><input type="file" name="fabric_image" accept="image/png,image/jpeg,image/webp" required></div><div class="field" style="margin-top:13px"><label>Material (confirm manually)</label><select name="material"><option>Cotton</option><option>Wool</option><option>Silk</option><option>Polyester</option><option>Denim</option><option>Blended</option><option>Other</option></select></div><button class="btn" style="margin-top:15px">Analyse sample</button></form></section>
    <section class="card"><h2>How this demo works</h2><p>1. Upload a clear fabric photo.</p><p>2. Select or verify the fabric material.</p><p>3. Review the suggested segregation group.</p><p class="small muted">A real automated scanner would require a trained and tested computer-vision model. This prototype demonstrates the user workflow honestly.</p></section></div>
    {% if result %}<section class="card" style="margin-top:18px"><div class="eyebrow">Scan result</div><h2>{{result.material}} · {{result.group}}</h2>{% if image %}<img src="{{image}}" style="max-width:240px;max-height:180px;border-radius:12px;object-fit:cover">{% endif %}<p><b>Segregation advice:</b> {{result.advice}}</p><p class="small muted">{{result.note}}</p><a class="btn" href="{{url_for('inventory')}}">Add details to inventory</a></section>{% endif %}</main>
    """,result=result,image=image)

@app.route("/recommendations")
@login_required
def recommendations():
    ideas=[
    ("Cotton","Reusable cleaning cloths, patchwork bags, stuffing for cushions","Group by colour; stitch or bundle suitable pieces."),
    ("Wool","Small felt items, coasters, decorative patches","Keep clean; use suitable felting or patchwork methods."),
    ("Silk","Hair accessories, small pouches, decorative accents","Use clean, larger pieces for accessories."),
    ("Denim","Patches, tote bags, organisers","Combine similar weights and reinforce seams."),
    ("Polyester","Stuffing, craft components, suitable textile recycling","Check fibre composition and local recycling options."),
    ("Blended","Patchwork products, craft items, mixed-fibre reuse","Label composition as blended; do not claim pure-fibre recycling.")
    ]
    return page("Reuse recommendations",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Circular design ideas</div><h1>Reuse recommendations</h1><p class="muted">Practical product ideas based on the material category.</p></div></div>
    <div class="grid three">{% for material,products,advice in ideas %}<div class="card"><span class="tag">{{material}}</span><h2 style="margin-top:12px">{{products}}</h2><p class="muted">{{advice}}</p><div class="small muted">Suggestion guide · Check size, condition and buyer requirements before production.</div></div>{% endfor %}</div></main>
    """,ideas=ideas)

@app.route("/marketplace",methods=["GET","POST"])
@login_required
def marketplace():
    u=current_user()
    if request.method=="POST":
        try:
            with db() as c:
                c.execute("""INSERT INTO listings(user_id,title,material,color,weight_kg,price,location,description,created_at)
                VALUES(?,?,?,?,?,?,?,?,?)""",(u["id"],request.form["title"].strip(),request.form["material"],request.form.get("color",""),float(request.form.get("weight_kg") or 0),float(request.form.get("price") or 0),request.form.get("location",""),request.form.get("description",""),datetime.now().isoformat(timespec="seconds")))
            flash("Your scrap listing is live in the demo marketplace.","success"); return redirect(url_for("marketplace"))
        except (ValueError,KeyError): flash("Please check listing details.","error")
    with db() as c: listings=c.execute("SELECT l.*,u.name seller FROM listings l JOIN users u ON u.id=l.user_id ORDER BY l.id DESC").fetchall()
    return page("Marketplace",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Community exchange</div><h1>Scrap marketplace</h1><p class="muted">List reusable offcuts and discover materials offered by the community.</p></div></div>
    <div class="grid cols"><section class="card"><h2>Create a listing</h2><form method="post" class="formgrid"><div class="field full"><label>Listing title</label><input name="title" required placeholder="e.g. Cotton offcuts bundle"></div><div class="field"><label>Material</label><select name="material"><option>Cotton</option><option>Wool</option><option>Silk</option><option>Polyester</option><option>Denim</option><option>Blended</option><option>Other</option></select></div><div class="field"><label>Colour</label><input name="color"></div><div class="field"><label>Weight (kg)</label><input type="number" step="0.01" min="0" name="weight_kg"></div><div class="field"><label>Price per kg (₹)</label><input type="number" step="0.01" min="0" name="price"></div><div class="field full"><label>Pickup location</label><input name="location" placeholder="City / area"></div><div class="field full"><label>Description</label><textarea name="description"></textarea></div><div class="field full"><button class="btn">Publish listing</button></div></form></section>
    <section class="card"><h2>Marketplace note</h2><p>Listings are demonstration records stored locally in this prototype.</p><p>Contact, payment, shipping and live buyer-seller messaging are not connected to external services.</p><span class="tag gold">Demo marketplace</span></section></div>
    <section class="card" style="margin-top:18px"><h2>Available listings</h2>{% if listings %}<div class="grid three">{% for l in listings %}<div class="card" style="background:#fbfdfb"><div class="welcome"><span class="tag">{{l['material']}}</span><span class="tag gray">{{l['status']}}</span></div><h3>{{l['title']}}</h3><p class="muted">{{l['color']}} · {{l['weight_kg']}} kg</p><div style="font-size:21px;font-weight:800;color:var(--green)">₹{{'%.2f'|format(l['price'])}} <span class="small muted">/ kg</span></div><p class="small muted">{{l['location']}} · Seller: {{l['seller']}}</p><p>{{l['description']}}</p>{% if l['user_id']==u['id'] and l['status']=='Active' %}<form method="post" action="{{url_for('mark_sold',lid=l['id'])}}"><button class="btn secondary smallbtn">Mark as sold</button></form>{% endif %}</div>{% endfor %}</div>{% else %}<p class="muted">No listings yet. Publish the first one.</p>{% endif %}</section></main>
    """,listings=listings,u=u)

@app.route("/marketplace/<int:lid>/sold",methods=["POST"])
@login_required
def mark_sold(lid):
    with db() as c: c.execute("UPDATE listings SET status='Sold' WHERE id=? AND user_id=?",(lid,session["uid"]))
    flash("Listing marked as sold.","success"); return redirect(url_for("marketplace"))

@app.route("/analytics")
@login_required
def analytics():
    u=current_user()
    with db() as c:
        rows=c.execute("SELECT material,COUNT(*) count,COALESCE(SUM(weight_kg),0) weight FROM scraps WHERE user_id=? GROUP BY material ORDER BY weight DESC",(u["id"],)).fetchall()
        total=c.execute("SELECT COALESCE(SUM(weight_kg),0) FROM scraps WHERE user_id=?",(u["id"],)).fetchone()[0]
        reused=c.execute("SELECT COALESCE(SUM(weight_kg),0) FROM scraps WHERE user_id=? AND status='Reused'",(u["id"],)).fetchone()[0]
    return page("Analytics",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Material insights</div><h1>Waste analytics</h1><p class="muted">A summary of the inventory data entered in your account.</p></div><a class="btn secondary" href="{{url_for('report')}}">Download CSV</a></div>
    <div class="grid stats"><div class="card stat"><div class="label">Total tracked</div><div class="num">{{'%.2f'|format(total)}} kg</div></div><div class="card stat"><div class="label">Marked reused</div><div class="num">{{'%.2f'|format(reused)}} kg</div></div><div class="card stat"><div class="label">Reuse share</div><div class="num">{{'%.0f'|format((reused/total*100) if total else 0)}}%</div></div><div class="card stat"><div class="label">Material groups</div><div class="num">{{rows|length}}</div></div></div>
    <section class="card" style="margin-top:18px"><h2>Material-wise breakdown</h2>{% if rows %}{% for r in rows %}<div style="margin:16px 0"><div class="welcome" style="margin-bottom:5px"><b>{{r['material']}}</b><span class="muted">{{'%.2f'|format(r['weight'])}} kg · {{r['count']}} records</span></div><div style="height:12px;background:#edf2ee;border-radius:99px;overflow:hidden"><div style="height:12px;width:{{(r['weight']/total*100) if total else 0}}%;background:#28745a;border-radius:99px"></div></div></div>{% endfor %}{% else %}<p class="muted">Add inventory records to see analytics.</p>{% endif %}<p class="small muted">Environmental impact is not calculated here because a reliable impact factor depends on fibre, processing and local conditions. Avoid treating weight alone as a verified carbon or water saving.</p></section></main>
    """,rows=rows,total=total,reused=reused)

@app.route("/report")
@login_required
def report():
    u=current_user()
    with db() as c: rows=c.execute("SELECT material,color,length_cm,width_cm,weight_kg,quantity,condition,status,created_at FROM scraps WHERE user_id=? ORDER BY id",(u["id"],)).fetchall()
    output=io.StringIO(); w=csv.writer(output); w.writerow(["Material","Colour","Length_cm","Width_cm","Weight_kg","Quantity","Condition","Status","Created_at"])
    for r in rows: w.writerow(list(r))
    mem=io.BytesIO(output.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name="scrapsense_inventory_report.csv")

@app.route("/chatbot",methods=["GET","POST"])
@login_required
def chatbot():
    answer=None; question=""
    if request.method=="POST":
        question=request.form.get("question","").strip()
        q=question.lower()
        if any(x in q for x in ["cotton","cotten"]): answer="For cotton offcuts, sort by colour and thickness, keep them dry, and consider cleaning cloths, patchwork bags, cushion filling or quilting pieces depending on size and condition."
        elif "wool" in q: answer="Keep wool scraps separate from other fibres and protect them from moisture. Suitable pieces may be used for felt crafts, coasters, patches or small accessories."
        elif "silk" in q: answer="Store silk scraps gently in a clean, dry place. Larger clean pieces can be used for hair accessories, pouches or decorative details."
        elif any(x in q for x in ["sell","market","buyer"]): answer="Create a listing in Marketplace with material, colour, weight, price and pickup location. This demo stores listings locally; it does not process real payments or contact buyers."
        elif any(x in q for x in ["segregat","sort"]): answer="Start by separating known fibre types (cotton, wool, silk, synthetic and blended). Then group by colour, thickness, size and condition. Label uncertain blends for manual verification."
        elif any(x in q for x in ["scan","image","photo"]): answer="Open Fabric Scanner, upload a clear photo and select the material you have identified. The current prototype demonstrates the workflow; it does not automatically recognise fibres from pixels."
        else: answer="I can help with textile segregation, fabric reuse ideas, inventory and marketplace workflows. Try asking about cotton, wool, silk, sorting scraps or listing material for sale."
    return page("Scrap assistant",r"""
    <main class="wrap"><div class="welcome"><div><div class="eyebrow">Textile reuse helper</div><h1>ScrapSense assistant</h1><p class="muted">Ask basic questions about sorting, storing, reusing and listing fabric offcuts.</p></div></div>
    <section class="card"><div class="chatbox">{% if question %}<div class="bubble me">{{question}}</div><div class="bubble"><b>ScrapSense assistant</b><br>{{answer}}</div>{% else %}<div class="bubble"><b>ScrapSense assistant</b><br>Hello! Ask me about cotton, wool, silk, segregation, reuse ideas or the marketplace.</div>{% endif %}</div>
    <form method="post"><div class="field"><label>Your question</label><input name="question" required value="{{question}}" placeholder="e.g. How should I segregate cotton scraps?"></div><button class="btn" style="margin-top:12px">Send message</button></form>
    <p class="small muted" style="margin-top:14px">This is a rule-based demo assistant, not a live ChatGPT connection. Responses are generated from built-in guidance.</p></section></main>
    """,question=question,answer=answer)

@app.errorhandler(413)
def too_large(e):
    flash("Image is too large. Please upload an image smaller than 8 MB.","error")
    return redirect(url_for("scanner"))

@app.errorhandler(404)
def not_found(e):
    return page("Page not found",'<main class="wrap"><section class="card"><h1>Page not found</h1><p class="muted">The page may have moved.</p><a class="btn" href="/">Return to SCRAPSENSE</a></section></main>'),404

if __name__ == "__main__":
    # Port 8000 is used instead of 5000 to avoid common Windows port reservation conflicts.
    app.run(host="127.0.0.1", port=8000, debug=False)
