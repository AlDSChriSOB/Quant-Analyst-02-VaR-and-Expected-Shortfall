"""Market-risk desk monitor. Reproduce frozen, next-observation risk forecasts."""
import argparse,math,statistics
from datetime import date
from pathlib import Path
from common import TREASURY,TREASURY_PAGE,market,rows,write,dump,provenance,number,yields,chart,dashboard
HERE=Path(__file__).resolve().parent
FACTORS=['2 Yr','5 Yr','10 Yr']
DV01=[320,540,-280]
WINDOW=500
ALPHA=.99

def losses(r):
    prior=None
    for a in r:
        d=date.fromisoformat(a['date'])
        y=[number(a[k]) for k in FACTORS]
        if prior:
            d0,y0=prior
            if not 0 < (d-d0).days <= 7:raise ValueError('Duplicate, unordered or long source gap')
            yield d.isoformat(),sum(v*100*(x-p) for v,x,p in zip(DV01,y,y0))
        prior=(d,y)

def empirical(s,alpha=ALPHA):
    v=sorted(s);n=len(v)
    if not n or not 0<alpha<1:raise ValueError('Invalid tail specification')
    k=math.ceil(n*alpha); target=n * (1-alpha)
    if abs(target-round(target))<1e-10:target=round(target)
    m=math.floor(target);f=target-m
    es=(sum(v[-m:] if m else [])+(f*v[n-m-1] if f else 0))/target
    return v[k-1],es

def gaussian(s,alpha=ALPHA):
    mu,sigma=statistics.mean(s),statistics.stdev(s)
    z=statistics.NormalDist().inv_cdf(alpha); phi=math.exp(-z*z/2)/math.sqrt(2*math.pi)
    return mu+z*sigma,mu+phi*sigma/(1-alpha)

def forecast(actual,window=WINDOW):
    if len(actual)<=window:raise ValueError('Insufficient history')
    out=[]
    for t in range(window,len(actual)):
        window_values=[a[1] for a in actual[t-window:t]]
        v,e=empirical(window_values);vg,eg=gaussian(window_values)
        d,x=actual[t]
        out.append(dict(date=d,loss_usd=round(x,4),historical_VaR=round(v,4),historical_ES=round(e,4),
                        gaussian_VaR=round(vg,4),gaussian_ES=round(eg,4),historical_breach=int(x>v+1e-7),gaussian_breach=int(x>vg)))
    return out

def diagnostics(rr,key):
    p=1-ALPHA;n=len(rr);hits=sum(r[key+'_breach'] for r in rr);phat=hits/n
    ll=lambda q:(hits*math.log(q) if hits else 0)+((n-hits)*math.log1p(-q) if n!=hits else 0)
    kupiec=2*(ll(phat)-ll(p))
    losses=[(ALPHA-int(r['loss_usd']<r[key+'_VaR']))*(r['loss_usd']-r[key+'_VaR']) for r in rr]
    return {'forecasts':n,'breaches':hits,'observed_breach_rate':round(phat,6),'nominal_breach_rate':round(p,6),
            'mean_quantile_loss_usd':round(statistics.mean(losses),4),'kupiec_lr':round(kupiec,6),'kupiec_chi2_p':math.erfc(math.sqrt(max(0,kupiec)/2))}

def build():
    r=list(rows((HERE/'source.csv').read_bytes()));actual=list(losses(r))
    scored=forecast(actual); training=[a[1] for a in actual[-WINDOW:]];v,e=empirical(training);vg,eg=gaussian(training)
    stat={'observations':len(r),'position_type':'fictional constant signed dollar DV01 vector','signed_usd_dv01_by_tenor':dict(zip(FACTORS,DV01)),'window':WINDOW,'confidence':ALPHA,'first_scored_date':scored[0]['date'],'last_scored_date':scored[-1]['date'],
          'next_observation_after':actual[-1][0],'historical_next_var_es_usd':[round(v,2),round(e,2)],'gaussian_next_var_es_usd':[round(vg,2),round(eg,2)],
          'historical_backtest':diagnostics(scored,'historical'),'gaussian_backtest':diagnostics(scored,'gaussian')}
    write(HERE/'backtest.csv',scored);dump(HERE/'results.json',stat)
    h=stat['historical_backtest'];g=stat['gaussian_backtest']; latest=list(reversed(scored[-90:]))
    dashboard(HERE/'index.html','One-day VaR & Expected Shortfall','Signed rates risk on a fictional USD book, using historical changes in official U.S. Treasury par yields. Historical replay, not live.',
              [('Historical next-observation VaR',f'${v:,.0f}'),('Historical next-observation ES',f'${e:,.0f}'),('Out-of-sample breaches',f"{h['breaches']} / {h['forecasts']}")],
              [('date','Observation'),('loss_usd','Modelled loss USD'),('historical_VaR','Historical VaR'),('historical_ES','Historical ES'),('gaussian_VaR','Gaussian VaR'),('historical_breach','Historical breach')],latest,
              ['Benchmark: trailing Gaussian approximation. Both models use identical prior 500 observed-market changes; no scored observation enters its own risk estimate.',
               f"Gaussian breaches {g['breaches']} vs historical {h['breaches']}; mean quantile loss USD {g['mean_quantile_loss_usd']:.2f} vs {h['mean_quantile_loss_usd']:.2f}. Lower quantile loss is better for VaR. Both unconditional coverage diagnostics are below the 5% p-value threshold, so neither model is adequate for a real desk limit.",
               'Next observation means next published Treasury observation, not next calendar day. Loss is linear DV01 repricing without carry, credit/liquidity, nonlinearities or holiday adjustments.',
               'The ES historical 1% tail has only five observations per window. Kupiec coverage is descriptive, not ES validation or an independence test. Do not use to set real limits.'],TREASURY_PAGE,'backtest.csv',
              chart('Last 90 scored Treasury observations, modelled loss and risk (USD)',[(k,[r[k] for r in scored[-90:]]) for k in ['loss_usd','historical_VaR','historical_ES']]))
    print(stat)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--refresh',action='store_true');a.add_argument('--source');x=a.parse_args()
    if x.refresh:
        b=market(x.source,TREASURY)
        write(HERE/'source.csv',yields(b,FACTORS,'2018-01-01','2024-12-31'))
        provenance(HERE/'provenance.json',TREASURY,b,'Select daily 2Y, 5Y and 10Y Treasury par yield percentages over 2018–2024; no imputation.')
    build()
