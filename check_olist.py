"""Run from the project root. Default is offline. Use --quick or --full for Gemini."""
import argparse
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
from datetime import datetime
import csv
import time

TOP = [('health_beauty','1233131.72'), ('watches_gifts','1166176.98'),
       ('bed_bath_table','1023434.76'), ('sports_leisure','954852.55'),
       ('computers_accessories','888724.61')]
# Expected answers from this project's historical PostgreSQL snapshot.
CASES = [
    ('What were total merchandise sales excluding freight in BRL?', '13221498.11'),
    ('How many orders were placed across all statuses?', '99441'),
    ('Which five product categories had the highest merchandise sales? Return category and sales in BRL, highest first.', TOP),
    ('How many distinct customers placed orders across all statuses?', '96096'),
    ('How many orders were delivered?', '96478'),
    ('How many orders were canceled?', '625'),
    ('How many individual items were sold in delivered orders?', '110197'),
    ('What were total freight charges for delivered items in BRL?', '2198275.64'),
    ('What was the cancellation rate as a percentage of all orders?', '0.63'),
    ('What was the average valid delivery time in days?', '12.50'),
    ('What percentage of deliveries with known on-time status arrived on time?', '93.23'),
    ('What was the average valid review score out of five?', '4.09'),
    ('What was average merchandise sales per delivered order in BRL?', '137.04'),
    ('How many orders had shipped status?', '1107'),
    ('How many delivered orders had a missing delivery date?', '8'),
    ('What were total merchandise sales in BRL for customers in SP?', '5067633.16'),
    ('How much merchandise did we sell in BRL for purchases in November 2017?', '987765.37'),
    ('How many delivered orders were purchased in November 2017?', '7289'),
    ('How much merchandise sales in BRL came from health_beauty?', '1233131.72'),
    ('How many orders had status invoiced?', '314'),
]

def same(value, expected):
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            return False
        if '.' in expected:
            number = number.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return number == Decimal(expected)
    except (InvalidOperation, ValueError):
        return False

def matches(rows, target):
    if isinstance(target, str):
        return len(rows)==1 and len(rows[0])==1 and same(rows[0][0], target)
    return len(rows)==len(target) and any(
        all(len(row)==2 and str(row[i])==name and same(row[1-i], amount)
            for row,(name,amount) in zip(rows,target)) for i in (0,1))

def offline():
    checks = [
        matches(TOP,TOP), matches([(v,k) for k,v in TOP],TOP),
        not matches(TOP[::-1], TOP), not matches(TOP[:4],TOP),
        matches([(4.089,)],'4.09'), not matches([(4.10,)],'4.09'),
        not matches([], '0'), not matches([(None,)],'0'),
        not matches([(1,2)],'1'), not matches([(1.001,)],'1'),
        not matches([(0.0063,)],'0.63'), matches([(99441,)],'99441')]
    if not all(checks):
        raise SystemExit('Comparison check failed')
    print(f'{len(checks)} offline comparison checks passed. No database or Gemini calls.')

def live(cases):
    try:
        from src.database import execute_query
        from src.ai_agent import generate_sql
        baseline = execute_query('SELECT total_orders FROM semantic.business_kpis')
        if not matches(list(baseline.itertuples(index=False,name=None)), '99441'):
            raise SystemExit('Order count differs from 99,441. Check the warehouse snapshot before testing.')
    except Exception as exc:
        raise SystemExit(f'Setup failed ({type(exc).__name__}). Check project folder, venv, .env and PostgreSQL.') from None
    path = Path(__file__).with_name('olist_check_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.csv')
    passed = attempted = 0
    with path.open('x',encoding='utf-8-sig',newline='') as file:
        out = csv.writer(file)
        out.writerow(['question','status','expected','observed','seconds'])
        for question, target in cases:
            attempted += 1
            start=time.monotonic()
            observed=''
            stage='agent'
            stop=False
            try:
                result=generate_sql(question+' Use all historical dates unless specified. Return only the requested columns and raw numeric values.')
                sql=result.get('sql')
                if not sql:
                    status='NO SQL'
                else:
                    stage='query'
                    frame=execute_query(sql)
                    rows=list(frame.itertuples(index=False,name=None))
                    status='PASS' if matches(rows,target) else 'CHECK'
                    observed=repr(rows[:5])[:450] if len(rows)<=5 and len(frame.columns)<=2 else str(frame.shape)+' shape'
            except Exception as exc:
                status=stage+' error: '+type(exc).__name__
                if any(x in str(exc).lower() for x in ('429','resource_exhausted','api_key_invalid','unauthenticated','403')):
                    status+=' (check quota or access)'
                    stop=True
            passed+=status=='PASS'
            print(f'{attempted}/{len(cases)} {status} | {question}',flush=True)
            out.writerow([question,status,str(target),observed,round(time.monotonic()-start,2)])
            file.flush()
            if stop:
                break
            if attempted<len(cases):
                time.sleep(2)
    print(f'{passed}/{attempted} attempted answers matched. {len(cases)-attempted} skipped. Report: {path}')
    return int(passed!=len(cases))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--quick',action='store_true',help='Run three live questions')
    group.add_argument('--full',action='store_true',help='Run all 20 live questions including the first three')
    args=parser.parse_args()
    offline()
    if args.quick or args.full:
        raise SystemExit(live(CASES[:3] if args.quick else CASES))
