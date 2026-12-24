from datetime import date, datetime, timedelta
from pathlib import Path
import mimetypes
import sqlite3
from flask import Flask, abort, redirect, render_template_string, request, send_file, url_for, Response

BASE = Path(__file__).resolve().parent
DB = BASE / "diary.sqlite3"
FOLDERS = BASE / "folders.txt"
app = Flask(__name__)

HTML = '''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Localhost Diary</title><style>
body{font:16px system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#242323;background:#f8f6f1}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #ccc}a{color:#795548}main{display:grid;grid-template-columns:220px 1fr;gap:2rem;margin-top:1.5rem}aside a{display:block;padding:.35rem}article{background:white;padding:1.2rem;border-radius:8px;margin-bottom:1rem}.media{max-width:100%;max-height:70vh}audio{width:100%}textarea{width:100%;min-height:130px}input,button,textarea{font:inherit;padding:.5rem}small{color:#666}.day-heading{display:flex;align-items:center;gap:1rem}.day-heading h2{margin:.4rem 0}.day-arrow{display:inline-flex;align-items:center;justify-content:center;width:2.4rem;height:2.4rem;border-radius:50%;background:#fff;text-decoration:none;font-size:1.4rem}.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px;margin-top:1rem}.cal>b{text-align:center;padding:.5rem}.cell{position:relative;min-height:90px;background:#fff;border:1px solid #e1ddd5;border-radius:6px;padding:5px;text-decoration:none;color:#242323;overflow:hidden}.cell.has{border-color:#b88d79}.cell img{display:block;width:100%;height:66px;object-fit:cover;border-radius:4px;margin-top:3px}.cell small{display:block;text-align:center;margin-top:12px}.empty{background:transparent;border-color:transparent}@media(max-width:650px){main{grid-template-columns:1fr}.cell{min-height:62px}.cell img{height:42px}.cal{gap:2px}}
</style></head><body><header><h1>Localhost Diary</h1><nav><a href="{{url_for('calendar')}}">Calendar</a> · <a href="{{url_for('export_notes')}}">Export notes (.txt)</a> · <a href="{{url_for('settings')}}">Folders</a></nav></header><main><aside><h3>Days</h3>{% for d in days %}<a href="{{url_for('home',day=d)}}">{{d}}</a>{% endfor %}</aside><section>{% if calendar %}<h2>{{month_label}}</h2><nav><a href="{{url_for('calendar',month=prev)}}">← Previous</a> · <a href="{{url_for('calendar',month=next)}}">Next →</a></nav><div class="cal">{% for w in ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'] %}<b>{{w}}</b>{% endfor %}{% for cell in cells %}{% if cell.day %}<a class="cell {{'has' if cell.content else ''}}" href="{{url_for('home',day=cell.day)}}"><span>{{cell.number}}</span>{% if cell.thumb %}<img src="{{url_for('media',key=cell.thumb)}}">{% elif cell.content %}<small>●</small>{% endif %}</a>{% else %}<div class="cell empty"></div>{% endif %}{% endfor %}</div>{% elif selected %}<div class="day-heading"><a class="day-arrow" href="{{url_for('home',day=previous)}}" aria-label="Previous day">←</a><h2>{{selected}}</h2><a class="day-arrow" href="{{url_for('home',day=following)}}" aria-label="Next day">→</a></div><article><h3>New diary entry</h3><form method="post" action="{{url_for('note')}}"><input type="hidden" name="day" value="{{selected}}"><textarea name="body" placeholder="Write a note…" required></textarea><p><button>Save note</button></p></form></article>{% for item in items %}<article>{% if item.kind=='note' %}<p style="white-space:pre-wrap">{{item.body}}</p><small>Diary entry</small>{% elif item.kind=='image' %}<img class="media" src="{{url_for('media',key=item.key)}}"><p><small>{{item.name}}</small></p>{% elif item.kind=='audio' %}<audio controls src="{{url_for('media',key=item.key)}}"></audio><p><small>{{item.name}}</small></p>{% else %}<p><a href="{{url_for('media',key=item.key)}}">{{item.name}}</a></p>{% endif %}</article>{% else %}<p>No files or notes for this day yet.</p>{% endfor %}{% else %}<h2>Your local diary</h2><p>Choose a day to browse its files and notes. Put one folder path per line in <code>folders.txt</code>.</p><form method="post" action="{{url_for('refresh')}}"><button>Scan folders now</button></form><p><a href="{{url_for('calendar')}}">Open calendar</a></p>{% endif %}</section></main></body></html>'''

def db():
    con = sqlite3.connect(DB)
    con.execute('create table if not exists notes(id integer primary key, day text not null, body text not null, created text not null)')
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

def indexed():
    rows=[]
    for root in roots():
        for p in root.rglob('*'):
            try:
                if not p.is_file(): continue
                st=p.stat(); d=datetime.fromtimestamp(st.st_mtime).date().isoformat()
                mime=mimetypes.guess_type(p.name)[0] or ''
                kind='image' if mime.startswith('image/') else 'audio' if mime.startswith('audio/') else 'file'
                rows.append(dict(day=d,name=p.name,kind=kind,key=str(p.resolve())))
            except OSError: pass
    return rows

@app.get('/calendar')
def calendar():
    files=indexed(); con=db(); notes=con.execute('select day from notes').fetchall(); con.close()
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
    return render_template_string(HTML,days=days,selected='',items=[],calendar=True,cells=cells,month_label=month.strftime('%B %Y'),prev=prev,next=nxt)

@app.get('/')
def home():
    files=indexed(); con=db(); notes=con.execute('select id,day,body from notes order by id desc').fetchall(); con.close()
    days=sorted({x['day'] for x in files}|{n[1] for n in notes}, reverse=True)
    selected=request.args.get('day') or (days[0] if days else '')
    items=[x for x in files if x['day']==selected]
    items += [dict(day=d,kind='note',body=b,name='Note',key='') for _,d,b in notes if d==selected]
    items.sort(key=lambda item: 0 if item['kind']=='note' else 1)
    ordered=sorted(days)
    previous=ordered[ordered.index(selected)-1] if selected in ordered and ordered.index(selected)>0 else selected
    following=ordered[ordered.index(selected)+1] if selected in ordered and ordered.index(selected)<len(ordered)-1 else selected
    return render_template_string(HTML,days=days,selected=selected,items=items,calendar=False,previous=previous,following=following)

@app.post('/note')
def note():
    d=request.form.get('day',''); body=request.form.get('body','').strip()
    try: date.fromisoformat(d)
    except ValueError: abort(400)
    if body:
        con=db(); con.execute('insert into notes(day,body,created) values(?,?,?)',(d,body,datetime.now().isoformat())); con.commit(); con.close()
    return redirect(url_for('home',day=d))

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
def refresh(): return redirect(url_for('home'))

if __name__=='__main__':
    db(); roots(); app.run(host='127.0.0.1',port=5000,debug=False)
