"""Build the AAT report and editable presentation from the saved experiment."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

HERE=Path(__file__).resolve().parent
R=HERE.parent
E=R/'evidence'
s=json.loads((E/'summary.json').read_text())
raw=pd.read_csv(R/'data/jan_mar.csv',index_col=0,parse_dates=True).iloc[:,0]
res=pd.read_csv(E/'training_residuals.csv')
metrics=pd.DataFrame(s['march'])
co=pd.read_csv(E/'coefficients.csv')
figdir=HERE/'figures';figdir.mkdir(exist_ok=True)
green='#355D49'; rust='#A45B3B'
plt.rcParams.update({'font.size':9,'axes.spines.right':False,'axes.spines.top':False,'axes.grid':True,'grid.alpha':.16})
def figsave(f,name):
    f.tight_layout();f.savefig(figdir/(name+'.png'),dpi=175,bbox_inches='tight');plt.close(f)
f,ax=plt.subplots(1,2,figsize=(9.2,2.5))
raw.resample('D').mean().plot(ax=ax[0],color=green);ax[0].set(xlabel='2024 listed date',ylabel='Daily mean of labels (kW)',title='The load varies across days')
ax[1].hist(raw,bins=27,color=green);ax[1].set(xlabel='Demand (kW)',ylabel='Hourly labels',title='Low readings dominate');figsave(f,'input')
f,ax=plt.subplots(1,3,figsize=(9.2,2.6))
ax[0].scatter(res.fitted,res.residual,s=3,color=green,alpha=.24)
b=s['diagnostics']['bins'];ax[0].plot([x['fitted'] for x in b],[x['bias'] for x in b],color=rust)
ax[0].axhline(0,color='black',lw=.6);ax[0].set(xlabel='Fitted (kW)',ylabel='Residual (kW)',title='Binned mean in rust')
(osm,osr),(slope,inter,_)=stats.probplot(res.residual);ax[1].plot(osm,osr,'.',ms=2,color=green);ax[1].plot(osm,slope*osm+inter,color=rust,lw=1);ax[1].set(xlabel='Normal quantile',ylabel='Residual (kW)',title='Heavy upper tail')
lags=range(1,25); ax[2].bar(lags,[res.residual.autocorr(l) for l in lags],color=green);ax[2].set(xlabel='Lag (hours)',ylabel='Correlation',title='Residual dependence');figsave(f,'diagnostics')
f,ax=plt.subplots(figsize=(9.2,2.5))
t=pd.DataFrame(s['trace']);ax.plot(pd.to_datetime(t.timestamp),t.actual,label='Observed',color=green);ax.plot(pd.to_datetime(t.timestamp),t.predicted,label='Calendar tree',color=rust,ls='--')
import matplotlib.dates as md
ax.xaxis.set_major_formatter(md.DateFormatter('%d %b %Hh'));ax.set(ylabel='Electric boiler demand (kW)',xlabel='First 48 eligible March labels');ax.legend(frameon=False);figsave(f,'trace')
auditval=(metrics.loc[metrics.model=='Persistence','mae'].iloc[0]-metrics.loc[metrics.model==s['selected'],'mae'].iloc[0])
for name,file in [('G','EBGaramond-Regular.ttf'),('GB','EBGaramond-Semibold.ttf')]:pdfmetrics.registerFont(TTFont(name,HERE/'fonts'/file))
c=Canvas(str(HERE/'SML_AAT_Report.pdf'),pagesize=A4); W,H=A4
c.setTitle('Predicting electric boiler demand at a Norwegian dairy')
def page(n,kicker,title):
    global yy
    c.setFillColor(colors.HexColor('#fdfbf6'));c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(colors.HexColor(green));c.rect(43,H-43,W-86,3,fill=1,stroke=0)
    c.setFont('Helvetica',9);c.drawString(44,H-65,kicker.upper());c.setFont('GB',27);c.drawString(43,H-105,title)
    c.setFont('Helvetica',8.5);c.drawString(44,27,'BMSCE   /   STATISTICAL MODELING   /   24AM5PCSML');c.drawRightString(W-44,27,str(n));yy=H-125
def para(txt,size=13):
    global yy
    p=Paragraph(txt,ParagraphStyle('p',fontName='G',fontSize=size,leading=size*1.22,textColor=colors.HexColor('#273b31')))
    _,h=p.wrap(W-90,700);yy-=h;p.drawOn(c,45,yy);yy-=9
def sub(txt):
    global yy
    yy-=15;c.setFillColor(colors.HexColor(green));c.setFont('GB',16);c.drawString(44,yy,txt);yy-=10
def table(headers,rows,widths):
    global yy
    for i,row in enumerate([headers,*rows]):
        ht=21; yy-=ht
        if i==0 or i%2==0:
            c.setFillColor(colors.HexColor('#e1e9dd' if i==0 else '#f0f1e8'));c.rect(44,yy,sum(widths),ht,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#273b31'));c.setFont('GB' if i==0 else 'G',11.8)
        pos=49
        for val,w in zip(row,widths): c.drawString(pos,yy+6,str(val));pos+=w
    yy-=10
def fig(name):
    global yy
    from PIL import Image
    p=figdir/(name+'.png');wi,hi=Image.open(p).size;h=hi*(W-88)/wi;yy-=h;c.drawImage(str(p),44,yy,W-88,h);yy-=11
def end():
    assert yy>36,yy
    c.showPage()
page(1,'Department of Machine Learning   /   Semester V   /   2026–27','Predicting electric boiler demand')
para('B.M.S. College of Engineering, Bengaluru',17)
para('Statistical Modeling Alternative Assessment Tool',16)
para('Comparative Analysis of Statistical and Machine Learning Models for Predictive Analytics')
sub('Dataset and objective')
para('One Norwegian dairy, one electric boiler meter, January–March 2024. Estimate the next hourly label from prior demand and calendar information.')
sub('Primary SDG')
para('SDG 9 · Industry, Innovation and Infrastructure. The study tests a reproducible method for reviewing industrial energy demand.')
sub('Student and valuation details')
para('Semester V   ·   Section __________   ·   Student name, USN and signature')
for i in range(1,5):para(f'{i}.  ________________________________________________',12)
para('Faculty in charge _____________________    Score __________',12)
para('Comments ___________________________    Signature / date __________',12)
sub('Index')
para('2   Data and exploratory analysis   ·   3   Model development and validation<br/>4   Assumptions and coefficients   ·   5   Comparative results<br/>6   Application, SDG and audit',12)
end()
page(2,'Phase 1   /   Dataset and exploration','The meter records power in kW')
para('Köster, Bengsch and Widell published the replication data for a Norwegian dairy using integrated CO₂ refrigeration. We used the electric boiler consumption channel from Zenodo release v2. The thermal-load file describes a different quantity.')
table(['Source field or derived feature','Meaning at prediction time'],[
('timestamp','Listed hourly timestamp, with no offset in the CSV'),('El. Boiler consumption [kW]','Target reading at label t'),('Demand lags','Readings at exact earlier clock labels'),('Calendar','Sine/cosine of listed hour and weekend indicator')],[198,306])
fig('input')
para('Across 2,183 readings, mean demand was 97.74 kW and median demand was 51.00 kW. The central half ranged from 30 to 152 kW. Observed values ranged from 0 to 473.5 kW.')
para('The source skips 02:00 on 31 March in its listed clock. Reindexing to hourly labels keeps that gap visible. Requiring the target and 24 consecutive prior readings removes 24 start-up labels and 21 observed labels after the gap. This leaves 2,138 eligible targets.')
para('On eligible January–March rows, demand correlation was 0.704 with the previous hour, 0.524 with lag 2 and 0.468 with lag 24. These descriptive correlations summarize the period. Feature selection was rerun using only the relevant training rows.')
end()
page(3,'Phase 1   /   Development and estimator validation','Learn from earlier labels')
para('The issue-time assumption is that the last completed hourly meter label can be read before predicting the next one. The source does not establish meter publication latency. Actual site use requires a timing check.')
table(['Scoring window','Training scope','Training n','Scored n'],
[[r.fold,'All earlier eligible labels',r.train_n,r.n] for r in pd.read_csv(E/'fold_scores.csv').query("model=='Persistence'").itertuples()],[115,198,86,96])
sub('Regression and estimator stability')
para('Persistence copies the prior reading. Simple OLS learns an intercept and slope for the prior hour. Multiple OLS adds the prior day and two further lags with the largest absolute training correlation among 2, 3, 6 and 12 hours. Every fold selected 2 and 3. The calendar version also includes two hourly harmonic terms (sine and cosine of the daily cycle) and a weekend flag.')
para('The four expanding February fits give a descriptive stability check. In history OLS the lag-one slope ranged from 0.569 to 0.586 and the lag-24 slope from 0.212 to 0.230. The folds share training observations, so these ranges describe sensitivity to refitting.')
sub('Selection rule')
para('Pool the 696 February predictions per model and minimize MAE. Refit using all 1,416 eligible labels before March. Score the chosen model and fixed comparators on the same March timestamps. March had already been explored in the mini project.')
sub('Regularization and nonlinear model')
para('Ridge standardizes training features and penalizes squared slopes. Select alpha from 0.1, 10 and 100 on the last seven training days, repeating feature selection on the earlier inner training window. The regression tree uses squared error, maximum depth four and at least 16 observations per leaf. These bounds were fixed for this study.')
end()
page(4,'Phase 1   /   Interpretation and diagnostics','What the regression captures')
para('The January–February simple fit gives predicted kW = 29.729 + 0.703 × previous-hour kW. At a previous-hour reading of 100 kW, it predicts about 100.0 kW. At zero, it still predicts 29.7 kW. This shrinkage toward the centre helps explain why MAE and RMSE can rank it differently.')
para('The history-only multiple fit gives predicted kW = 11.749 + 0.579 × lag 1 + 0.033 × lag 2 + 0.038 × lag 3 + 0.236 × lag 24. Holding other lags fixed, 10 kW higher prior-hour demand corresponds to 5.79 kW higher predicted demand.')
fig('diagnostics')
para('January–February training residuals, calculated as observed minus fitted demand. Each rust point on the left curve represents an equal-count fitted-value bin.')
table(['Assumption','Observed diagnostic and implication'],[
('Linearity','Bin mean errors span −13.2 to +22.3 kW. Mean fit varies by level.'),
('Constant variance','Bin residual SD spans 19.4–77.8 kW. Spread changes across loads.'),
('Normality','Skew 2.38, excess kurtosis 10.81. Large positive errors dominate.'),
('Independence','Residual correlations at lags 1 and 24 are 0.044 and 0.110.'),
('Multicollinearity','Design rank 5/5 including intercept. VIF spans 1.13–2.83.')],[107,398])
para('Use the coefficients as conditional predictive associations. Heavy tails, changing variance and serial structure limit conventional independent-error uncertainty estimates. Fold-level stability and forward prediction errors give directly inspectable evidence.')
end()
page(5,'Phase 2   /   Comparative evaluation','Calendar helped in February')
para('Five method families produce eight configurations. The OLS, Ridge and tree pairs use identical predictors within each information set. All metrics compare common target timestamps. MAE measures typical absolute error. RMSE gives large errors greater weight. R² compares squared error against the observed evaluation-period mean.')
table(['Method','Feb MAE','March MAE','March RMSE','March R²'],[[r.model,f'{s["selection"][r.model]["mae"]:.2f}',f'{r.mae:.2f}',f'{r.rmse:.2f}',f'{r.r2:.3f}'] for r in metrics.itertuples()],[148,75,89,99,85])
para('MAE and RMSE are in kW. February uses 696 labels across four folds. March uses 722 labels with a fixed January–February fit.')
fig('trace')
para(f'The February rule selects the calendar tree (33.22 kW MAE). In March its MAE is 36.15 kW, {auditval:.2f} kW below persistence. The history tree scores 35.77 kW in March. The calendar gain therefore depends on the period. The historical MPW pilot reported 32.724 kW for its richer C0 ridge specification. This AAT compares a different feature contract and offers no basis to replace that baseline.')
end()
page(6,'Application   /   SDG   /   Reproduction','Review a prediction and its evidence')
para('An analyst can launch a comparison, inspect observed and predicted demand, and recover the saved configuration and results. A large positive residual identifies an hour for investigation. Production schedules, cleaning cycles and independently verified incident records would be needed to explain its cause.')
sub('What the engineering work contributes')
para('React and TypeScript provide the experiment and results screens. Spring Boot checks the requested data period and mode, assigns a durable run lifecycle, and invokes the Python engine. PostgreSQL records the run identity, state and result. The user can reopen a completed run after an application restart.')
sub('SDG contribution')
para('SDG 9 is the primary alignment. Reproducible meter analysis supports work on industrial infrastructure. SDG 12 is relevant to potential resource-use review. Demonstrating energy savings or emissions reductions would require a measured intervention and a defensible comparison baseline.')
sub('Independent audit')
para('Run <font name="Courier">python3 tests/audit.py</font> from the extracted project. The checker reads the original January–March extract, reconstructs the eligible clock labels, checks every stored prediction target, recomputes MAE, RMSE and R², and selects the model again from February errors. The web acceptance script exercises the same workflow through HTTP and Chromium.')
para('For the mini project, carry forward the development-only residual diagnostics, the linear and tree comparators, and the reusable audit. For Schlanke KI, the run contract and provenance checks are candidates for later reuse. Operational deployment and fault validation would require site-specific evidence.')
sub('Sources and scope')
para('Köster, L., Bengsch, J., and Widell, K. N. Replication Data for Improving thermal energy efficiency in a Norwegian dairy, v2. DOI 10.5281/zenodo.22877098, CC BY 4.0. Associated paper DOI 10.1016/j.ijrefrig.2025.10.001. Department of Machine Learning, BMSCE, Statistical Modeling AAT, 24AM5PCSML. Prior pilot figure from the 23 November MPW Review 1 submission README.')
end();c.save()
deck=Presentation();deck.slide_width=Inches(13.333);deck.slide_height=Inches(7.5)
def block(sl,x,y,w,h,txt,sz,color='294535',bold=False,face='EB Garamond'):
    el=sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf=el.text_frame;tf.word_wrap=True
    p=tf.paragraphs[0];p.text=txt;p.font.name=face;p.font.size=Pt(sz);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color)
def slide(section,title):
    sl=deck.slides.add_slide(deck.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=RGBColor.from_string('FAF8F1')
    block(sl,.6,.34,12,.3,section.upper(),13,'526954',face='Aptos');block(sl,.6,.77,12.2,.85,title,37,bold=True)
    block(sl,.6,7.04,12,.32,'BMSCE     /     Statistical Modeling     /     Electric boiler demand',12,'526954',face='Aptos');return sl
def picture(sl,key,y,w=11.9):
    sl.shapes.add_picture(str(figdir/(key+'.png')),Inches(.68), Inches(y),width=Inches(w))
def line(sl,y,txt):block(sl,.68,y,12,.86,txt,23)
sl=slide('Research question','Predicting the next boiler reading')
line(sl,1.85,'One Norwegian dairy. One electric boiler. Power in kW.')
line(sl,3,'Compare five methods under the same hourly forecasting conditions. Select by February mean absolute error.')
line(sl,4.7,'A Java application runs the comparison and preserves the evidence for review.')
sl=slide('Phase 1  /  Data','2,183 readings yield 2,138 eligible targets')
picture(sl,'input',1.7)
line(sl,5.35,'A 24-hour lookback and one missing clock label determine eligibility. Every model receives the same scoring hours.')
sl=slide('Phase 1  /  Design','The calendar moves forward at every fit')
line(sl,1.65,'January supplies the first training window. Four February folds expand it and yield 696 selection predictions per model.')
line(sl,3.15,'Fit again on 1,416 January–February targets. March contributes 722 previously explored assessment hours.')
line(sl,4.75,'Compare persistence, simple OLS, multiple OLS, Ridge and a shallow tree. Repeat the last three with calendar inputs.')
sl=slide('Phase 1  /  Regression','What the linear model misses')
picture(sl,'diagnostics',1.8)
line(sl,5.35,'A 10 kW higher previous-hour reading corresponds to +5.79 kW fitted demand in history OLS, conditional on the other lags.')
sl=slide('Phase 2  /  Matched models','The calendar tree wins February selection')
tab=sl.shapes.add_table(9,4, Inches(.75), Inches(1.7),Inches(11.8), Inches(4.7)).table
for j,w in enumerate([4.45,2.4,2.4,2.55]): tab.columns[j].width=Inches(w)
values=[['Method','Feb MAE · kW','Mar MAE · kW','Mar RMSE · kW']]+[[r.model,f'{s["selection"][r.model]["mae"]:.2f}',f'{r.mae:.2f}',f'{r.rmse:.2f}'] for r in metrics.itertuples()]
for i,row in enumerate(values):
    for j,v in enumerate(row):
        cell=tab.cell(i,j);cell.text=v;cell.fill.solid();cell.fill.fore_color.rgb=RGBColor.from_string('3C5F49' if i==0 else ('EEF0E8' if i%2==0 else 'FAF8F1'));p=cell.text_frame.paragraphs[0];p.font.name='Aptos';p.font.size=Pt(17);p.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else '24372D')
sl=slide('Interpretation','March favours the history-only tree by 0.39 kW')
picture(sl,'trace',1.65);line(sl,5.35,'The calendar tree still beats persistence by 1.94 kW MAE. The historical MPW ridge used a different feature set and remains a stronger reference.')
sl=slide('Engineering  /  Demonstration','Follow one run from screen to stored evidence')
line(sl,1.7,'Select a comparison in React. Spring Boot checks the period and creates a run record in PostgreSQL.')
line(sl,3.15,'The Python worker fits and scores the models. Reopen the run to inspect March errors and the observed-versus-predicted trace.')
line(sl,4.8,'Audit one result by replaying the metrics from hourly CSV rows. Verify that a request extending into April is rejected.')
sl=slide('Industrial relevance','Review unexpected demand')
line(sl,1.75,'SDG 9 connects to industrial monitoring infrastructure. SDG 12 connects to potential resource-use review.')
line(sl,3.25,'Carry the diagnostic plots, reproducible baselines and time-bound experiment contract into the mini project.')
line(sl,4.75,'Site validation would require meter availability times, operating schedules and independent investigation of deviations.')
deck.save(HERE/'SML_AAT_Presentation.pptx')
