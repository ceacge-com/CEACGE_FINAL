import os, secrets, io, base64, json
from flask import Flask, request, redirect, session, render_template_string, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'CEACGE-V28-15'
basedir = os.path.abspath(os.path.dirname(__file__)) 
UPLOAD_FOLDER = os.path.join(basedir, "fotos")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
DATABASE_URL = os.environ.get('DATABASE_URL')
USE_PG = DATABASE_URL and 'postgres' in DATABASE_URL

PLAN = {
    "1 ESBA": ["Lengua Espanola","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Educacion Fisica","Musica","Dibujo","Religion/Etica"],
    "2 ESBA": ["Lengua Espanola","Matematicas","Historia","Geografia","Biologia","Fisica y Quimica","Ingles","Frances","Ed. Fisica","Tecnologia"],
    "3 ESBA": ["Lengua y Literatura","Matematicas","Historia de GE y Africa","Biologia","Fisica","Quimica","Ingles","Frances","Filosofia","Ed. Fisica","Informatica"],
    "4 ESBA": ["Lengua y Literatura","Matematicas","Historia Contemporanea","Biologia","Fisica","Quimica","Ingles","Frances","Filosofia","Economia","Informatica"],
    "1 BACH - Ciencias": ["Lengua y Literatura","Matematicas I","Fisica","Quimica","Biologia","Ingles","Filosofia","Ed. Fisica","Informatica","Historia de Africa y de G.E","Literatura Universal"],
    "1 BACH - Letras": ["Lengua y Literatura","Historia del Mundo","Filosofia","Literatura Universal","Ingles","Frances","Geografia Humana","Economia","Latin","Historia de Africa y de G.E"],
    "1 BACH - Tecnico": ["Lengua y Literatura","Matematicas Aplicadas","Contabilidad","Economia de Empresa","Informatica de Gestion","Ingles","Filosofia","Tecnologia Industrial"],
    "2 BACH - Ciencias": ["Lengua y Literatura","Matematicas II","Fisica II","Quimica II","Biologia II","Ingles II","Historia de GE","Filosofia II","Lengua Espanola","Historia","Historia de la Filosofia","Idioma"],
    "2 BACH - Letras": ["Lengua y Literatura II","Historia de GE","Filosofia II","Literatura Espanola","Ingles II","Latin II","Geografia de GE","Historia del Arte","Lengua Espanola","Historia","Idioma"],
    "2 BACH - Tecnico": ["Matematicas Financieras","Contabilidad II","Informatica II","Economia y Organizacion","Derecho Empresarial","Ingles II","Historia de GE","Proyecto Final"],
    "1 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
    "2 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
    "3 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
    "4 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
    "5 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
    "6 Primaria": ["Lengua","Matematicas","Ciencias Sociales","Ciencias Naturales","Ingles","Frances","Ed. Fisica","Musica","Dibujo"],
}
ANIOS_ACADEMICOS = ["1 ESBA","2 ESBA","3 ESBA","4 ESBA","1 BACH - Ciencias","1 BACH - Letras","1 BACH - Tecnico","2 BACH - Ciencias","2 BACH - Letras","2 BACH - Tecnico"]
ANIOS_PRIMARIA = ["1 Primaria","2 Primaria","3 Primaria","4 Primaria","5 Primaria","6 Primaria"]

def nota_color(n):
    try:
        s=str(n).replace(',','.').strip()
        if not s: return ""
        return "color:#d00000;font-weight:bold;background:#ffe0e0" if float(s)<5 else "color:#0a7d00;font-weight:bold;background:#e7f3ff"
    except: return "font-weight:bold"
def get_conn():
    if USE_PG:
        import psycopg2, psycopg2.extras
        url = DATABASE_URL.replace('postgres://','postgresql://',1) if DATABASE_URL.startswith('postgres://') else DATABASE_URL
        return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
    else:
        import sqlite3
        conn = sqlite3.connect(os.path.join(basedir, "ceacge.db"))
        conn.row_factory = sqlite3.Row
        return conn
def adapt(q): return q.replace('?','%s') if USE_PG else q
def gen_codigo(p):
    import datetime
    return f"{p}-{datetime.datetime.now().strftime('%H%M%S')}-{secrets.token_hex(2).upper()}"
def gen_qr(txt):
    try:
        import qrcode
        img=qrcode.make(txt)
        b=io.BytesIO(); img.save(b,format='PNG')
        return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()
    except:
        import urllib.parse
        return f"https://api.qrserver.com/v1/create-qr-code/?size=200x200&data={urllib.parse.quote(txt)}"
def get_foto_html(d, width=220, height=270):
    foto_nombre = d.get('foto') if isinstance(d,dict) else None
    foto_data = d.get('foto_data') if isinstance(d,dict) else None
    if foto_data and len(foto_data) > 100:
        if foto_data.startswith('data:'): return f"<img src='{foto_data}' style='width:{width}px;height:{height}px;object-fit:cover;border-radius:8px;border:3px solid #0d6efd'>"
        else: return f"<img src='data:image/jpeg;base64,{foto_data}' style='width:{width}px;height:{height}px;object-fit:cover;border-radius:8px;border:3px solid #0d6efd'>"
    if foto_nombre:
        ruta = os.path.join(UPLOAD_FOLDER, foto_nombre)
        if os.path.exists(ruta): return f"<img src='/fotos/{foto_nombre}' style='width:{width}px;height:{height}px;object-fit:cover;border-radius:8px;border:3px solid #0d6efd'>"
    return "<div class='border p-5 text-muted text-center' style='width:220px'>Sin foto carnet</div>"

# --- SEGURIDAD V28.15: solo admin puede editar/eliminar ---
def es_admin():
    return session.get('rol') == 'admin'
def solo_admin_msg():
    return render_template_string(BASE, content="<div class='alert alert-danger'><b>Solo el Admin puede hacer eso.</b><br>Tu usuario es de Centro: solo puedes ver y añadir alumnos, no editar ni eliminar la base de datos.</div><a href='/dashboard' class='btn btn-secondary'>Volver al Menu</a>")

def init_db():
    conn=get_conn(); cur=conn.cursor()
    try:
        if USE_PG:
            cur.execute("CREATE TABLE IF NOT EXISTS usuarios (id SERIAL PRIMARY KEY, usuario TEXT UNIQUE, password TEXT, rol TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS centros (id SERIAL PRIMARY KEY, nombre TEXT, codigo TEXT UNIQUE, localidad TEXT, contacto TEXT, email TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS alumnos (id SERIAL PRIMARY KEY, nombre TEXT, apellidos TEXT, lugar_nacimiento TEXT, distrito TEXT, provincia TEXT, telefono TEXT, email TEXT, centro TEXT, anio TEXT, codigo_alumno TEXT UNIQUE, foto TEXT, centro_codigo TEXT, curso TEXT, observaciones TEXT, foto_data TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS alumnos_primaria (id SERIAL PRIMARY KEY, nombre TEXT, apellidos TEXT, foto TEXT, codigo_alumno TEXT UNIQUE, centro TEXT, anio TEXT, centro_codigo TEXT, foto_data TEXT, curso TEXT, nombre_completo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_trimestres (id SERIAL PRIMARY KEY, alumno_codigo TEXT, curso TEXT, datos TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_historico (id SERIAL PRIMARY KEY, alumno_codigo TEXT, anio_academico TEXT, curso TEXT, datos TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS selectividad (id SERIAL PRIMARY KEY, alumno_codigo TEXT, fase TEXT, asignatura TEXT, nota TEXT, nota2 TEXT, convocatoria TEXT, centro_codigo TEXT, bloque TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_primaria (id SERIAL PRIMARY KEY, alumno_codigo TEXT, anio TEXT, datos TEXT, centro_codigo TEXT)")
        else:
            cur.execute("CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT UNIQUE, password TEXT, rol TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS centros (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, codigo TEXT UNIQUE, localidad TEXT, contacto TEXT, email TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS alumnos (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, apellidos TEXT, lugar_nacimiento TEXT, distrito TEXT, provincia TEXT, telefono TEXT, email TEXT, centro TEXT, anio TEXT, codigo_alumno TEXT UNIQUE, foto TEXT, centro_codigo TEXT, curso TEXT, observaciones TEXT, foto_data TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS alumnos_primaria (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, apellidos TEXT, foto TEXT, codigo_alumno TEXT UNIQUE, centro TEXT, anio TEXT, centro_codigo TEXT, foto_data TEXT, curso TEXT, nombre_completo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_trimestres (id INTEGER PRIMARY KEY AUTOINCREMENT, alumno_codigo TEXT, curso TEXT, datos TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_historico (id INTEGER PRIMARY KEY AUTOINCREMENT, alumno_codigo TEXT, anio_academico TEXT, curso TEXT, datos TEXT, centro_codigo TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS selectividad (id INTEGER PRIMARY KEY AUTOINCREMENT, alumno_codigo TEXT, fase TEXT, asignatura TEXT, nota TEXT, nota2 TEXT, convocatoria TEXT, centro_codigo TEXT, bloque TEXT)")
            cur.execute("CREATE TABLE IF NOT EXISTS notas_primaria (id INTEGER PRIMARY KEY AUTOINCREMENT, alumno_codigo TEXT, anio TEXT, datos TEXT, centro_codigo TEXT)")
        cur.execute(adapt("SELECT * FROM usuarios WHERE usuario=?"), ("admin",))
        if not cur.fetchone():
            cur.execute(adapt("INSERT INTO usuarios (usuario,password,rol) VALUES (?,?,?)"), ("admin", generate_password_hash("ceacge2025"), "admin"))
        conn.commit()
    except Exception as e: print(e)
    finally:
        try: cur.close(); conn.close()
        except: pass
init_db()

BASE="<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>CEACGE</title><link href='https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css' rel='stylesheet'></head><body><nav class='navbar navbar-dark bg-primary'><div class='container'><a class='navbar-brand' href='/dashboard'>CEACGE V28.15</a><div><a href='/dashboard' class='btn btn-sm btn-warning me-2'>Menu</a><a href='/consulta' class='btn btn-sm btn-light me-2'>Consulta</a><span class='text-white me-2'>{{session.usuario}} ({{session.rol}})</span><a href='/logout' class='text-white'>Salir</a></div></div></nav><div class='container mt-4'>{{content|safe}}</div></body></html>"

@app.route('/')
def index(): return redirect('/dashboard' if 'usuario' in session else '/login')
@app.route('/login', methods=['GET','POST'])
def login():
    err=None
    if request.method=='POST':
        u=request.form.get('usuario','').strip(); p=request.form.get('password','')
        conn=get_conn(); cur=conn.cursor()
        cur.execute(adapt("SELECT * FROM usuarios WHERE usuario=?"), (u,)); row=cur.fetchone()
        try: cur.close(); conn.close()
        except: pass
        if row:
            pw=row['password'] if isinstance(row,dict) else row[2]
            if check_password_hash(pw,p):
                session['usuario']=row['usuario'] if isinstance(row,dict) else row[1]
                session['rol']=row['rol'] if isinstance(row,dict) else row[3]
                session['centro_codigo']=row['centro_codigo'] if isinstance(row,dict) else row[4]
                return redirect('/dashboard')
        err="Usuario incorrecto"
    return render_template_string("<html><head><meta charset='utf-8'><link href='https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css' rel='stylesheet'></head><body class='bg-light'><div class='container d-flex justify-content-center align-items-center vh-100'><div class='card p-4' style='width:360px'><h4 class='text-center'>CEACGE V28.15</h4>{% if err %}<div class='alert alert-danger'>{{err}}</div>{% endif %}<form method='post'><input class='form-control mb-2' name='usuario' placeholder='Usuario' required><input class='form-control mb-3' type='password' name='password' placeholder='Pass' required><button class='btn btn-primary w-100'>Entrar</button></form><hr><a href='/consulta' class='btn btn-outline-secondary w-100'>Consulta por Codigo o Nombre</a></div></div></body></html>", err=err)
@app.route('/logout')
def logout(): session.clear(); return redirect('/login')
@app.route('/dashboard')
def dashboard():
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    try:
        cur.execute("SELECT COUNT(*) FROM alumnos"); sec=cur.fetchone(); sec=list(sec.values())[0] if USE_PG else sec[0]
        cur.execute("SELECT COUNT(*) FROM alumnos_primaria"); pri=cur.fetchone(); pri=list(pri.values())[0] if USE_PG else pri[0]
        cur.execute("SELECT COUNT(*) FROM centros"); cen=cur.fetchone(); cen=list(cen.values())[0] if USE_PG else cen[0]
    except: sec=pri=cen=0
    finally:
        try: cur.close(); conn.close()
        except: pass
    nota_admin = "" if es_admin() else "<div class='alert alert-warning'>Usuario Centro: puedes ver y añadir alumnos. Para editar o eliminar, pide al Admin.</div>"
    btn_usuarios = "<a href='/usuarios' class='btn btn-dark'>Usuarios (Solo Admin)</a>" if es_admin() else ""
    btn_centro_nuevo = "<a href='/centros/nuevo' class='btn btn-warning'>+ Centro</a>" if es_admin() else ""
    return render_template_string(BASE, content=f"<h3>Panel {session['usuario']}</h3>{nota_admin}<div class='row g-3 mt-2'><div class='col-md-4'><div class='card p-3'><h5>Secundaria y Bach</h5><h2>{sec}</h2><a href='/alumnos' class='btn btn-primary btn-sm'>Ver</a></div></div><div class='col-md-4'><div class='card p-3'><h5>Primaria</h5><h2>{pri}</h2><a href='/primaria' class='btn btn-success btn-sm'>Ver Primaria</a></div></div><div class='col-md-4'><div class='card p-3'><h5>Centros</h5><h2>{cen}</h2><a href='/centros' class='btn btn-warning btn-sm'>Ver</a></div></div></div><div class='mt-4'><a href='/alumnos/nuevo' class='btn btn-primary'>+ Sec/Bach</a> <a href='/primaria/nuevo' class='btn btn-success'>+ Primaria</a> {btn_centro_nuevo} {btn_usuarios}</div>")
@app.route('/alumnos')
def alumnos():
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute("SELECT * FROM alumnos ORDER BY id DESC"); rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    html="<div class='d-flex justify-content-between'><h4>Secundaria y Bach <a href='/alumnos/nuevo' class='btn btn-sm btn-primary'>+ Nuevo</a></h4><a href='/dashboard' class='btn btn-sm btn-secondary'>Menu</a></div><table class='table table-hover'><tr><th>Codigo</th><th>Nombre</th><th>Accion</th></tr>"
    for r in rows:
        d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[10]}
        if es_admin():
            btns=f"<a href='/alumno/{d['id']}' class='btn btn-sm btn-primary'>Ver</a> <a href='/alumno/{d['id']}/editar' class='btn btn-sm btn-warning'>Editar</a> <a href='/alumno/{d['id']}/selectividad' class='btn btn-sm btn-dark'>Selectividad</a> <a href='/alumno/{d['id']}/eliminar' class='btn btn-sm btn-danger' onclick=\"return confirm('Eliminar? Solo Admin')\">Eliminar</a>"
        else:
            btns=f"<a href='/alumno/{d['id']}' class='btn btn-sm btn-primary'>Ver</a> <span class='badge bg-secondary'>Solo ver - Centro</span>"
        html+=f"<tr><td><b>{d['codigo_alumno']}</b></td><td>{d['nombre']} {d['apellidos']}</td><td>{btns}</td></tr>"
    html+="</table>"
    return render_template_string(BASE, content=html)

@app.route('/alumnos/nuevo', methods=['GET','POST'])
def alumno_nuevo():
    if 'usuario' not in session: return redirect('/login')
    if request.method=='POST':
        f=request.form; codigo=f.get('codigo_alumno','').strip() or gen_codigo("SEC")
        foto_name=None; foto_data_b64=None
        if 'foto' in request.files:
            up=request.files['foto']
            if up.filename:
                foto_name=secure_filename(f"{codigo}_{up.filename}")
                file_bytes = up.read()
                try: open(os.path.join(UPLOAD_FOLDER, foto_name), 'wb').write(file_bytes)
                except: pass
                try: foto_data_b64 = base64.b64encode(file_bytes).decode()
                except: pass
        cc=session.get('centro_codigo') if session.get('rol')!='admin' else f.get('centro_codigo') or f.get('centro')
        conn=get_conn(); cur=conn.cursor()
        cur.execute(adapt("INSERT INTO alumnos (nombre,apellidos,lugar_nacimiento,distrito,provincia,telefono,email,centro,anio,codigo_alumno,foto,centro_codigo,curso,observaciones,foto_data) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"), (f.get('nombre'),f.get('apellidos'),f.get('lugar_nacimiento'),f.get('distrito'),f.get('provincia'),f.get('telefono'),f.get('email'),f.get('centro'),f.get('anio'),codigo,foto_name,cc,f.get('curso'),f.get('observaciones'),foto_data_b64))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect('/alumnos')
    extra = "<input name='centro_codigo' placeholder='Codigo centro' class='form-control mb-2'>" if session.get('rol')=='admin' else ""
    return render_template_string(BASE, content=f"<a href='/alumnos' class='btn btn-secondary btn-sm'>Volver</a><h4>Nuevo Sec/Bach - Foto Carnet</h4><form method='post' enctype='multipart/form-data' class='row g-2'><div class='col-md-6'><input name='nombre' class='form-control' placeholder='Nombre' required></div><div class='col-md-6'><input name='apellidos' class='form-control' placeholder='Apellidos' required></div><div class='col-md-4'><input name='lugar_nacimiento' class='form-control' placeholder='Lugar Nac'></div><div class='col-md-4'><input name='distrito' class='form-control' placeholder='Distrito'></div><div class='col-md-4'><input name='provincia' class='form-control' placeholder='Provincia'></div><div class='col-md-4'><input name='telefono' class='form-control' placeholder='Contacto'></div><div class='col-md-4'><input name='email' class='form-control' placeholder='Email'></div><div class='col-md-4'><select name='curso' class='form-control'><option>1 ESBA</option><option>2 ESBA</option><option>3 ESBA</option><option>4 ESBA</option><option>1 BACH - Ciencias</option><option>2 BACH - Ciencias</option></select></div><div class='col-md-4'><input name='centro' class='form-control' placeholder='Centro'></div><div class='col-md-2'><input name='anio' class='form-control' value='2026-2027'></div><div class='col-md-3'><input name='codigo_alumno' class='form-control' placeholder='Codigo'></div><div class='col-md-3'>{extra}</div><div class='col-12'><textarea name='observaciones' class='form-control' placeholder='Observaciones'></textarea></div><div class='col-12'><div class='card p-3 bg-light'><label class='fw-bold'>📸 FOTO CARNET - En movil pulsa y elige Camara o Galeria</label><input type='file' name='foto' accept='image/*' capture='user' class='form-control mt-2'><small>En APK / movil: te deja hacer foto con la camara o elegir de galeria. En ordenador: elegir archivo.</small><div class='mt-2'><img id='preview' style='max-width:150px;display:none;border-radius:8px;border:2px solid #0d6efd'></div></div></div><div class='col-12'><button class='btn btn-primary'>Guardar Alumno</button></div></form><script>document.querySelector('input[name=foto]').addEventListener('change',e=>{{let f=e.target.files[0]; if(!f) return; let r=new FileReader(); r.onload=x=>{{let im=document.getElementById('preview'); im.src=x.target.result; im.style.display='block'}}; r.readAsDataURL(f)}});</script>")

@app.route('/alumno/<int:id>/editar', methods=['GET','POST'])
def alumno_editar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'lugar_nacimiento':r[3],'distrito':r[4],'provincia':r[5],'telefono':r[6],'email':r[7],'centro':r[8],'anio':r[9],'codigo_alumno':r[10],'foto':r[11],'centro_codigo':r[12],'curso':r[13],'observaciones':r[14] if len(r)>14 else '', 'foto_data':r[15] if len(r)>15 else ''}
    if request.method=='POST':
        f=request.form; foto_name=d.get('foto'); foto_data_b64=d.get('foto_data')
        if 'foto' in request.files:
            up=request.files['foto']
            if up.filename:
                foto_name=secure_filename(f"{d.get('codigo_alumno')}_{up.filename}"); file_bytes=up.read()
                try: open(os.path.join(UPLOAD_FOLDER, foto_name), 'wb').write(file_bytes)
                except: pass
                try: foto_data_b64=base64.b64encode(file_bytes).decode()
                except: pass
        cur.execute(adapt("UPDATE alumnos SET nombre=?, apellidos=?, lugar_nacimiento=?, distrito=?, provincia=?, telefono=?, email=?, centro=?, anio=?, curso=?, centro_codigo=?, observaciones=?, foto=?, foto_data=? WHERE id=?"), (f.get('nombre'),f.get('apellidos'),f.get('lugar_nacimiento'),f.get('distrito'),f.get('provincia'),f.get('telefono'),f.get('email'),f.get('centro'),f.get('anio'),f.get('curso'),f.get('centro_codigo') or d['centro_codigo'], f.get('observaciones'), foto_name, foto_data_b64, id))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect(f'/alumno/{id}')
    try: cur.close(); conn.close()
    except: pass
    return render_template_string(BASE, content=f"<a href='/alumno/{id}' class='btn btn-secondary btn-sm'>Volver</a><h4>Editar {d['codigo_alumno']} - Solo Admin</h4><form method='post' enctype='multipart/form-data' class='row g-2'><div class='col-md-6'><input name='nombre' value='{d.get('nombre','')}' class='form-control'></div><div class='col-md-6'><input name='apellidos' value='{d.get('apellidos','')}' class='form-control'></div><div class='col-md-4'><input name='lugar_nacimiento' value='{d.get('lugar_nacimiento','')}' class='form-control'></div><div class='col-md-4'><input name='distrito' value='{d.get('distrito','')}' class='form-control'></div><div class='col-md-4'><input name='provincia' value='{d.get('provincia','')}' class='form-control'></div><div class='col-md-4'><input name='telefono' value='{d.get('telefono','')}' class='form-control'></div><div class='col-md-4'><input name='email' value='{d.get('email','')}' class='form-control'></div><div class='col-md-4'><input name='curso' value='{d.get('curso','')}' class='form-control'></div><div class='col-md-4'><input name='centro' value='{d.get('centro','')}' class='form-control'></div><div class='col-md-4'><input name='anio' value='{d.get('anio','')}' class='form-control'></div><div class='col-md-4'><input name='centro_codigo' value='{d.get('centro_codigo','')}' class='form-control'></div><div class='col-12'><textarea name='observaciones' class='form-control'>{d.get('observaciones','')}</textarea></div><div class='col-12'><div class='card p-3 bg-light'><label class='fw-bold'>📸 Cambiar Foto Carnet (opcional - si no eliges, queda la anterior)</label><input type='file' name='foto' accept='image/*' capture='user' class='form-control mt-2'></div></div><div class='col-12'><button class='btn btn-success'>Guardar</button></div></form>")

@app.route('/alumno/<int:id>/eliminar')
def alumno_eliminar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    try:
        cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
        if r:
            d=dict(r) if isinstance(r,dict) else {'codigo_alumno':r[10]}; codigo=d.get('codigo_alumno')
            cur.execute(adapt("DELETE FROM notas_historico WHERE alumno_codigo=?"), (codigo,))
            cur.execute(adapt("DELETE FROM notas_trimestres WHERE alumno_codigo=?"), (codigo,))
            cur.execute(adapt("DELETE FROM selectividad WHERE alumno_codigo=?"), (codigo,))
            cur.execute(adapt("DELETE FROM alumnos WHERE id=?"), (id,))
            conn.commit()
    except: pass
    finally:
        try: cur.close(); conn.close()
        except: pass
    return redirect('/alumnos')

@app.route('/alumno/<int:id>')
def alumno_ver(id):
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[10],'centro':r[8],'curso':r[13],'foto':r[11],'centro_codigo':r[12],'anio':r[9],'observaciones':r[14] if len(r)>14 else '', 'foto_data':r[15] if len(r)>15 else ''}
    cur.execute(adapt("SELECT * FROM notas_historico WHERE alumno_codigo=? ORDER BY anio_academico"), (d['codigo_alumno'],)); hist_rows=cur.fetchall()
    cur.execute(adapt("SELECT * FROM notas_trimestres WHERE alumno_codigo=? ORDER BY curso"), (d['codigo_alumno'],)); old_rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    qr=gen_qr(f"https://ceacge-final.onrender.com/consulta?codigo={d['codigo_alumno']}")
    foto_html=get_foto_html(d, 150, 200)
    hist_html=""
    for hr in hist_rows:
        h=dict(hr) if isinstance(hr,dict) else {'anio_academico':hr[2],'curso':hr[3],'datos':hr[4]}
        try:
            datos=json.loads(h.get('datos') or '{}')
            if not datos: continue
            hist_html+=f"<div class='card p-2 mb-2 border-primary'><b>Año: {h.get('anio_academico')} - {h.get('curso')}</b><table class='table table-sm'><tr><th>Materia</th><th>1er</th><th>2do</th><th>3er</th><th>Junio</th></tr>"
            for mat,vals in datos.items():
                def _col(v):
                    try:
                        if not v: return ""
                        return "color:#d00000;font-weight:bold;background:#ffe0e0" if float(str(v).replace(',','.'))<5 else "color:#0a7d00;font-weight:bold;background:#e7f3ff"
                    except: return ""
                hist_html+=f"<tr><td>{mat}</td><td style='{_col(vals.get('T1',''))}'>{vals.get('T1','')}</td><td style='{_col(vals.get('T2',''))}'>{vals.get('T2','')}</td><td style='{_col(vals.get('T3',''))}'>{vals.get('T3','')}</td><td style='{_col(vals.get('JUN',''))}'><b>{vals.get('JUN','')}</b></td></tr>"
            hist_html+="</table></div>"
        except: pass
    if not hist_html:
        for hr in old_rows:
            h=dict(hr) if isinstance(hr,dict) else {'curso':hr[2] if len(hr)>2 else '', 'datos':hr[3] if len(hr)>3 else ''}
            try:
                datos=json.loads(h.get('datos') or '{}')
                if not datos: continue
                hist_html+=f"<div class='card p-2 mb-2 border-success'><b>Historial registrado: {h.get('curso')} (antiguo)</b><table class='table table-sm'><tr><th>Materia</th><th>1er</th><th>2do</th><th>3er</th><th>Junio</th></tr>"
                for mat,vals in datos.items():
                    if isinstance(vals, dict):
                        def _col(v):
                            try:
                                if not v: return ""
                                return "color:#d00000;font-weight:bold;background:#ffe0e0" if float(str(v).replace(',','.'))<5 else "color:#0a7d00;font-weight:bold;background:#e7f3ff"
                            except: return ""
                        hist_html+=f"<tr><td>{mat}</td><td style='{_col(vals.get('T1',''))}'>{vals.get('T1','')}</td><td style='{_col(vals.get('T2',''))}'>{vals.get('T2','')}</td><td style='{_col(vals.get('T3',''))}'>{vals.get('T3','')}</td><td style='{_col(vals.get('JUN',''))}'><b>{vals.get('JUN','')}</b></td></tr>"
                    else:
                        hist_html+=f"<tr><td>{mat}</td><td colspan=4><b>{vals}</b></td></tr>"
                hist_html+="</table></div>"
            except: pass
    if not hist_html: hist_html="<div class='alert alert-warning'>Sin historial - Añade notas abajo</div>"
    options_anio = "".join([f"<option value='{a}'>{a}</option>" for a in ANIOS_ACADEMICOS])
    if es_admin():
        form_html = f"<div class='card p-3 mt-4 border-primary'><h5>Añadir Notas Año - Solo Admin</h5><form method='post' action='/alumno/{id}/notas_historico/guardar'><select name='anio_academico' class='form-control mb-2'>{options_anio}</select><input name='curso_detalle' class='form-control mb-2' placeholder='Curso'><div id='materiasContainer'></div><button class='btn btn-success mt-2'>Guardar</button></form></div><script>const PLAN={json.dumps(PLAN)};function cargar(){{let s=document.querySelector('select[name=anio_academico]').value;let m=PLAN[s]||[];let h=\"<table class='table table-sm'><tr><th>Materia</th><th>1er</th><th>2do</th><th>3er</th><th>Junio</th></tr>\";m.forEach(x=>{{h+=`<tr><td>${{x}}</td><td><input name='T1_${{x}}' class='form-control form-control-sm'></td><td><input name='T2_${{x}}' class='form-control form-control-sm'></td><td><input name='T3_${{x}}' class='form-control form-control-sm'></td><td><input name='JUN_${{x}}' class='form-control form-control-sm'></td></tr>`}});h+=\"</table>\";document.getElementById('materiasContainer').innerHTML=h}}document.querySelector('select[name=anio_academico]').addEventListener('change',cargar);cargar();</script>"
    else:
        form_html = "<div class='alert alert-secondary mt-4'>Solo el Admin puede añadir notas.</div>"
    if es_admin():
        btns_top=f"<a href='/alumnos' class='btn btn-secondary btn-sm'>Volver</a><a href='/alumno/{id}/editar' class='btn btn-warning btn-sm'>Editar</a><a href='/alumno/{id}/selectividad' class='btn btn-dark btn-sm'>Selectividad</a><a href='/alumno/{id}/hoja_academica' target='_blank' class='btn btn-success btn-sm'>📄 Hoja Académica VERTICAL</a><a href='/alumno/{id}/eliminar' class='btn btn-danger btn-sm' onclick=\"return confirm('Eliminar?')\">Eliminar Alumno</a>"
    else:
        btns_top=f"<a href='/alumnos' class='btn btn-secondary btn-sm'>Volver</a><a href='/alumno/{id}/hoja_academica' target='_blank' class='btn btn-success btn-sm'>📄 Hoja Académica VERTICAL</a>"
    return render_template_string(BASE, content=f"<div class='d-flex gap-2 mb-2 flex-wrap'>{btns_top}</div><div class='row mt-3'><div class='col-md-8'><h4>{d['nombre']} {d['apellidos']} ({d['codigo_alumno']})</h4>{hist_html}{form_html}</div><div class='col-md-4 text-center'>{foto_html}<br><br><img src='{qr}' style='width:180px'></div></div>")

@app.route('/alumno/<int:id>/notas_historico/guardar', methods=['POST'])
def guardar_historico(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
    d=dict(r) if isinstance(r,dict) else {'codigo_alumno':r[10],'centro_codigo':r[12]}
    anio_acad = request.form.get('anio_academico') or ''
    curso_det = request.form.get('curso_detalle') or anio_acad
    datos={}
    for k,v in request.form.items():
        if k.startswith(('T1_','T2_','T3_','JUN_')):
            parts=k.split('_',1); trim=parts[0]; mat=parts[1]
            if mat not in datos: datos[mat]={}
            datos[mat][trim]=v.strip()
    datos = {m:vals for m,vals in datos.items() if any(vals.values())}
    json_data=json.dumps(datos, ensure_ascii=False)
    cur.execute(adapt("SELECT * FROM notas_historico WHERE alumno_codigo=? AND anio_academico=?"), (d['codigo_alumno'], anio_acad))
    existe=cur.fetchone()
    if existe: cur.execute(adapt("UPDATE notas_historico SET datos=?, curso=? WHERE alumno_codigo=? AND anio_academico=?"), (json_data, curso_det, d['codigo_alumno'], anio_acad))
    else: cur.execute(adapt("INSERT INTO notas_historico (alumno_codigo, anio_academico, curso, datos, centro_codigo) VALUES (?,?,?,?,?)"), (d['codigo_alumno'], anio_acad, curso_det, json_data, d['centro_codigo']))
    conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect(f'/alumno/{id}')

@app.route('/alumno/<int:id>/selectividad')
def alumno_selectividad(id):
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[10]}
    cur.execute(adapt("SELECT * FROM selectividad WHERE alumno_codigo=? ORDER BY fase, bloque"), (d['codigo_alumno'],)); rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    html_rows=""
    for s in rows:
        sd=dict(s) if isinstance(s,dict) else {}
        if sd: n1=sd.get('nota',''); n2=sd.get('nota2',''); sid=sd.get('id',''); fase=sd.get('fase',''); asig=sd.get('asignatura',''); bloque=sd.get('bloque',''); conv=sd.get('convocatoria','')
        else: sid=s[0]; fase=s[2]; asig=s[3]; n1=s[4]; n2=s[5]; bloque=s[8] if len(s)>8 else ''; conv=s[6] if len(s)>6 else ''
        etiqueta = ""
        if n1 and not n2: etiqueta="<span class='badge bg-primary'>Fase 1</span>"
        elif n2 and not n1: etiqueta="<span class='badge bg-success'>Fase 2</span>"
        elif n1 and n2: etiqueta="<span class='badge bg-dark'>Fase 1 y 2</span>"
        btn_borrar = f"<a href='/selectividad/{sid}/borrar' class='btn btn-sm btn-danger'>Borrar</a>" if es_admin() else ""
        html_rows+=f"<tr><td><b>{fase}</b><br><small>{bloque}</small><br>{etiqueta}</td><td>{asig}<br><small>{conv}</small></td><td style='{nota_color(n1)}'><b>{n1}</b></td><td style='{nota_color(n2)}'><b>{n2}</b></td><td>{btn_borrar}</td></tr>"
    if not html_rows: html_rows="<tr><td colspan=5>Sin datos</td></tr>"
    form_add = ""
    if es_admin():
        form_add = f"<hr><h5>Anadir Nota - Solo Admin</h5><form method='post' action='/alumno/{id}/selectividad/add' class='row g-2'><div class='col-md-2'><select name='fase' id='faseSel' class='form-control' onchange='cambiar()'><option value='GENERAL'>Fase General</option><option value='ESPECIAL'>Fase Especial</option></select></div><div class='col-md-3'><select name='asignatura_bloque' id='asigSel' class='form-control'></select></div><div class='col-md-2'><select name='tipo_fase' class='form-control'><option value='FASE1'>Fase 1</option><option value='FASE2'>Fase 2</option><option value='AMBAS'>Ambas</option></select></div><div class='col-md-1'><input name='nota' class='form-control' placeholder='F1'></div><div class='col-md-1'><input name='nota2' class='form-control' placeholder='F2'></div><div class='col-md-3'><input name='convocatoria' class='form-control' value='Junio 2025'></div><div class='col-12'><button class='btn btn-dark'>Guardar</button></div></form>"
    page = f"<a href='/alumno/{id}' class='btn btn-secondary btn-sm'>Volver</a><h4 class='mt-3'>Selectividad - {d['nombre']} {d['apellidos']}</h4><div class='card p-3 mt-3'><table class='table table-bordered'><tr><th>Fase</th><th>Asignatura</th><th>Nota F1</th><th>Nota F2</th><th></th></tr>{html_rows}</table>{form_add}</div><script>const generalList=[\"Lengua Espanola\",\"Historia\",\"Historia de la Filosofia\",\"Idioma\"];const especialBloques={{\"BLOQUE 1\":[\"Historia de Africa y de G.E\",\"Literatura Universal\",\"Historia de Arte\",\"Geografia\",\"Matematicas Aplicadas a CS\",\"Latin\",\"Griego\"],\"BLOQUE 2\":[\"Matematicas\",\"Fisica\",\"Quimica\",\"Dibujo Tecnico\",\"Informatica\",\"Tecnologia Industrial\",\"Electrotecnia\"],\"BLOQUE 3\":[\"Biologia y Geologia\",\"C.N y Salud\",\"Fisica y Quimica\"]}};function cambiar(){{let fase=document.getElementById('faseSel').value;let sel=document.getElementById('asigSel');sel.innerHTML='';if(fase==='GENERAL'){{generalList.forEach(m=>{{let o=document.createElement('option');o.value=m;o.text=m;sel.add(o)}})}}else{{for(const [b,mats] of Object.entries(especialBloques)){{let g=document.createElement('optgroup');g.label=b;mats.forEach(m=>{{let o=document.createElement('option');o.value=m+'|'+b;o.text=m;g.appendChild(o)}});sel.appendChild(g)}}}}cambiar();</script>"
    return render_template_string(BASE, content=page)

@app.route('/alumno/<int:id>/selectividad/add', methods=['POST'])
def selectividad_add(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone(); d=dict(r) if isinstance(r,dict) else {'codigo_alumno':r[10],'centro_codigo':r[12]}
    fase_raw=request.form.get('fase') or 'GENERAL'; asig_bloque=request.form.get('asignatura_bloque') or ''; tipo_fase=request.form.get('tipo_fase') or 'FASE1'
    bloque=""; asignatura=asig_bloque
    if '|' in asig_bloque: asignatura,bloque=asig_bloque.split('|',1)
    fase_nombre="Fase General" if fase_raw=="GENERAL" else "Fase Especial"
    nota1=request.form.get('nota','').strip(); nota2=request.form.get('nota2','').strip()
    if tipo_fase=='FASE1': nf1,nf2=nota1 or nota2,""
    elif tipo_fase=='FASE2': nf1,nf2="",nota2 or nota1
    else: nf1,nf2=nota1,nota2
    cur.execute(adapt("INSERT INTO selectividad (alumno_codigo, fase, asignatura, nota, nota2, convocatoria, centro_codigo, bloque) VALUES (?,?,?,?,?,?,?,?)"), (d['codigo_alumno'], fase_nombre, asignatura, nf1, nf2, request.form.get('convocatoria'), d['centro_codigo'], bloque))
    conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect(f'/alumno/{id}/selectividad')

@app.route('/selectividad/<int:sid>/borrar')
def selectividad_borrar(sid):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("DELETE FROM selectividad WHERE id=?"), (sid,)); conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect('/alumnos')
@app.route('/primaria')
def primaria_list():
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute("SELECT * FROM alumnos_primaria ORDER BY id DESC"); rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    html="<div class='d-flex justify-content-between'><h4>Primaria <a href='/primaria/nuevo' class='btn btn-sm btn-success'>+ Nuevo</a></h4><a href='/dashboard' class='btn btn-sm btn-secondary'>Menu Principal</a></div><table class='table table-hover'><tr><th>Codigo</th><th>Nombre</th><th>Accion</th></tr>"
    for r in rows:
        d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[4]}
        if es_admin():
            btns=f"<a href='/primaria/{d['id']}' class='btn btn-sm btn-primary'>Ver</a> <a href='/primaria/{d['id']}/editar' class='btn btn-sm btn-warning'>Editar</a> <a href='/primaria/{d['id']}/eliminar' class='btn btn-sm btn-danger' onclick=\"return confirm('Eliminar? Solo Admin')\">Eliminar</a>"
        else:
            btns=f"<a href='/primaria/{d['id']}' class='btn btn-sm btn-primary'>Ver</a> <span class='badge bg-secondary'>Solo ver - Centro</span>"
        html+=f"<tr><td><b>{d['codigo_alumno']}</b></td><td>{d['nombre']} {d['apellidos']}</td><td>{btns}</td></tr>"
    html+="</table>"
    return render_template_string(BASE, content=html)

@app.route('/primaria/nuevo', methods=['GET','POST'])
def primaria_nuevo():
    if 'usuario' not in session: return redirect('/login')
    if request.method=='POST':
        f=request.form; codigo=f.get('codigo_alumno','').strip() or gen_codigo("PRI")
        foto_name=None; foto_data_b64=None
        if 'foto' in request.files:
            up=request.files['foto']
            if up.filename:
                foto_name=secure_filename(f"{codigo}_{up.filename}"); file_bytes=up.read()
                try: open(os.path.join(UPLOAD_FOLDER, foto_name), 'wb').write(file_bytes)
                except: pass
                try: foto_data_b64=base64.b64encode(file_bytes).decode()
                except: pass
        cc=session.get('centro_codigo') if session.get('rol')!='admin' else f.get('centro_codigo') or f.get('centro')
        conn=get_conn(); cur=conn.cursor()
        cur.execute(adapt("INSERT INTO alumnos_primaria (nombre,apellidos,foto,codigo_alumno,centro,anio,centro_codigo,foto_data,curso) VALUES (?,?,?,?,?,?,?,?,?)"), (f.get('nombre'),f.get('apellidos'),foto_name,codigo,f.get('centro'),f.get('anio'),cc,foto_data_b64,f.get('curso')))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect('/primaria')
    return render_template_string(BASE, content="<a href='/primaria' class='btn btn-secondary btn-sm'>Volver</a><h4>Nuevo Primaria - Foto Carnet</h4><form method='post' enctype='multipart/form-data' class='row g-2'><div class='col-md-6'><input name='nombre' class='form-control' placeholder='Nombre' required></div><div class='col-md-6'><input name='apellidos' class='form-control' placeholder='Apellidos' required></div><div class='col-md-4'><input name='centro' class='form-control' placeholder='Centro'></div><div class='col-md-2'><select name='curso' class='form-control'><option>1 Primaria</option><option>2 Primaria</option><option>3 Primaria</option><option>4 Primaria</option><option>5 Primaria</option><option>6 Primaria</option></select></div><div class='col-md-2'><input name='anio' class='form-control' value='2026-2027'></div><div class='col-md-4'><input name='codigo_alumno' class='form-control' placeholder='Codigo'></div><div class='col-12'><div class='card p-3 bg-light'><label class='fw-bold'>📸 FOTO CARNET - En movil pulsa y elige Camara o Galeria</label><input type='file' name='foto' accept='image/*' capture='user' class='form-control mt-2'></div></div><div class='col-12'><button class='btn btn-success'>Guardar</button></div></form>")

@app.route('/primaria/<int:id>')
def primaria_ver(id):
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos_primaria WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[4],'centro':r[5],'curso':r[8] if len(r)>8 else 'Primaria','foto':r[3],'foto_data':r[7] if len(r)>7 else ''}
    cur.execute(adapt("SELECT * FROM notas_primaria WHERE alumno_codigo=? ORDER BY anio"), (d['codigo_alumno'],)); notas=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    foto_html=get_foto_html(d,150,200); qr=gen_qr(f"https://ceacge-final.onrender.com/consulta?codigo={d['codigo_alumno']}")
    notas_html=""
    for n in notas:
        nd=dict(n) if isinstance(n,dict) else {'anio':n[2],'datos':n[3]}
        try:
            datos=json.loads(nd.get('datos') or '{}'); notas_html+=f"<div class='card p-2 mb-2'><b>{nd.get('anio')}</b><table class='table table-sm'><tr><th>Materia</th><th>Nota</th></tr>"
            for m,v in datos.items(): notas_html+=f"<tr><td>{m}</td><td style='{nota_color(v)}'><b>{v}</b></td></tr>"
            notas_html+="</table></div>"
        except: pass
    if not notas_html: notas_html="<div class='alert alert-warning'>Sin notas de primaria</div>"
    options = "".join([f"<option>{a}</option>" for a in ANIOS_PRIMARIA])
    if es_admin():
        form = f"<div class='card p-3 mt-3'><h5>Añadir Notas Primaria - Solo Admin</h5><form method='post' action='/primaria/{id}/notas/guardar'><select name='anio' class='form-control mb-2'>{options}</select><div id='matPrim'></div><button class='btn btn-success'>Guardar</button></form></div><script>const PLAN={json.dumps(PLAN)};function cargarPrim(){{let s=document.querySelector('select[name=anio]').value;let m=PLAN[s]||[];let h=\"<table class='table table-sm'><tr><th>Materia</th><th>Nota</th></tr>\";m.forEach(x=>{{h+=`<tr><td>${{x}}</td><td><input name='${{x}}' class='form-control form-control-sm'></td></tr>`}});h+=\"</table>\";document.getElementById('matPrim').innerHTML=h}}document.querySelector('select[name=anio]').addEventListener('change',cargarPrim);cargarPrim();</script>"
    else:
        form = "<div class='alert alert-secondary mt-3'>Solo el Admin puede añadir notas.</div>"
    if es_admin():
        btns_top=f"<a href='/primaria' class='btn btn-secondary btn-sm'>Volver</a><a href='/primaria/{id}/editar' class='btn btn-warning btn-sm'>Editar</a><a href='/primaria/{id}/eliminar' class='btn btn-danger btn-sm' onclick=\"return confirm('Eliminar?')\">Eliminar</a>"
    else:
        btns_top=f"<a href='/primaria' class='btn btn-secondary btn-sm'>Volver</a>"
    return render_template_string(BASE, content=f"{btns_top}<div class='row mt-3'><div class='col-md-8'><h4>{d['nombre']} {d['apellidos']} ({d['codigo_alumno']})</h4>{notas_html}{form}</div><div class='col-md-4 text-center'>{foto_html}<br><br><img src='{qr}' style='width:180px'></div></div>")

@app.route('/primaria/<int:id>/notas/guardar', methods=['POST'])
def primaria_notas_guardar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos_primaria WHERE id=?"), (id,)); r=cur.fetchone()
    d=dict(r) if isinstance(r,dict) else {'codigo_alumno':r[4],'centro_codigo':r[6] if len(r)>6 else ''}
    anio=request.form.get('anio') or 'Primaria'; datos={}
    for k,v in request.form.items():
        if k!='anio' and v.strip(): datos[k]=v.strip()
    json_data=json.dumps(datos, ensure_ascii=False)
    cur.execute(adapt("SELECT * FROM notas_primaria WHERE alumno_codigo=? AND anio=?"), (d['codigo_alumno'], anio))
    existe=cur.fetchone()
    if existe: cur.execute(adapt("UPDATE notas_primaria SET datos=? WHERE alumno_codigo=? AND anio=?"), (json_data, d['codigo_alumno'], anio))
    else: cur.execute(adapt("INSERT INTO notas_primaria (alumno_codigo, anio, datos, centro_codigo) VALUES (?,?,?,?)"), (d['codigo_alumno'], anio, json_data, d['centro_codigo']))
    conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect(f'/primaria/{id}')

@app.route('/primaria/<int:id>/editar', methods=['GET','POST'])
def primaria_editar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos_primaria WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[4],'centro':r[5],'foto':r[3],'foto_data':r[7] if len(r)>7 else ''}
    if request.method=='POST':
        f=request.form; foto_name=d.get('foto'); foto_data_b64=d.get('foto_data')
        if 'foto' in request.files:
            up=request.files['foto']
            if up.filename:
                foto_name=secure_filename(f"{d.get('codigo_alumno')}_{up.filename}"); file_bytes=up.read()
                try: open(os.path.join(UPLOAD_FOLDER, foto_name), 'wb').write(file_bytes)
                except: pass
                try: foto_data_b64=base64.b64encode(file_bytes).decode()
                except: pass
        cur.execute(adapt("UPDATE alumnos_primaria SET nombre=?, apellidos=?, centro=?, anio=?, foto=?, foto_data=? WHERE id=?"), (f.get('nombre'),f.get('apellidos'),f.get('centro'),f.get('anio'),foto_name,foto_data_b64,id))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect(f'/primaria/{id}')
    try: cur.close(); conn.close()
    except: pass
    return render_template_string(BASE, content=f"<a href='/primaria/{id}' class='btn btn-secondary btn-sm'>Volver</a><h4>Editar {d['codigo_alumno']} - Solo Admin</h4><form method='post' enctype='multipart/form-data'><input name='nombre' value='{d.get('nombre','')}' class='form-control mb-2'><input name='apellidos' value='{d.get('apellidos','')}' class='form-control mb-2'><input name='centro' value='{d.get('centro','')}' class='form-control mb-2'><input name='anio' value='{d.get('anio','')}' class='form-control mb-2'><label>📸 Cambiar Foto Carnet</label><input type='file' name='foto' accept='image/*' capture='user' class='form-control mb-2'><button class='btn btn-success'>Guardar</button></form>")

@app.route('/primaria/<int:id>/eliminar')
def primaria_eliminar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos_primaria WHERE id=?"), (id,)); r=cur.fetchone()
    if r:
        d=dict(r) if isinstance(r,dict) else {'codigo_alumno':r[4]}
        cur.execute(adapt("DELETE FROM notas_primaria WHERE alumno_codigo=?"), (d['codigo_alumno'],))
        cur.execute(adapt("DELETE FROM alumnos_primaria WHERE id=?"), (id,))
        conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect('/primaria')

# --- CENTROS V28.15: Nombre, Localidad, Contacto, Email ---
@app.route('/centros')
def centros():
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute("SELECT * FROM centros ORDER BY id DESC"); rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    btn_nuevo = "<a href='/centros/nuevo' class='btn btn-sm btn-warning'>+ Nuevo Centro</a>" if es_admin() else ""
    html=f"<div class='d-flex justify-content-between'><h4>Centros {btn_nuevo}</h4><a href='/dashboard' class='btn btn-sm btn-secondary'>Menu</a></div><table class='table'><tr><th>Nombre Centro</th><th>Codigo</th><th>Localidad</th><th>Contacto Centro</th><th>Email</th><th>Accion</th></tr>"
    for r in rows:
        d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'codigo':r[2],'localidad':r[3] if len(r)>3 else '','contacto':r[4] if len(r)>4 else '','email':r[5] if len(r)>5 else ''}
        if es_admin():
            btns=f"<a href='/centros/{d.get('id')}/editar' class='btn btn-sm btn-warning'>Editar</a> <a href='/centros/{d.get('id')}/eliminar' class='btn btn-sm btn-danger' onclick=\"return confirm('Eliminar centro? Solo Admin')\">Eliminar</a>"
        else:
            btns="<span class='badge bg-secondary'>Solo ver</span>"
        html+=f"<tr><td><b>{d.get('nombre','')}</b></td><td>{d.get('codigo','')}</td><td>{d.get('localidad','')}</td><td>{d.get('contacto','')}</td><td>{d.get('email','')}</td><td>{btns}</td></tr>"
    html+="</table>"
    return render_template_string(BASE, content=html)

@app.route('/centros/nuevo', methods=['GET','POST'])
def centro_nuevo():
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    if request.method=='POST':
        codigo=request.form.get('codigo') or gen_codigo("CEN")
        conn=get_conn(); cur=conn.cursor()
        cur.execute(adapt("INSERT INTO centros (nombre,codigo,localidad,contacto,email) VALUES (?,?,?,?,?)"), (request.form.get('nombre'),codigo,request.form.get('localidad'),request.form.get('contacto'),request.form.get('email')))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect('/centros')
    return render_template_string(BASE, content="<h4>Nuevo Centro - Solo Admin</h4><form method='post'><label>Nombre del Centro</label><input name='nombre' placeholder='Ej: Padre Santy - Bata' class='form-control mb-2' required><label>Codigo del Centro</label><input name='codigo' placeholder='Ej: CEN-BATA-01' class='form-control mb-2'><label>Localidad</label><input name='localidad' placeholder='Ej: Bata, Litoral' class='form-control mb-2'><label>Contacto del Centro</label><input name='contacto' placeholder='Ej: 222 123 456 / Nombre del director' class='form-control mb-2'><label>Email del Centro</label><input name='email' placeholder='Ej: centro@email.com' class='form-control mb-2'><button class='btn btn-warning'>Guardar Centro</button> <a href='/centros' class='btn btn-secondary'>Volver</a></form>")

@app.route('/centros/<int:id>/editar', methods=['GET','POST'])
def centro_editar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM centros WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'codigo':r[2],'localidad':r[3] if len(r)>3 else '','contacto':r[4] if len(r)>4 else '','email':r[5] if len(r)>5 else ''}
    if request.method=='POST':
        f=request.form
        cur.execute(adapt("UPDATE centros SET nombre=?, codigo=?, localidad=?, contacto=?, email=? WHERE id=?"), (f.get('nombre'),f.get('codigo'),f.get('localidad'),f.get('contacto'),f.get('email'),id))
        conn.commit()
        try: cur.close(); conn.close()
        except: pass
        return redirect('/centros')
    try: cur.close(); conn.close()
    except: pass
    return render_template_string(BASE, content=f"<h4>Editar Centro - Solo Admin</h4><form method='post'><label>Nombre del Centro</label><input name='nombre' value='{d.get('nombre','')}' class='form-control mb-2' required><label>Codigo</label><input name='codigo' value='{d.get('codigo','')}' class='form-control mb-2'><label>Localidad</label><input name='localidad' value='{d.get('localidad','')}' class='form-control mb-2'><label>Contacto del Centro</label><input name='contacto' value='{d.get('contacto','')}' class='form-control mb-2'><label>Email</label><input name='email' value='{d.get('email','')}' class='form-control mb-2'><button class='btn btn-warning'>Guardar</button> <a href='/centros' class='btn btn-secondary'>Volver</a></form>")

@app.route('/centros/<int:id>/eliminar')
def centro_eliminar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("DELETE FROM centros WHERE id=?"), (id,)); conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect('/centros')

# --- USUARIOS V28.15: Solo Admin ve, crea y elimina ---
@app.route('/usuarios', methods=['GET','POST'])
def usuarios():
    if 'usuario' not in session: return redirect('/login')
    if not es_admin():
        return render_template_string(BASE, content=f"<div class='alert alert-danger'><b>Solo el Admin de la base de datos puede ver Usuarios.</b><br>Tu rol: {session.get('rol','')}</div><a href='/dashboard' class='btn btn-secondary'>Volver</a>")
    conn=get_conn(); cur=conn.cursor()
    if request.method=='POST':
        u=request.form.get('usuario'); p=request.form.get('password'); rol=request.form.get('rol'); cc=request.form.get('centro_codigo')
        try:
            cur.execute(adapt("INSERT INTO usuarios (usuario,password,rol,centro_codigo) VALUES (?,?,?,?)"), (u, generate_password_hash(p), rol, cc))
            conn.commit()
        except Exception as e: print(e)
    cur.execute("SELECT * FROM usuarios ORDER BY id"); rows=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    html="<h4>Usuarios - Solo Admin</h4><table class='table'><tr><th>Usuario</th><th>Rol</th><th>Centro Codigo</th><th>Accion</th></tr>"
    for r in rows:
        d=dict(r) if isinstance(r,dict) else {'id':r[0],'usuario':r[1],'rol':r[3],'centro_codigo':r[4]}
        btn_eliminar = ""
        if d.get('usuario') != 'admin':
            btn_eliminar = f"<a href='/usuarios/{d.get('id')}/eliminar' class='btn btn-sm btn-danger' onclick=\"return confirm('Eliminar usuario {d.get('usuario')}? Solo Admin')\">Eliminar</a>"
        else:
            btn_eliminar = "<span class='badge bg-success'>Admin Principal</span>"
        html+=f"<tr><td><b>{d['usuario']}</b></td><td>{d['rol']}</td><td>{d.get('centro_codigo','')}</td><td>{btn_eliminar}</td></tr>"
    html+="</table><hr><h5>Crear Usuario</h5><form method='post' class='row g-2'><div class='col-md-3'><input name='usuario' placeholder='Usuario' class='form-control' required></div><div class='col-md-3'><input name='password' placeholder='Password' class='form-control' required></div><div class='col-md-2'><select name='rol' class='form-control'><option value='admin'>admin</option><option value='centro'>centro</option></select></div><div class='col-md-2'><input name='centro_codigo' placeholder='Codigo centro' class='form-control'></div><div class='col-md-2'><button class='btn btn-dark'>Crear</button></div></form>"
    return render_template_string(BASE, content=html)

@app.route('/usuarios/<int:id>/eliminar')
def usuario_eliminar(id):
    if 'usuario' not in session: return redirect('/login')
    if not es_admin(): return solo_admin_msg()
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM usuarios WHERE id=?"), (id,)); r=cur.fetchone()
    if r:
        d=dict(r) if isinstance(r,dict) else {'usuario':r[1]}
        if d.get('usuario') == 'admin':
            try: cur.close(); conn.close()
            except: pass
            return render_template_string(BASE, content="<div class='alert alert-danger'>No se puede eliminar el Admin principal.</div><a href='/usuarios' class='btn btn-secondary'>Volver</a>")
        cur.execute(adapt("DELETE FROM usuarios WHERE id=?"), (id,)); conn.commit()
    try: cur.close(); conn.close()
    except: pass
    return redirect('/usuarios')
@app.route('/consulta', methods=['GET','POST'])
def consulta():
    codigo = (request.args.get('codigo') or request.form.get('codigo') or request.form.get('busqueda') or '').strip()
    alumno=None; sel_data=[]; hist_rows=[]; old_rows=[]; is_primaria=False; lista_resultados=[]
    if codigo:
        conn=get_conn(); cur=conn.cursor()
        # 1. Buscar por CODIGO exacto en Sec/Bach
        cur.execute(adapt("SELECT * FROM alumnos WHERE codigo_alumno=?"), (codigo,)); alumno=cur.fetchone()
        if alumno:
            ad=dict(alumno) if isinstance(alumno,dict) else {'codigo_alumno':alumno[10]}
            cur.execute(adapt("SELECT * FROM notas_historico WHERE alumno_codigo=? ORDER BY anio_academico"), (ad['codigo_alumno'],)); hist_rows=cur.fetchall()
            cur.execute(adapt("SELECT * FROM notas_trimestres WHERE alumno_codigo=? ORDER BY curso"), (ad['codigo_alumno'],)); old_rows=cur.fetchall()
            cur.execute(adapt("SELECT * FROM selectividad WHERE alumno_codigo=? ORDER BY fase, bloque"), (ad['codigo_alumno'],)); sel_data=cur.fetchall()
        else:
            # 2. Buscar por CODIGO en Primaria
            cur.execute(adapt("SELECT * FROM alumnos_primaria WHERE codigo_alumno=?"), (codigo,)); alumno=cur.fetchone()
            if alumno:
                is_primaria=True
                ad=dict(alumno) if isinstance(alumno,dict) else {'codigo_alumno':alumno[4]}
                cur.execute(adapt("SELECT * FROM notas_primaria WHERE alumno_codigo=? ORDER BY anio"), (ad['codigo_alumno'],)); hist_rows=cur.fetchall()
            else:
                # 3. Buscar por NOMBRE COMPLETO en Sec/Bach (ej: "Juan Ndong" o "Juan" o "Ndong")
                try:
                    patron = f"%{codigo}%"
                    if USE_PG:
                        cur.execute("SELECT * FROM alumnos WHERE (nombre || ' ' || apellidos) ILIKE %s OR nombre ILIKE %s OR apellidos ILIKE %s ORDER BY nombre LIMIT 20", (patron, patron, patron))
                    else:
                        cur.execute("SELECT * FROM alumnos WHERE (nombre || ' ' || apellidos) LIKE ? OR nombre LIKE ? OR apellidos LIKE ? ORDER BY nombre LIMIT 20", (patron, patron, patron))
                    lista_resultados = cur.fetchall()
                except: lista_resultados=[]
                if not lista_resultados:
                    try:
                        patron = f"%{codigo}%"
                        if USE_PG:
                            cur.execute("SELECT * FROM alumnos_primaria WHERE (nombre || ' ' || apellidos) ILIKE %s ORDER BY nombre LIMIT 20", (patron,))
                        else:
                            cur.execute("SELECT * FROM alumnos_primaria WHERE (nombre || ' ' || apellidos) LIKE ? ORDER BY nombre LIMIT 20", (patron,))
                        lista_resultados = cur.fetchall()
                        if lista_resultados: is_primaria=True
                    except: pass
        try: cur.close(); conn.close()
        except: pass
    content=f"<h3 class='text-center'>Consulta Publica V28.15</h3><p class='text-center text-muted'>Busca por <b>Codigo</b> o por <b>Nombre Completo</b> del alumno</p><form method='post' class='d-flex justify-content-center gap-2 mt-3'><input name='codigo' value='{codigo}' placeholder='Ej: SEC-123... o Juan Ndong' class='form-control' style='max-width:420px' required><button class='btn btn-primary'>Buscar</button></form>"
    # Si hay varios resultados por nombre, mostrar lista para elegir
    if codigo and not alumno and lista_resultados:
        content+="<div class='card p-3 mt-4'><h5>Resultados encontrados - Pulsa en Ver:</h5><table class='table'><tr><th>Codigo</th><th>Nombre Completo</th><th>Centro</th><th></th></tr>"
        for rr in lista_resultados:
            dd=dict(rr) if isinstance(rr,dict) else {'codigo_alumno':rr[4] if is_primaria else rr[10], 'nombre':rr[1], 'apellidos':rr[2], 'centro':rr[5] if is_primaria else rr[8]}
            content+=f"<tr><td><b>{dd.get('codigo_alumno')}</b></td><td>{dd.get('nombre')} {dd.get('apellidos')}</td><td>{dd.get('centro','')}</td><td><a href='/consulta?codigo={dd.get('codigo_alumno')}' class='btn btn-sm btn-primary'>Ver Ficha Completa</a></td></tr>"
        content+="</table></div>"
        return render_template_string(BASE, content=content)
    if codigo and not alumno and not lista_resultados: content+=f"<div class='alert alert-danger mt-4 text-center'>No encontrado: {codigo}<br>Prueba con el Codigo o con el Nombre Completo.</div>"
    if alumno:
        # --- TODOS LOS DATOS, SIN EDITAR NI ELIMINAR ---
        if is_primaria:
            d=dict(alumno) if isinstance(alumno,dict) else {'id':alumno[0],'nombre':alumno[1],'apellidos':alumno[2],'codigo_alumno':alumno[4],'centro':alumno[5],'anio':alumno[6] if len(alumno)>6 else '','centro_codigo':alumno[6] if len(alumno)>6 else '','foto':alumno[3],'foto_data':alumno[7] if len(alumno)>7 else '','curso':alumno[8] if len(alumno)>8 else ''}
            nombre_completo = f"{d.get('nombre','')} {d.get('apellidos','')}"
            html_datos = f"<div class='text-center mb-4'><b>Foto Carnet</b><div class='mt-2'>{get_foto_html(d, 220, 270)}</div></div><div class='card p-3 bg-light'><h5>Datos Completos del Alumno - Primaria</h5><b>Nombre Completo:</b> {nombre_completo}<br><b>Codigo Alumno:</b> {d.get('codigo_alumno')}<br><b>Centro:</b> {d.get('centro','')}<br><b>Codigo Centro:</b> {d.get('centro_codigo','')}<br><b>Curso:</b> {d.get('curso','')}<br><b>Año Escolar:</b> {d.get('anio','')}<br><b>Nivel:</b> Primaria</div>"
        else:
            d=dict(alumno) if isinstance(alumno,dict) else {'id':alumno[0],'nombre':alumno[1],'apellidos':alumno[2],'lugar_nacimiento':alumno[3],'distrito':alumno[4],'provincia':alumno[5],'telefono':alumno[6],'email':alumno[7],'centro':alumno[8],'anio':alumno[9],'codigo_alumno':alumno[10],'foto':alumno[11],'centro_codigo':alumno[12],'curso':alumno[13] if len(alumno)>13 else '','observaciones':alumno[14] if len(alumno)>14 else '','foto_data':alumno[15] if len(alumno)>15 else ''}
            nombre_completo = f"{d.get('nombre','')} {d.get('apellidos','')}"
            qr_img = gen_qr(f"https://ceacge-final.onrender.com/consulta?codigo={d.get('codigo_alumno')}")
            html_datos = f"<div class='row'><div class='col-md-6 text-center'><b>Foto Carnet</b><div class='mt-2'>{get_foto_html(d, 220, 270)}</div></div><div class='col-md-6 text-center'><b>Codigo QR</b><div class='mt-2'><img src='{qr_img}' style='width:200px'></div><small>{d.get('codigo_alumno')}</small></div></div><div class='card p-3 bg-light mt-3'><h5>Datos Completos del Alumno</h5><b>Nombre Completo:</b> {nombre_completo}<br><b>Nombre:</b> {d.get('nombre','')} | <b>Apellidos:</b> {d.get('apellidos','')}<br><b>Codigo Alumno:</b> {d.get('codigo_alumno')}<br><b>Lugar de Nacimiento:</b> {d.get('lugar_nacimiento','')}<br><b>Distrito:</b> {d.get('distrito','')} | <b>Provincia:</b> {d.get('provincia','')}<br><b>Telefono / Contacto:</b> {d.get('telefono','')}<br><b>Email:</b> {d.get('email','')}<br><b>Centro:</b> {d.get('centro','')} | <b>Codigo Centro:</b> {d.get('centro_codigo','')}<br><b>Curso:</b> {d.get('curso','')} | <b>Año Escolar:</b> {d.get('anio','')}<br><b>Observaciones:</b> {d.get('observaciones','')}<br></div>"
        html_notas=""
        all_hist = hist_rows if hist_rows else old_rows
        for hr in all_hist:
            h=dict(hr) if isinstance(hr,dict) else {'anio_academico':hr[2] if len(hr)>2 else '', 'curso':hr[2] if len(hr)>2 else '', 'datos':hr[3] if len(hr)>3 else hr[2], 'anio':hr[2] if len(hr)>2 else ''}
            try:
                datos=json.loads(h.get('datos') or '{}')
                if not datos: continue
                titulo = h.get('anio_academico') or h.get('curso') or h.get('anio') or 'Notas'
                html_notas+=f"<h5 class='mt-4'>{titulo}</h5><table class='table table-bordered'><tr><th>Materia</th><th>1er</th><th>2do</th><th>3er</th><th>Junio</th></tr>"
                for mat,vals in datos.items():
                    def st(v):
                        try:
                            if not v: return ""
                            return "color:red;font-weight:bold;background:#ffe0e0" if float(str(v).replace(',','.'))<5 else "color:green;font-weight:bold"
                        except: return ""
                    if isinstance(vals, dict):
                        html_notas+=f"<tr><td>{mat}</td><td style='{st(vals.get('T1',''))}'>{vals.get('T1','')}</td><td style='{st(vals.get('T2',''))}'>{vals.get('T2','')}</td><td style='{st(vals.get('T3',''))}'>{vals.get('T3','')}</td><td style='{st(vals.get('JUN',''))}'><b>{vals.get('JUN','')}</b></td></tr>"
                    else:
                        html_notas+=f"<tr><td>{mat}</td><td colspan=4><b>{vals}</b></td></tr>"
                html_notas+="</table>"
            except: pass
        if sel_data:
            html_notas+="<h5 class='mt-4'>SELECTIVIDAD</h5><table class='table table-bordered'><tr><th>Fase</th><th>Bloque</th><th>Asignatura</th><th>F1</th><th>F2</th></tr>"
            for s in sel_data:
                sd=dict(s) if isinstance(s,dict) else {}
                if sd: n1=sd.get('nota',''); n2=sd.get('nota2',''); fase=sd.get('fase',''); asig=sd.get('asignatura',''); bloque=sd.get('bloque','')
                else: n1=s[4] if len(s)>4 else ''; n2=s[5] if len(s)>5 else ''; fase=s[2] if len(s)>2 else ''; asig=s[3] if len(s)>3 else ''; bloque=s[8] if len(s)>8 else ''
                html_notas+=f"<tr><td>{fase}</td><td>{bloque}</td><td>{asig}</td><td style='{nota_color(n1)}'><b>{n1}</b></td><td style='{nota_color(n2)}'><b>{n2}</b></td></tr>"
            html_notas+="</table>"
        # SIN botones Editar / Eliminar en consulta publica - solo Ver e Imprimir
        btn_hoja = ""
        if not is_primaria and d.get('id'):
            btn_hoja = f"<a href='/alumno/{d.get('id')}/hoja_academica' target='_blank' class='btn btn-success'>Ver Hoja Academica Vertical</a>"
        content+=f"<div class='card p-4 mt-4 shadow'>{html_datos}<hr>{html_notas}<div class='text-center mt-4'><button onclick='window.print()' class='btn btn-primary'>Imprimir</button> {btn_hoja}</div><p class='text-center text-muted mt-3'>Consulta publica - Solo ver, sin editar ni eliminar.</p></div>"
    return render_template_string(BASE, content=content)

@app.route('/alumno/<int:id>/hoja_academica')
def hoja_academica(id):
    if 'usuario' not in session: return redirect('/login')
    conn=get_conn(); cur=conn.cursor()
    cur.execute(adapt("SELECT * FROM alumnos WHERE id=?"), (id,)); r=cur.fetchone()
    if not r: return "No encontrado",404
    d=dict(r) if isinstance(r,dict) else {'id':r[0],'nombre':r[1],'apellidos':r[2],'codigo_alumno':r[10],'centro':r[8],'curso':r[13] if len(r)>13 else '','lugar_nacimiento':r[3],'distrito':r[4],'provincia':r[5],'anio':r[9],'foto':r[11],'foto_data':r[15] if len(r)>15 else ''}
    cur.execute(adapt("SELECT * FROM notas_historico WHERE alumno_codigo=?"), (d['codigo_alumno'],)); hist=cur.fetchall()
    cur.execute(adapt("SELECT * FROM notas_trimestres WHERE alumno_codigo=?"), (d['codigo_alumno'],)); old=cur.fetchall()
    try: cur.close(); conn.close()
    except: pass
    notas_map={}
    for hr in list(hist)+list(old):
        h=dict(hr) if isinstance(hr,dict) else {'anio_academico':hr[2],'curso':hr[3],'datos':hr[4],'anio':hr[2]}
        try:
            import json
            datos=json.loads(h.get('datos') or '{}')
            key=h.get('anio_academico') or h.get('curso') or h.get('anio') or ''
            if key not in notas_map: notas_map[key]={}
            for mat, vals in datos.items():
                nota_final = vals.get('JUN') or vals.get('T3') or vals.get('T2') or vals.get('T1') or vals if isinstance(vals,dict) else str(vals)
                notas_map[key][mat]=nota_final
                notas_map[key][mat.lower()]=nota_final
        except: pass
    def get_n(curso, mat_busca):
        if curso not in notas_map: return ""
        for k,v in notas_map[curso].items():
            if mat_busca.lower() in k.lower() or k.lower() in mat_busca.lower():
                return v
        return ""
    foto_html = get_foto_html(d, 95, 115)
    qr = gen_qr(f"https://ceacge-final.onrender.com/consulta?codigo={d['codigo_alumno']}")
    html = f"""
    <html><head><meta charset='utf-8'><title>HOJA {d['codigo_alumno']}</title>
    <style>
    @page {{ size: A4 portrait; margin: 6mm; }}
    body {{ font-family: Arial; font-size: 8px; margin:0; color:#000; }}
    .borde {{ border:2px solid #000; padding:6px; }}
    .header {{ display:flex; justify-content:space-between; align-items:flex-start; }}
    .escudo {{ width:65px; text-align:center; font-size:7px; border:1px solid #000; padding:2px; }}
    table {{ width:100%; border-collapse:collapse; margin-bottom:4px; }}
    td,th {{ border:1px solid #000; padding:2px; text-align:center; height:13px; }}
    .mat {{ text-align:left; padding-left:3px; font-size:7.5px; }}
    .curso-titulo {{ background:#000; color:#fff; font-weight:bold; text-align:center; font-size:8px; padding:2px; }}
    .año-lateral {{ writing-mode: vertical-rl; background:#d9d9d9; font-weight:bold; width:18px; text-align:center; font-size:8px; }}
    .rama-titulo {{ background:#fff; color:#c00000; font-weight:bold; font-size:8px; text-align:center; border:1px solid #000; padding:2px; margin-top:5px; }}
    .foto-box {{ border:1px solid #000; width:100px; height:120px; text-align:center; }}
    .no-print {{ text-align:center; padding:8px; background:#f0f0f0; }}
    @media print {{ .no-print {{ display:none; }} }}
    </style></head><body>
    <div class='no-print'><button onclick='window.print()' style='background:#0d6efd;color:#fff;padding:10px 20px;border:none;border-radius:6px;'>🖨️ IMPRIMIR / GUARDAR PDF VERTICAL</button> <a href='/alumno/{id}' style='background:gray;color:#fff;padding:10px;text-decoration:none;border-radius:6px;'>Volver</a></div>
    <div class='borde'>
        <div class='header'>
            <div style='display:flex; gap:8px; align-items:center;'>
                <div class='escudo'>🌳<br>PAZ<br>JUSTICIA</div>
                <div>
                    <div style='font-weight:bold; font-size:9px;'>REPUBLICA DE GUINEA ECUATORIAL<br>MINISTERIO DE EDUCACION, CIENCIA, ENSEÑANZA UNIVERSITARIA Y PROFESIONAL</div>
                    <div style='font-size:14px; font-weight:bold; margin:2px 0; text-transform:uppercase;'>{d['nombre']} {d['apellidos']}</div>
                    <div style='font-size:8px;'>NATURAL DE {d.get('lugar_nacimiento','')}, DEL DISTRITO DE {d.get('distrito','')}, PROVINCIA DE {d.get('provincia','')}</div>
                    <div style='font-size:9px; font-weight:bold; margin-top:2px;'>HOJA ACADÉMICA &nbsp; IPES "{d.get('centro','PADRE SANTY—BATA.')}" &nbsp; AÑO ESCOLAR {d.get('anio','')}</div>
                </div>
            </div>
            <div class='foto-box'>FOTO<br>{foto_html}</div>
        </div>
        <div style='display:flex; gap:6px; margin-top:6px;'>
            <div style='width:50%;'>
                <table><tr><td class='año-lateral' rowspan=10>1 ESBA<br>CURSO......</td><td class='curso-titulo' colspan=2>1 ESBA</td></tr>
                    <tr><td class='mat'>Lengua Española y Lit</td><td><b>{get_n('1 ESBA','Lengua Española')}</b></td></tr>
                    <tr><td class='mat'>Matemáticas</td><td><b>{get_n('1 ESBA','Matemáticas')}</b></td></tr>
                    <tr><td class='mat'>Geografía Gra. Y de GE</td><td><b>{get_n('1 ESBA','Geografía')}</b></td></tr>
                    <tr><td class='mat'>Ciencias Naturales I</td><td><b>{get_n('1 ESBA','Ciencias Naturales')}</b></td></tr>
                    <tr><td class='mat'>E. Plástica y Visual I</td><td><b>{get_n('1 ESBA','Plástica')}</b></td></tr>
                    <tr><td class='mat'>Religión</td><td><b>{get_n('1 ESBA','Religión')}</b></td></tr>
                    <tr><td class='mat'>Francés</td><td><b>{get_n('1 ESBA','Francés')}</b></td></tr>
                    <tr><td class='mat'>Inglés</td><td><b>{get_n('1 ESBA','Inglés')}</b></td></tr>
                    <tr><td class='mat'>E. Física</td><td><b>{get_n('1 ESBA','Física')}</b></td></tr>
                </table>
                <table><tr><td class='año-lateral' rowspan=9>2 ESBA</td><td class='curso-titulo' colspan=2>2 ESBA</td></tr>
                    <tr><td class='mat'>Lengua Española y Lit</td><td><b>{get_n('2 ESBA','Lengua Española')}</b></td></tr>
                    <tr><td class='mat'>Matemáticas</td><td><b>{get_n('2 ESBA','Matemáticas')}</b></td></tr>
                    <tr><td class='mat'>Biología y Geología</td><td><b>{get_n('2 ESBA','Biología')}</b></td></tr>
                    <tr><td class='mat'>Tecnología</td><td><b>{get_n('2 ESBA','Tecnología')}</b></td></tr>
                    <tr><td class='mat'>E. Plástica y Artística I</td><td><b>{get_n('2 ESBA','Plástica')}</b></td></tr>
                    <tr><td class='mat'>Física y Química</td><td><b>{get_n('2 ESBA','Física')}</b></td></tr>
                    <tr><td class='mat'>Religión / Francés</td><td><b>{get_n('2 ESBA','Religión')}</b></td></tr>
                    <tr><td class='mat'>Inglés / E. Física</td><td><b>{get_n('2 ESBA','Inglés')}</b></td></tr>
                </table>
                <table><tr><td class='año-lateral' rowspan=12>4 ESBA<br>CURSO......</td><td class='curso-titulo' colspan=2>4 ESBA</td></tr>
                    <tr><td class='mat'>Lengua Española y Lit</td><td><b>{get_n('4 ESBA','Lengua Española')}</b></td></tr>
                    <tr><td class='mat'>Matemáticas</td><td><b>{get_n('4 ESBA','Matemáticas')}</b></td></tr>
                    <tr><td class='mat'>H. Universal</td><td><b>{get_n('4 ESBA','Universal')}</b></td></tr>
                    <tr><td class='mat'>Física y Química</td><td><b>{get_n('4 ESBA','Física')}</b></td></tr>
                    <tr><td class='mat'>Tecnología / Biología</td><td><b>{get_n('4 ESBA','Biología')}</b></td></tr>
                    <tr><td class='mat'>Biología y Geología</td><td><b>{get_n('4 ESBA','Biología')}</b></td></tr>
                    <tr><td class='mat'>E. Plástica y Artística</td><td><b>{get_n('4 ESBA','Plástica')}</b></td></tr>
                    <tr><td class='mat'>Religión</td><td><b>{get_n('4 ESBA','Religión')}</b></td></tr>
                    <tr><td class='mat'>Inglés</td><td><b>{get_n('4 ESBA','Inglés')}</b></td></tr>
                    <tr><td class='mat'>Inglés</td><td><b>{get_n('4 ESBA','Inglés')}</b></td></tr>
                    <tr><td class='mat'>E. Física</td><td><b>{get_n('4 ESBA','Física')}</b></td></tr>
                </table>
            </div>
            <div style='width:50%;'>
                <div style='border:1px dashed #000; padding:2px; text-align:center; font-size:7px; margin-bottom:4px;'>CURSO........ <b>1 BACH</b></div>
                <table>
                    <tr><td class='curso-titulo'>Asignatura</td><td class='curso-titulo' style='width:50px;'>Nota</td></tr>
                    <tr><td class='mat'>Lengua Española</td><td><b>{get_n('1 BACH - Ciencias','Lengua Española') or get_n('1 BACH','Lengua Española')}</b></td></tr>
                    <tr><td class='mat'>H. de África y de G.E.</td><td><b>{get_n('1 BACH','África')}</b></td></tr>
                    <tr><td class='mat'>Educación Física</td><td><b>{get_n('1 BACH','Física')}</b></td></tr>
                    <tr><td class='mat'>Religión / Francés</td><td><b>{get_n('1 BACH','Religión')}</b></td></tr>
                    <tr><td class='mat'>Inglés</td><td><b>{get_n('1 BACH','Inglés')}</b></td></tr>
                    <tr><td class='mat'>CC. De la Tierra y M.</td><td><b>{get_n('1 BACH','Tierra')}</b></td></tr>
                    <tr><td class='mat'>Biología</td><td><b>{get_n('1 BACH - Ciencias','Biología')}</b></td></tr>
                    <tr><td class='mat'>Matemática I</td><td><b>{get_n('1 BACH - Ciencias','Matemáticas I') or get_n('1 BACH','Matemáticas I')}</b></td></tr>
                </table>
                <div class='rama-titulo'>RAMA DE CIENCIA DE LA NATURALEZA Y SALUD</div>
                <table>
                    <tr><td class='mat'>Matemática I</td><td><b>{get_n('1 BACH','Matemática I')}</b></td></tr>
                    <tr><td class='mat'>Física y Química</td><td><b>{get_n('1 BACH','Física')}</b></td></tr>
                    <tr><td class='mat'>Dibujo Técnico I</td><td><b>{get_n('1 BACH','Dibujo')}</b></td></tr>
                    <tr><td class='mat'>Biología</td><td><b>{get_n('1 BACH','Biología')}</b></td></tr>
                </table>
                <div class='rama-titulo'>RAMA DE CIENCIAS SOCIALES Y HUMANIDADES</div>
                <table>
                    <tr><td class='mat'>Latín</td><td><b>{get_n('1 BACH - Letras','Latín') or get_n('1 BACH','Latín')}</b></td></tr>
                    <tr><td class='mat'>Griego</td><td><b>{get_n('1 BACH','Griego')}</b></td></tr>
                    <tr><td class='mat'>Geografía de G. Espa. Mund.</td><td><b>{get_n('1 BACH','Geografía')}</b></td></tr>
                    <tr><td class='mat'>Matemáticas Aplic. ACC.</td><td><b>{get_n('1 BACH','Matemáticas')}</b></td></tr>
                </table>
                <div style='border:1px dashed #000; padding:2px; text-align:center; font-size:7px; margin:6px 0;'>CURSO........ <b>2 BACH</b></div>
                <table>
                    <tr><td class='mat'>Literatura</td><td><b>{get_n('2 BACH','Literatura')}</b></td></tr>
                    <tr><td class='mat'>Historia del Mundo Actual</td><td><b>{get_n('2 BACH','Mundo Actual')}</b></td></tr>
                    <tr><td class='mat'>Historia de la Filosofía</td><td><b>{get_n('2 BACH','Filosofía')}</b></td></tr>
                    <tr><td class='mat'>Ciencia de la Naturaleza y Salud</td><td><b>{get_n('2 BACH','Naturaleza')}</b></td></tr>
                    <tr><td class='mat'>Economía de la Empresa</td><td><b>{get_n('2 BACH','Economía')}</b></td></tr>
                    <tr><td class='mat'>Religión</td><td><b>{get_n('2 BACH','Religión')}</b></td></tr>
                    <tr><td class='mat'>Francés</td><td><b>{get_n('2 BACH','Francés')}</b></td></tr>
                    <tr><td class='mat'>Inglés</td><td><b>{get_n('2 BACH','Inglés')}</b></td></tr>
                </table>
                <div class='rama-titulo'>RAMA DE CIENCIA DE LA NATURALEZA Y SALUD</div>
                <table>
                    <tr><td class='mat'>Matemáticas II</td><td><b>{get_n('2 BACH - Ciencias','Matemáticas II')}</b></td></tr>
                    <tr><td class='mat'>Electrotecnia</td><td><b>{get_n('2 BACH','Electrotecnia')}</b></td></tr>
                    <tr><td class='mat'>Química</td><td><b>{get_n('2 BACH - Ciencias','Química')}</b></td></tr>
                    <tr><td class='mat'>Geografía</td><td><b>{get_n('2 BACH','Geografía')}</b></td></tr>
                </table>
                <div class='rama-titulo'>RAMA DE TECNOLOGÍA</div>
                <table>
                    <tr><td class='mat'>Tecnología Industrial</td><td><b>{get_n('2 BACH','Tecnología')}</b></td></tr>
                    <tr><td class='mat'>Matemáticas II</td><td><b>{get_n('2 BACH','Matemáticas II')}</b></td></tr>
                    <tr><td class='mat'>Electrotecnia</td><td><b>{get_n('2 BACH','Electrotecnia')}</b></td></tr>
                    <tr><td class='mat'>Dibujo Técnico</td><td><b>{get_n('2 BACH','Dibujo')}</b></td></tr>
                </table>
                <div class='rama-titulo'>RAMA DE HUMANIDADES Y CIENCIAS SOCIALES</div>
                <table>
                    <tr><td class='mat'>Matemáticas Apl. A las C.S. II</td><td><b>{get_n('2 BACH - Letras','Matemáticas')}</b></td></tr>
                    <tr><td class='mat'>Historia de Arte</td><td><b>{get_n('2 BACH - Letras','Arte')}</b></td></tr>
                    <tr><td class='mat'>Latín</td><td><b>{get_n('2 BACH - Letras','Latín')}</b></td></tr>
                    <tr><td class='mat'>Griego</td><td><b>{get_n('2 BACH - Letras','Griego')}</b></td></tr>
                </table>
            </div>
        </div>
        <div style='display:flex; justify-content:space-between; align-items:flex-end; margin-top:6px; border-top:1px solid #000; padding-top:4px;'>
            <div style='display:flex; gap:6px; align-items:center;'>
                <img src='{qr}' style='width:75px; height:75px;'>
                <div style='font-size:6.5px; width:320px; text-align:justify; color:#c00000;'>
                Cualquiera que intente falsificar o duplicar este documento académico, estará incurriendo en un delito de "de falsificación". Los antecedentes de ésta Hoja Académica, están registrados en una base de Datos Nacional de Guinea Ecuatorial.<br>
                Verificación: https://ceacge-final.onrender.com/consulta?codigo={d['codigo_alumno']}
                </div>
            </div>
            <div style='font-size:8px; font-weight:bold;'>COD: CEA-001-AA &nbsp; {d['codigo_alumno']}</div>
        </div>
    </div>
    </body></html>
    """
    return html

@app.route('/fotos/<path:filename>')
def fotos(filename):
    try: return send_from_directory(UPLOAD_FOLDER, filename)
    except: return "Foto no encontrada", 404

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
