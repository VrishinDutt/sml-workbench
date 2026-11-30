"""Reproducible development study of the Norwegian dairy electric boiler meter."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/jan_mar.csv'
DIGEST = '800eb39ee080dcb43d30f33eabc517fa1962334bb1564a5c9d3f68f18bad4cde'
LAGS = [1, 2, 3, 6, 12, 24]
CAL = ['hour_sin', 'hour_cos', 'weekend']
FOLDS = [('Feb 1–7','2024-02-01','2024-02-08'), ('Feb 8–14','2024-02-08','2024-02-15'),
         ('Feb 15–21','2024-02-15','2024-02-22'), ('Feb 22–29','2024-02-22','2024-03-01'),
         ('March','2024-03-01','2024-04-01')]

def load_data():
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Development data checksum mismatch')
    frame = pd.read_csv(DATA, parse_dates=['timestamp']).set_index('timestamp')
    y = frame.iloc[:,0].rename('actual')
    if not y.index.is_monotonic_increasing or y.index.has_duplicates or y.isna().any():
        raise ValueError('Input chronology or missing reading')
    if y.index.min() < pd.Timestamp('2024-01-01') or y.index.max() >= pd.Timestamp('2024-04-01'):
        raise ValueError('Outside development period')
    return y

def feature_frame(y):
    y = y.asfreq('h')
    df = y.to_frame()
    for lag in LAGS:
        df[f'lag{lag}'] = y.shift(lag)
    df['hour_sin'] = np.sin(2*np.pi*df.index.hour/24)
    df['hour_cos'] = np.cos(2*np.pi*df.index.hour/24)
    df['weekend'] = (df.index.dayofweek >= 5).astype(float)
    return df.loc[y.rolling(25, min_periods=25).count().eq(25)]

def predictors(train, calendar):
    # Always retain persistence and daily reference, then choose two intermediate lags.
    candidates = ['lag2','lag3','lag6','lag12']
    ranked = train[candidates].corrwith(train.actual).abs().sort_values(ascending=False,kind='stable')
    return ['lag1','lag24',*ranked.index[:2],*(CAL if calendar else [])]

def ridge_fit(train, columns, strength):
    return make_pipeline(StandardScaler(), Ridge(alpha=strength)).fit(train[columns],train.actual)

def choose_alpha(train, calendar):
    cut = train.index.max().normalize() + pd.Timedelta(days=1) - pd.Timedelta(days=7)
    early, late = train.loc[train.index < cut], train.loc[train.index >= cut]
    cols = predictors(early,calendar)
    return min([0.1,10,100],key=lambda a: mean_absolute_error(late.actual,ridge_fit(early,cols,a).predict(late[cols])))

def compute_metrics(actual,pred):
    return dict(mae=float(mean_absolute_error(actual,pred)),rmse=float(np.sqrt(mean_squared_error(actual,pred))),
                r2=float(r2_score(actual,pred)))

def diagnose(x, actual, pred):
    resid = actual - pred
    design = np.column_stack([np.ones(len(x)),x])
    rank = int(np.linalg.matrix_rank(design))
    vif = {}
    for col in x:
        other = x.drop(columns=col)
        r2 = LinearRegression().fit(other,x[col]).score(other,x[col])
        vif[col] = float(1/(1-r2))
    bins = pd.qcut(pred, 8, duplicates='drop')
    g = pd.DataFrame({'p':pred,'e':resid}).groupby(bins,observed=True)
    residual_bins = [dict(fitted=float(v.p.mean()),bias=float(v.e.mean()),sd=float(v.e.std()),n=len(v)) for _,v in g]
    ac = pd.concat([resid,resid.shift(freq='h')],axis=1).dropna()
    return dict(rank=rank,columns=design.shape[1],vif=vif,skew=float(stats.skew(resid)),
                excessKurtosis=float(stats.kurtosis(resid)),lag1ResidualCorrelation=float(ac.iloc[:,0].corr(ac.iloc[:,1])),
                bins=residual_bins)

def run(mode, dest):
    dest.mkdir(parents=True,exist_ok=True)
    y = load_data()
    df = feature_frame(y)
    scores, preds, coeff, configs = [], [], [], []
    diagnostic = {}
    for fold,start,end in FOLDS:
        tr, va = df.loc[df.index < start], df.loc[(df.index >= start) & (df.index < end)]
        def save(name,p):
            scores.append(dict(fold=fold,model=name,n=len(va),train_n=len(tr),**compute_metrics(va.actual,p)))
            preds.append(pd.DataFrame(dict(timestamp=va.index,fold=fold,model=name,actual=va.actual.values,predicted=p)))
        save('Persistence',va.lag1.values)
        simple = LinearRegression().fit(tr[['lag1']],tr.actual)
        save('Simple OLS',simple.predict(va[['lag1']]))
        coeff.append(dict(fold=fold,model='Simple OLS',term='lag1',value=simple.coef_[0]))
        coeff.append(dict(fold=fold,model='Simple OLS',term='intercept',value=simple.intercept_))
        for cal in ([False,True] if mode=='compare' else [False]):
            label = 'calendar' if cal else 'history'
            cols = predictors(tr,cal)
            strength = choose_alpha(tr,cal)
            ols = LinearRegression().fit(tr[cols],tr.actual)
            ridge = ridge_fit(tr,cols,strength)
            tree = DecisionTreeRegressor(max_depth=4,min_samples_leaf=16,random_state=7).fit(tr[cols],tr.actual)
            for kind,model in [('OLS',ols),('Ridge',ridge),('Tree',tree)]:
                save(f'{kind} / {label}',model.predict(va[cols]))
            for term,val in zip(['intercept']+cols,[ols.intercept_,*ols.coef_]):
                coeff.append(dict(fold=fold,model='OLS / '+label,term=term,value=val))
            configs.append(dict(fold=fold,group=label,features=','.join(cols),alpha=strength))
            if fold=='March' and not cal:
                fitted = ols.predict(tr[cols])
                diagnostic = diagnose(tr[cols],tr.actual,fitted)
                pd.DataFrame({'timestamp':tr.index,'fitted':fitted,'residual':tr.actual-fitted}).to_csv(dest/'training_residuals.csv',index=False)
    allpred = pd.concat(preds,ignore_index=True)
    march = [s for s in scores if s['fold']=='March']
    development = {name:compute_metrics(v.actual,v.predicted) for name,v in allpred[allpred.fold!='March'].groupby('model')}
    chosen = min(development,key=lambda m:development[m]['mae'])
    chosen_trace = allpred[(allpred.fold=='March') & (allpred.model==chosen)].head(48)
    summary = dict(schemaVersion=1,mode=mode,datasetSha256=DIGEST,units='kW',start='2024-01-01',endExclusive='2024-04-01',
        rawRows=len(y),eligibleRows=len(df),missingClockLabels=len(y.asfreq('h'))-len(y),selected=chosen,selection=development,
        march=march,diagnostics=diagnostic,trace=chosen_trace[['timestamp','actual','predicted']].assign(timestamp=lambda d:d.timestamp.astype(str)).to_dict('records'))
    allpred.to_csv(dest/'predictions.csv',index=False)
    pd.DataFrame(scores).to_csv(dest/'fold_scores.csv',index=False)
    pd.DataFrame(coeff).to_csv(dest/'coefficients.csv',index=False)
    pd.DataFrame(configs).to_csv(dest/'feature_selection.csv',index=False)
    df.corr().to_csv(dest/'correlations.csv')
    y.describe().to_csv(dest/'descriptive.csv')
    (dest/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['history','compare'],default='compare')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    run(args.mode,args.out)
