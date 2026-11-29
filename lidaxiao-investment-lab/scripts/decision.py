#!/usr/bin/env python3
"""Transparent arithmetic and append-only decision journals; no market data or orders."""
import argparse, datetime as dt, json, math, pathlib, sys, uuid

def finite(name,v,minimum=None,maximum=None):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError(f'{name} must be a finite number')
    if minimum is not None and v<minimum:raise ValueError(f'{name} must be >= {minimum}')
    if maximum is not None and v>maximum:raise ValueError(f'{name} must be <= {maximum}')
    return float(v)

def scenario(d):
    equity=finite('equity',d['equity'],0)
    if equity==0:raise ValueError('equity must be > 0')
    debt=finite('debt',d.get('debt',0),0);cash=finite('cash',d.get('cash',0),0)
    if cash>equity+debt:raise ValueError('cash exceeds equity + debt')
    months=finite('months',d.get('months',12),0);rate=finite('annual_borrow_rate',d.get('annual_borrow_rate',0),0)
    fee=finite('fee_rate_each_side',d.get('fee_rate_each_side',0),0,1)
    invested=equity+debt-cash;interest=debt*rate*months/12;rows=[]
    shocks=d.get('shocks',[-.1,-.2,-.3,-.5])
    if not isinstance(shocks,list) or not shocks:raise ValueError('shocks must be a nonempty list')
    for shock in shocks:
        shock=finite('shock',shock,-1)
        value=invested*(1+shock);cost=invested*fee+value*fee
        ending=cash+value-debt-interest-cost;ret=(ending-equity)/equity
        rows.append({'asset_return':shock,'ending_equity':round(ending,2),'equity_return':round(ret,6),'loss':round(equity-ending,2),'recovery_needed':round(equity/ending-1,6) if 0<ending<equity else (0 if ending>=equity else None),'negative_or_zero_equity':ending<=0})
    return {'assumptions':{'input':d,'invested_assets':invested,'gross_exposure_to_equity':invested/equity,'simple_interest':interest,'cash_return':0,'fees':'purchase + sale, paid from final equity; rates expressed as decimals','excluded':['margin rules and forced liquidation','tax','slippage','dividends','currency changes']},'scenarios':rows,'interpretation':'情景是指定假设的算术结果，不是价格预测或爆仓线。亏损后回本率以剩余净资产为分母。'}

def costs(d):
    capital=finite('capital',d['capital'],0);rate=finite('cost_rate_each_side',d['cost_rate_each_side'],0,1)
    turnover=finite('annual_one_way_turnover',d['annual_one_way_turnover'],0)
    return {'annual_cost':round(capital*turnover*2*rate,2),'fraction_of_capital':2*turnover*rate,'definition':'单边换手倍数1 = 累计买入本金一次且卖出本金一次；假设本金固定；费用率须自行合并适用的税费及滑点；不计复利。','input':d}

def journal_add(path,data):
    for key in ['thesis','counterevidence','invalidate_if','review_date']:
        if not isinstance(data.get(key),str) or not data[key].strip():raise ValueError(f'missing nonempty {key}')
    dt.date.fromisoformat(data['review_date'])
    records=journal_read(path)
    ident=data.get('decision_id') or str(uuid.uuid4())
    if not isinstance(ident,str) or not ident.strip():raise ValueError('invalid decision_id')
    if any(r.get('decision_id')==ident for r in records):raise ValueError('duplicate decision_id')
    row={'kind':'decision','decision_id':ident,'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'data':data}
    append(path,row);return row

def journal_read(path):
    p=pathlib.Path(path)
    return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()] if p.exists() else []

def append(path,row):
    p=pathlib.Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='cmd',required=True)
    for name in ['scenario','costs']:
        x=sp.add_parser(name);x.add_argument('--input',required=True)
    x=sp.add_parser('journal-add');x.add_argument('--journal',required=True);x.add_argument('--input',required=True)
    x=sp.add_parser('journal-review');x.add_argument('--journal',required=True);x.add_argument('--id',required=True);x.add_argument('--input',required=True)
    x=sp.add_parser('journal-list');x.add_argument('--journal',required=True);x.add_argument('--due',help='YYYY-MM-DD; unresolved decisions due on or before this date')
    a=p.parse_args()
    try:
        d=json.loads(pathlib.Path(a.input).read_text(encoding='utf8')) if hasattr(a,'input') else None
        if a.cmd=='scenario':r=scenario(d)
        elif a.cmd=='costs':r=costs(d)
        elif a.cmd=='journal-add':r=journal_add(a.journal,d)
        elif a.cmd=='journal-review':
            records=journal_read(a.journal)
            if not any(x['kind']=='decision' and x['decision_id']==a.id for x in records):raise ValueError('unknown decision id')
            for key in ['outcome','process_error','next_action']:
                if not isinstance(d.get(key),str) or not d[key].strip():raise ValueError(f'missing {key}')
            r={'kind':'review','decision_id':a.id,'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),'data':d};append(a.journal,r)
        else:
            r=journal_read(a.journal)
            if a.due:
                date=dt.date.fromisoformat(a.due);reviewed={x['decision_id'] for x in r if x['kind']=='review'}
                r=[x for x in r if x['kind']=='decision' and x['decision_id'] not in reviewed and dt.date.fromisoformat(x['data']['review_date'])<=date]
        print(json.dumps(r,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
