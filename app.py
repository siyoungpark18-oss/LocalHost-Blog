from datetime import date, datetime, timedelta
from pathlib import Path
import mimetypes
import hashlib
import sqlite3
import time
from flask import Flask, abort, redirect, render_template_string, request, send_file, url_for, Response

BASE = Path(__file__).resolve().parent
DB = BASE / "diary.sqlite3"
FOLDERS = BASE / "folders.txt"
app = Flask(__name__)
_index_cache = None
_index_cache_at = 0.0

HTML = '''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Localhost Diary</title><style>
body{font:16px system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#242323;background:#f8f6f1}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #ccc}.scan-inline{display:inline}a{color:#795548}main{display:grid;grid-template-columns:220px 1fr;gap:2rem;margin-top:1.5rem}aside a{display:block;padding:.35rem}article{background:white;padding:1.2rem;border-radius:8px;margin-bottom:1rem}.media{max-width:100%;max-height:70vh}audio{width:100%}textarea{width:100%;min-height:130px}input,button,textarea{font:inherit;padding:.5rem}small{color:#666}.day-heading{display:flex;align-items:center;gap:1rem}.day-heading h2{margin:.4rem 0}.day-current{background:#fff;box-shadow:0 2px 10px #0003;border-radius:6px;font-weight:700}.day-star{font-size:1.3rem;padding:0;border:0;background:none;color:#795548;text-decoration:underline;cursor:pointer}.day-arrow{display:inline-flex;align-items:center;justify-content:center;width:2.4rem;height:2.4rem;border-radius:50%;background:#fff;text-decoration:none;font-size:1.4rem}.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px;margin-top:1rem}.cal>b{text-align:center;padding:.5rem}.cell{position:relative;min-height:90px;background:#fff;border:1px solid #e1ddd5;border-radius:6px;padding:5px;text-decoration:none;color:#242323;overflow:hidden}.cell.has{border-color:#b88d79}.cell img{display:block;width:100%;height:66px;object-fit:cover;border-radius:4px;margin-top:3px}.cell small{display:block;text-align:center;margin-top:12px}.empty{background:transparent;border-color:transparent}@media(max-width:650px){main{grid-template-columns:1fr}.cell{min-height:62px}.cell img{height:42px}.cal{gap:2px}}
body{font:16px system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#242323;background:#f8f6f1}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #ccc}.scan-inline{display:inline}a{color:#795548}main{display:grid;grid-template-columns:220px 1fr;gap:2rem;margin-top:1.5rem}aside a{display:block;padding:.35rem}article{background:white;padding:1.2rem;border-radius:8px;margin-bottom:1rem}.media{max-width:100%;max-height:70vh}audio{width:100%}textarea{width:100%;min-height:130px}input,button,textarea{font:inherit;padding:.5rem}small{color:#666}.image-caption{display:flex;align-items:center;gap:.25rem;margin:.15rem 0 0}.image-caption small{overflow-wrap:anywhere}.saved-image-note{white-space:pre-wrap;margin:.45rem 0;width:100%;box-sizing:border-box}.image-edit-form{width:100%;box-sizing:border-box;margin-top:.45rem}.image-edit-form textarea{display:block;width:100%;box-sizing:border-box;min-height:120px}.image-edit-form[hidden]{display:none}.edit-image-note,.save-image-note{border:0;background:transparent;padding:.1rem .2rem;line-height:1;cursor:pointer}.edit-image-note{font-size:.85rem}.edit-image-note svg{width:14px;height:14px;display:block;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.save-image-note{font-size:1rem}.image-note form{margin-top:.25rem}.day-heading{display:flex;align-items:center;gap:1rem}.day-heading h2{margin:.4rem 0}.day-current{background:#fff;box-shadow:0 2px 10px #0003;border-radius:6px;font-weight:700}.day-star{font-size:1.3rem;padding:0;border:0;background:none;color:#795548;text-decoration:underline;cursor:pointer}.day-arrow{display:inline-flex;align-items:center;justify-content:center;width:2.4rem;height:2.4rem;border-radius:50%;background:#fff;text-decoration:none;font-size:1.4rem}.view-controls{display:flex;gap:.35rem;margin:.5rem 0 1rem}.view-controls button{padding:0;border:0;background:none;color:#795548;text-decoration:underline;cursor:pointer}.scan-inline button,article form button{padding:0;border:0;background:none;color:#795548;text-decoration:underline;cursor:pointer}.image-gallery{display:grid;gap:.5rem}.image-gallery.compact{grid-template-columns:1fr}.image-gallery.grid2{grid-template-columns:repeat(2,minmax(0,1fr))}.image-gallery.grid3{grid-template-columns:repeat(3,minmax(0,1fr))}.image-gallery.grid2 article,.image-gallery.grid3 article{padding:.45rem;margin:0;min-width:0}.image-gallery.grid2 .media,.image-gallery.grid3 .media{display:block;width:100%;height:220px;object-fit:contain}.image-gallery.grid3 .media{height:155px}.image-gallery .image-caption small{font-size:.75rem}.image-gallery .image-edit-form textarea{min-height:80px}.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px;margin-top:1rem}.cal>b{text-align:center;padding:.5rem}.cell{position:relative;min-height:90px;background:#fff;border:1px solid #e1ddd5;border-radius:6px;padding:5px;text-decoration:none;color:#242323;overflow:hidden}.cell.has{border-color:#b88d79}.cell img{display:block;width:100%;height:66px;object-fit:cover;border-radius:4px;margin-top:3px}.cell small{display:block;text-align:center;margin-top:12px}.empty{background:transparent;border-color:transparent}@media(max-width:650px){main{grid-template-columns:1fr}.cell{min-height:62px}.cell img{height:42px}.cal{gap:2px}.image-gallery.grid3 .media{height:100px}}
</style></head><body><header><h1>Localhost Diary</h1><nav><a href="{{url_for('calendar')}}">Calendar</a> · <a href="{{url_for('starred')}}">★ Starred days</a> · <a href="{{url_for('export_notes')}}">Export notes (.txt)</a> · <a href="{{url_for('settings')}}">Folders</a> · <form class="scan-inline" method="post" action="{{url_for('refresh')}}"><button title="Scan folders now">↻ Scan</button></form></nav></header><main><aside><h3>{{'Starred days' if starred_view else 'Days'}}</h3>{% for d in days %}<a class="{{'day-current' if d==selected else ''}}" href="{{url_for('home',day=d,starred='1' if starred_view else None)}}">{{d}}{% if d in stars %} ★{% endif %}</a>{% endfor %}</aside><section>{% if starred_view and not selected %}<h2>Starred days</h2><p>No starred days yet. Open a day and click ☆ to star it.</p>{% elif calendar %}<h2>{{month_label}}</h2><nav><a href="{{url_for('calendar',month=prev)}}">← Previous</a> · <a href="{{url_for('calendar',month=next)}}">Next →</a></nav><div class="cal">{% for w in ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'] %}<b>{{w}}</b>{% endfor %}{% for cell in cells %}{% if cell.day %}<a class="cell {{'has' if cell.content else ''}}" href="{{url_for('home',day=cell.day)}}"><span>{{cell.number}}</span>{% if cell.thumb %}<img src="{{url_for('media',key=cell.thumb)}}">{% elif cell.content %}<small>●</small>{% endif %}</a>{% else %}<div class="cell empty"></div>{% endif %}{% endfor %}</div>{% elif selected %}<div class="day-heading"><a class="day-arrow" href="{{url_for('home',day=previous,starred='1' if starred_view else None)}}" aria-label="Previous day">←</a><h2>{{selected}}</h2><form method="post" action="{{url_for('toggle_star')}}"><input type="hidden" name="day" value="{{selected}}"><button class="day-star" title="{{'Unstar day' if starred else 'Star day'}}">{{'★' if starred else '☆'}}</button></form><a class="day-arrow" href="{{url_for('home',day=following,starred='1' if starred_view else None)}}" aria-label="Next day">→</a></div><article><h3>New diary entry</h3><form method="post" action="{{url_for('note')}}"><input type="hidden" name="day" value="{{selected}}"><textarea name="body" placeholder="Write a note…" required></textarea><p><button>Save note</button></p></form></article><div class="view-controls"><button type="button" onclick="setImageView('compact')">List</button><button type="button" onclick="setImageView('grid2')">2 × 2</button><button type="button" onclick="setImageView('grid3')">3 × 3</button></div>{% for item in items %}<article>{% if item.kind=='note' %}<p style="white-space:pre-wrap">{{item.body}}</p><small>Diary entry</small>{% elif item.kind=='image' %}<img class="media" src="{{url_for('media',key=item.key)}}"><div class="image-caption"><small>{{item.name}}</small><button class="edit-image-note" type="button" title="{{'Edit image note' if item.image_note else 'Add image note'}}" aria-label="{{'Edit image note' if item.image_note else 'Add image note'}}" onclick="const f=this.closest('article').querySelector('.image-edit-form'); f.hidden=!f.hidden; if(!f.hidden) f.querySelector('textarea').focus()"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v5"/><path d="m14.5 17.5 5.7-5.7a1.4 1.4 0 0 1 2 2l-5.7 5.7-3.5 1z"/></svg></button></div>{% if item.image_note %}<p class="saved-image-note">{{item.image_note}}</p>{% endif %}<form class="image-edit-form" method="post" action="{{url_for('image_note')}}" hidden><input type="hidden" name="hash" value="{{item.hash}}"><textarea name="body" placeholder="Add an image note…">{{item.image_note}}</textarea><button class="save-image-note" title="Save image note" aria-label="Save image note">✓</button></form>{% elif item.kind=='audio' %}<audio controls src="{{url_for('media',key=item.key)}}"></audio><p><small>{{item.name}}</small></p>{% else %}<p><a href="{{url_for('media',key=item.key)}}">{{item.name}}</a></p>{% endif %}</article>{% else %}<p>No files or notes for this day yet.</p>{% endfor %}<script>function setImageView(mode){localStorage.setItem('diary-image-view',mode);applyImageView()}function applyImageView(){const section=document.querySelector('main section');if(!section)return;let gallery=section.querySelector('.image-gallery');if(!gallery){gallery=document.createElement('div');gallery.className='image-gallery';const imgs=[...section.querySelectorAll(':scope > article')].filter(a=>a.querySelector('img.media'));if(!imgs.length)return;imgs[0].before(gallery);imgs.forEach(a=>gallery.appendChild(a))}gallery.className='image-gallery '+(localStorage.getItem('diary-image-view')||'compact')}applyImageView();document.querySelectorAll('form[method=post]').forEach(f=>f.addEventListener('submit',()=>sessionStorage.setItem('diary-scroll-y',String(window.scrollY))));const savedY=sessionStorage.getItem('diary-scroll-y');if(savedY!==null){sessionStorage.removeItem('diary-scroll-y');window.scrollTo(0,Number(savedY))}</script>{% else %}<h2>Your local diary</h2><p>Choose a day to browse its files and notes. Put one folder path per line in <code>folders.txt</code>.</p><form method="post" action="{{url_for('refresh')}}"><button>Scan folders now</button></form><p><a href="{{url_for('calendar')}}">Open calendar</a></p>{% endif %}</section></main></body></html>'''

def db():
    con = sqlite3.connect(DB)
    con.execute('create table if not exists notes(id integer primary key, day text not null, body text not null, created text not null)')
    con.execute('create table if not exists image_notes(hash text primary key, body text not null, updated text not null)')
    con.execute('create table if not exists starred_days(day text primary key, created text not null)')
    con.execute('create table if not exists image_hash_cache(path text primary key, size integer not null, mtime_ns integer not null, hash text not null)')
    return con

def roots():
    if not FOLDERS.exists(): FOLDERS.write_text('# One folder path per line. Subfolders are scanned too.\n', encoding='utf8')
    result=[]
    for line in FOLDERS.read_text(encoding='utf8').splitlines():
        line=line.strip()
        if line and not line.startswith('#'):
            p=Path(line).expanduser()
            if p.is_dir(): result.append(p.resolve())
    return result

def indexed(force=False):
    global _index_cache, _index_cache_at
    now=time.monotonic()
    if not force and _index_cache is not None and now-_index_cache_at < 20:
        return _index_cache
    rows=[]
    con=db()
    for root in roots():
        for p in root.rglob('*'):
            try:
                if not p.is_file(): continue
                st=p.stat(); d=datetime.fromtimestamp(st.st_mtime).date().isoformat()
                mime=mimetypes.guess_type(p.name)[0] or ''
                kind='image' if mime.startswith('image/') else 'audio' if mime.startswith('audio/') else 'file'
                row=dict(day=d,name=p.name,kind=kind,key=str(p.resolve()))
                if kind=='image':
                    path=str(p.resolve()); cached=con.execute('select size,mtime_ns,hash from image_hash_cache where path=?',(path,)).fetchone()
                    if cached and cached[0]==st.st_size and cached[1]==st.st_mtime_ns:
                        digest=cached[2]
                    else:
                        h=hashlib.sha256()
                        with p.open('rb') as f:
                            for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
                        digest=h.hexdigest()
                        con.execute('insert into image_hash_cache(path,size,mtime_ns,hash) values(?,?,?,?) on conflict(path) do update set size=excluded.size,mtime_ns=excluded.mtime_ns,hash=excluded.hash',(path,st.st_size,st.st_mtime_ns,digest))
                    row['hash']=digest
                rows.append(row)
            except OSError: pass
    con.commit(); con.close()
    _index_cache=rows
    _index_cache_at=time.monotonic()
    return rows

@app.get('/calendar')
def calendar():
    files=indexed(); con=db(); notes=con.execute('select day from notes').fetchall(); stars={r[0] for r in con.execute('select day from starred_days')}; con.close()
    populated={x['day'] for x in files}|{x[0] for x in notes}
    today=date.today()
    try: month=date.fromisoformat(request.args.get('month',today.strftime('%Y-%m')+'-01')).replace(day=1)
    except ValueError: month=today.replace(day=1)
    start=month.weekday(); count=(date(month.year+month.month//12,month.month%12+1,1)-month).days
    cells=[{'day':'','number':'','content':False,'thumb':''} for _ in range(start)]
    for i in range(1,count+1):
        d=date(month.year,month.month,i).isoformat(); pics=[x for x in files if x['day']==d and x['kind']=='image']
        cells.append({'day':d,'number':i,'content':d in populated,'thumb':pics[0]['key'] if pics else ''})
    cells += [{'day':'','number':'','content':False,'thumb':''}]*((7-len(cells)%7)%7)
    prev=(month-timedelta(days=1)).replace(day=1).isoformat(); nxt=(month.replace(day=28)+timedelta(days=4)).replace(day=1).isoformat()
    days=sorted(populated,reverse=True)
    return render_template_string(HTML,days=days,selected='',items=[],calendar=True,starred_view=False,stars=stars,cells=cells,month_label=month.strftime('%B %Y'),prev=prev,next=nxt)

@app.get('/')
def home():
    files=indexed(); con=db(); notes=con.execute('select id,day,body from notes order by id desc').fetchall(); stars={r[0] for r in con.execute('select day from starred_days')}; con.close()
    con=db(); image_notes=dict(con.execute('select hash,body from image_notes').fetchall()); con.close()
    days=sorted({x['day'] for x in files}|{n[1] for n in notes}, reverse=True)
    starred_view=request.args.get('starred')=='1'
    if starred_view: days=[d for d in days if d in stars]
    selected=request.args.get('day') or (days[0] if days else '')
    items=[x for x in files if x['day']==selected]
    items += [dict(day=d,kind='note',body=b,name='Note',key='') for _,d,b in notes if d==selected]
    items.sort(key=lambda item: 0 if item['kind']=='note' else 1)
    for item in items:
        if item['kind']=='image': item['image_note']=image_notes.get(item['hash'],'')
    ordered=sorted(days)
    previous=ordered[ordered.index(selected)-1] if selected in ordered and ordered.index(selected)>0 else selected
    following=ordered[ordered.index(selected)+1] if selected in ordered and ordered.index(selected)<len(ordered)-1 else selected
    return render_template_string(HTML,days=days,selected=selected,items=items,calendar=False,previous=previous,following=following,starred=selected in stars,starred_view=starred_view,stars=stars)

@app.get('/starred')
def starred():
    return redirect(url_for('home', starred='1'))

@app.post('/note')
def note():
    d=request.form.get('day',''); body=request.form.get('body','').strip()
    try: date.fromisoformat(d)
    except ValueError: abort(400)
    if body:
        con=db(); con.execute('insert into notes(day,body,created) values(?,?,?)',(d,body,datetime.now().isoformat())); con.commit(); con.close()
    return redirect(url_for('home',day=d))

@app.post('/star-day')
def toggle_star():
    d=request.form.get('day','')
    try: date.fromisoformat(d)
    except ValueError: abort(400)
    con=db()
    if con.execute('select 1 from starred_days where day=?',(d,)).fetchone(): con.execute('delete from starred_days where day=?',(d,))
    else: con.execute('insert into starred_days(day,created) values(?,?)',(d,datetime.now().isoformat()))
    con.commit(); con.close()
    return redirect(request.referrer or url_for('home',day=d))

@app.post('/image-note')
def image_note():
    image_hash=request.form.get('hash',''); body=request.form.get('body','').strip()
    if len(image_hash)!=64 or any(c not in '0123456789abcdef' for c in image_hash): abort(400)
    con=db()
    if body: con.execute('insert into image_notes(hash,body,updated) values(?,?,?) on conflict(hash) do update set body=excluded.body,updated=excluded.updated',(image_hash,body,datetime.now().isoformat()))
    else: con.execute('delete from image_notes where hash=?',(image_hash,))
    con.commit(); con.close()
    return redirect(request.referrer or url_for('home'))

@app.get('/export-notes')
def export_notes():
    con=db(); rows=con.execute('select day,body from notes order by day,id').fetchall(); con.close()
    text='Localhost Diary — text entries\n'+'='*32+'\n\n'
    text += '\n\n'.join(f'{day}\n'+'-'*len(day)+'\n'+body for day,body in rows)
    return Response(text, mimetype='text/plain; charset=utf-8', headers={'Content-Disposition':'attachment; filename="diary-notes.txt"'})

@app.get('/media')
def media():
    target=Path(request.args.get('key','')).resolve()
    if not any(target.is_relative_to(root) for root in roots()) or not target.is_file(): abort(404)
    return send_file(target)

@app.route('/settings',methods=['GET','POST'])
def settings():
    if request.method=='POST':
        lines=request.form.get('folders','')
        FOLDERS.write_text('# One folder path per line. Subfolders are scanned too.\n'+lines.strip()+'\n',encoding='utf8')
        return redirect(url_for('home'))
    if not FOLDERS.exists(): roots()
    value='\n'.join(x for x in FOLDERS.read_text(encoding='utf8').splitlines() if x.strip() and not x.lstrip().startswith('#'))
    return '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Folders</title><style>body{font:16px system-ui;max-width:700px;margin:2rem auto;padding:0 1rem}textarea{width:100%;min-height:200px;font:inherit}</style><h1>Folders to scan</h1><p>One folder path per line. Subfolders are included. Files stay where they are; dates come from file modification times.</p><form method="post"><textarea name="folders">'''+value.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')+'''</textarea><p><button>Save folders</button></p></form><p><a href="/">Back to diary</a></p>'''

@app.post('/refresh')
def refresh():
    indexed(force=True)
    return redirect(url_for('home'))

if __name__=='__main__':
    db(); roots(); app.run(host='127.0.0.1',port=5050,debug=False)
