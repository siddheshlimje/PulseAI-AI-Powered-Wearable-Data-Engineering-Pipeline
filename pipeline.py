"""Daily CSV landing, validation and atomic loads. All paths relative to project."""
import csv, hashlib, json, os, random, re, sqlite3, uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REAL = os.getenv('PULSE_MODE','demo') == 'csv'
HOME = ROOT/'state'/('csv' if REAL else 'profiles_v3')
DEMO_USERS = ['Siddhesh','Mihir','Aditya']
FIELDS = 'user_id day_key device hours sleep rhr steps minutes_active activity recovery stress'.split()
DAY = timedelta(days=1)


def connect():
    HOME.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(HOME/'pulse.db',timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    for script in ('schema','views'):
        db.executescript((ROOT/'sql'/f'{script}.sql').read_text())
    return db


def sample(user,day):
    rng = random.Random(user+day.isoformat())
    stress = rng.randint(10,93)
    steps = rng.randint(2900,10600)+(3100 if day.weekday()>4 else 0)
    hours = round(8.9-stress*.032+rng.uniform(-.75,.65),1)
    score = min(100,round(hours*10+6+rng.gauss(0,4)))
    recovery = min(100,round(score*.82+27-stress*.34))
    bpm = round(82-recovery*.29+rng.gauss(0,2))
    active = round(steps/180)
    if rng.random()<.045:
        active = ''
    return [user,day.isoformat(),'Band-'+user,hours,score,bpm,steps,active,
            'Run' if steps>9500 else 'Walk',recovery,stress]


def generate(folder,start,end):
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/f'{start}_{end}.csv'
    tmp = path.with_suffix("."+uuid.uuid4().hex+".tmp")
    with tmp.open('w',newline='',encoding='utf8') as out:
        writer = csv.writer(out)
        writer.writerow(FIELDS)
        while start<=end:
            for user in DEMO_USERS:
                writer.writerow(sample(user,start))
            start += DAY
    tmp.replace(path)
    return path


def validate(row,today):
    if None in row or None in row.values():
        raise ValueError('wrong field count')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',row['user_id']):
        raise ValueError('invalid user_id')
    d = date.fromisoformat(row['day_key'])
    if d.isoformat()!=row['day_key'] or d>=today:
        raise ValueError('expected completed day YYYY-MM-DD')
    if not row['device'].strip():
        raise ValueError('missing device')
    values = [row[k] for k in FIELDS[:3]]
    for key,low,high in [('hours',0,24),('sleep',0,100),('rhr',1,250),
                         ('steps',0,200000),('minutes_active',0,1440),
                         ('activity',0,0),('recovery',0,100),('stress',0,100)]:
        val = row[key].strip()
        if val and key!='activity':
            val = float(val) if key=='hours' else int(val)
            if not low<=val<=high:
                raise ValueError(f'invalid {key}')
        values.append(None if val=='' else val)
    if all(values[i] is None for i in [3,4,5,6,7,9,10]):
        raise ValueError('no measurements')
    return values+[d.toordinal(),str(d-d.weekday()*DAY)]


def load(db,path,today):
    import io
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    rows = csv.DictReader(io.StringIO(blob.decode('utf-8-sig'),newline=''),strict=True)
    if sorted(rows.fieldnames or [])!=sorted(FIELDS):
        raise ValueError(f'{path.name}: expected {FIELDS}')
    with db:
        cur = db.execute('INSERT OR IGNORE INTO batches VALUES(NULL,?,?,?,0,0)',
                         (path.name,digest,datetime.now(timezone.utc).isoformat()))
        if not cur.rowcount:
            return (0,0)
        batch = cur.lastrowid
        good = bad = 0
        for i,row in enumerate(rows,2):
            problem = None
            try:
                data = validate(row,today)
            except ValueError as e:
                problem = str(e)
                bad += 1
            else:
                updates = ','.join(f'{k}=excluded.{k}' for k in FIELDS[2:]+['batch_id'])
                db.execute('INSERT INTO daily VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?) '
                           'ON CONFLICT(user_id,day_key) DO UPDATE SET '+updates,data+[batch])
                good += 1
            db.execute('INSERT INTO raw_events VALUES(?,?,?,?)',
                       (batch,i,json.dumps(row),problem))
        db.execute('UPDATE batches SET accepted=?, rejected=? WHERE id=?',(good,bad,batch))
    return good,bad


def ingest(db,today):
    if REAL:
        paths = sorted((ROOT/'inbox').glob('*.csv'))
    else:
        last = db.execute('SELECT MAX(day_key) FROM daily').fetchone()[0]
        start = date.fromisoformat(last)+DAY if last else today-90*DAY
        paths = [generate(HOME/'landing',start,today-DAY)] if start<today else []
    for path in paths:
        print(path.name, 'accepted / rejected',load(db,path,today))
