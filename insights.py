"""Local nearest-example intent classification and evidence-based reporting."""
from collections import Counter
from math import log, sqrt
import re
from statistics import mean, correlation, StatisticsError
from pipeline import DAY

EXAMPLES = {
 'sleep':['why was my sleep bad this week','sleep score','poor nights','sleep trend','how well did I sleep','sleep quality','was my sleep worse on certain days','was sleep improving'],
 'hours':['hours of sleep','sleep duration','how long did I sleep'],
 'rhr':['resting heart rate','heart rate change','bpm','pulse','rhr elevated','how did my resting heart rate change over the last seven days'],
 'steps':['step count','steps','how far did I walk','daily steps','activity levels'],
 'recovery':['which days had the worst recovery','recovery score','lowest recovery','recover'],
 'link':['did my activity levels affect my sleep','activity sleep','steps sleep','did activity affect sleep','relationship between sleep and exercise','correlation steps sleep','sleep after walking'],
 'summary':['weekly summary','what changed between this week and last week','overview','report','weekly comparison']
}
STOP = set('a the did was is how my i of in for to this last over days which had on and'.split())


def tokens(s):
    return Counter(w for w in re.findall('[a-z]+',s.lower()) if w not in STOP)


TRAIN = [(k,tokens(s)) for k,examples in EXAMPLES.items() for s in examples]
DF = Counter(w for _,doc in TRAIN for w in doc)


def vector(doc):
    weights = {w:n*(1+log((len(TRAIN)+1)/(1+DF[w]))) for w,n in doc.items()}
    norm = sqrt(sum(v*v for v in weights.values())) or 1
    return {w:v/norm for w,v in weights.items()}


MODEL = [(label,vector(doc)) for label,doc in TRAIN]


def intent(q):
    x = vector(tokens(q))
    score,key = max((sum(v*x.get(w,0) for w,v in doc.items()),label) for label,doc in MODEL)
    return key if score>=.32 else None


def records(db,user,end,n=14):
    return [dict(r) for r in db.execute(
        'SELECT * FROM overview WHERE user_id=? AND day_key BETWEEN ? AND ? ORDER BY day_key',
        (user,str(end-(n-1)*DAY),str(end)))]


LABEL = dict(sleep='Sleep score',rhr='Resting HR (bpm)',steps='Steps',
             recovery='Recovery',hours='Sleep (hours)')


def avg(rows,key):
    vals = [r[key] for r in rows if r[key]!=None]
    return round(mean(vals),1) if vals else None


def compare(rows,end,key):
    split = str(end-6*DAY)
    current = [r for r in rows if r['day_key']>=split and r[key]!=None]
    previous = [r for r in rows if r['day_key']<split and r[key]!=None]
    a,b = avg(current,key),avg(previous,key)
    change = f' ({a-b:+.1f})' if None not in (a,b) else ''
    return (f"{LABEL[key]}: {a if a!=None else '—'} ({len(current)}/7 days) vs "
            f"{b if b!=None else '—'} ({len(previous)}/7){change}.")


def answer(db,user,end,q):
    key = intent(q)
    if not key or re.search(r'\b(month|year|today|yesterday|30|14|medication|diagnose|diagnosis)\b',q.lower()):
        return 'Try a seven-day question about sleep, resting HR, steps, recovery or their weekly changes.'
    rows = records(db,user,end)
    week = [r for r in rows if r['day_key']>=str(end-6*DAY)]
    if not week:
        return 'No records in the latest seven completed days.'
    prefix = f'{end-6*DAY} to {end} · weekly averages vs prior 7 days\n'
    if key=='summary':
        return prefix+'\n'.join(compare(rows,end,k) for k in LABEL)
    if key=='link':
        pairs = [(r['steps'],r['sleep']) for r in week if None not in (r['steps'],r['sleep'])]
        try:
            if len(pairs)<3:
                raise StatisticsError()
            coef = correlation(*zip(*pairs))
        except StatisticsError:
            return 'Need at least three paired days with variation in both steps and sleep.'
        return (f'{end-6*DAY} to {end} · Steps and subsequent sleep score\n'
                f'Pearson r = {coef:+.2f} across {len(pairs)} paired days. '
                'This small sample cannot establish cause or predict future sleep.')
    text = prefix+compare(rows,end,key)
    measured = sorted((r for r in week if r[key]!=None),key=lambda r:r[key])
    if measured:
        high = bool(re.search(r'best|highest|most',q.lower()))
        chosen = measured[::-1] if high else measured
        text += ('\nHighest' if high else '\nLowest')+' readings: '+', '.join(
            f"{r['day_key']} ({r[key]})" for r in chosen[:2])+'.'
        if key=='sleep':
            low = [r for r in measured if r['poor']]
            text += f'\n{len(low)} of {len(measured)} scores were below 70.'
            for group,label in [(low,'Below 70'),([r for r in measured if not r['poor']],'70 or above')]:
                if group:
                    text += f" {label}: mean hours {avg(group,'hours')}, stress {avg(group,'stress')}."
            text += ' These are observations only. None means missing.'
    return text


def deliver(db,today):
    end = today-DAY
    with db:
        for user, in db.execute('SELECT DISTINCT user_id FROM daily'):
            rows = records(db,user,end)
            if not rows or rows[-1]['day_key']!=str(end):
                continue
            latest = rows[-1]
            lines = [f'Good morning, {user}. Your report for {end}']
            for key in ['sleep','rhr','steps','recovery']:
                val = latest[key]
                base = avg([r for r in rows[:-1] if r['day_key']>=str(end-7*DAY)],key)
                line = LABEL[key]+': '+('missing' if val is None else str(val))
                if None not in (base,val):
                    line += f' ({val-base:+.1f} vs previous 7-day mean of {base})'
                    if base and abs(val-base)>=base*.15:
                        line += ' • changed by at least 15%'
                lines.append(line)
            lines.append(compare(rows,end,'rhr'))
            db.execute('INSERT OR REPLACE INTO messages VALUES(?,?,?)',(user,str(today),'\n'.join(lines)))
