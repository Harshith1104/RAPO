"""Standalone labeled research figures from the generated analysis only."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'outputs/btp_hmm_markowitz_contribution/v1'
os.environ.setdefault('MPLCONFIGDIR',str(OUT/'scratch/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import json,hashlib

def main():
 data=json.loads((OUT/'analysis_payload.json').read_text());summary=data['summary']
 df=pd.DataFrame([r for r in data['per_date'] if r['status']=='VALID_ARCHIVED_COMPUTATIONAL_PAIR']);stocks=pd.DataFrame(data['stock_differences'])
 n=len(df);period=f"{summary['date_range'][0]} to {summary['date_range'][1]}"
 caption=f"{n}/33 archived computational pairs | {period}\nHistorical exploratory; dates potentially dependent. No independently verified risk reduction or alpha."
 folder=OUT/'charts';folder.mkdir(exist_ok=True);manifest=[]
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2,'svg.hashsalt':'RAMA_HMM_CONTRIBUTION_V1'})
 def finish(fig,name,title,extra=''):
  fig.suptitle(title,fontweight='bold',fontsize=14)
  fig.text(.5,.015,caption+('\n'+extra if extra else ''),ha='center',fontsize=8,color='#475569')
  fig.tight_layout(rect=[0,.12,1,.93])
  for suffix in ['png','svg']:
   path=folder/(name+'.'+suffix);fig.savefig(path,dpi=170,metadata={'Date':None} if suffix=='svg' else {})
   manifest.append(dict(file=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),caption=caption,additional_caption=extra))
  plt.close(fig)
 def dates(ax):ax.set_xticks(np.arange(n),df.date,rotation=90,fontsize=7);ax.set_xlim(-.5,n-.5)
 x=np.arange(n)
 fig,ax=plt.subplots(figsize=(14,5.5));ax.plot(x,df.l1_weight_distance*50,'o-',color='#0f766e',markersize=4)
 ax.set_ylabel('Hypothetical one-way reallocation (% of total capital)');dates(ax)
 ax.axhline(df.l1_weight_distance.mean()*50,color='#64748b',ls='--',label=f"Mean {df.l1_weight_distance.mean()*50:.2f}%");ax.legend()
 finish(fig,'allocation_distance','S2 versus S3: allocation changes on every archived date','One-half stock L1 distance; cash difference is zero. Not executed turnover.')
 fig,ax=plt.subplots(figsize=(14,5.5));ax.plot(x,df.plain_risk_delta_bp,'o-',color='#c2410c',label='Both portfolios under conventional covariance')
 ax.plot(x,df.hmm_risk_delta_bp,'s-',color='#6d28d9',label='Both portfolios under HMM covariance');ax.axhline(0,color='#334155',lw=.8)
 ax.set_ylabel('Daily volatility difference S3 − S2 (basis points)');dates(ax);ax.legend(fontsize=9)
 finish(fig,'common_risk_difference','Common-model risk comparisons: the risk model changes the conclusion','Each series uses ONE common covariance for both portfolios; not own-model risk subtraction.')
 fig,ax=plt.subplots(figsize=(8,6));im=ax.scatter(df.filtered_higher_probability,df.l1_weight_distance*50,c=df.filtered_normalized_entropy,cmap='viridis',s=55,edgecolor='white',linewidth=.5)
 ax.set_xlabel('Filtered higher-training-variance probability');ax.set_ylabel('Hypothetical one-way reallocation (% capital)');fig.colorbar(im,ax=ax,label='Normalized filtered entropy')
 finish(fig,'state_probability_vs_distance','HMM state confidence and allocation distance','Descriptive association only; filtered probabilities are not realized classification accuracy.')
 selected=summary['largest_three'][0]['date'];q=stocks[stocks.date.eq(selected)].copy();q['absolute']=q.delta_percentage_points.abs();q=q.sort_values(['absolute','symbol'],ascending=[False,True])
 fig,ax=plt.subplots(figsize=(9,12));y=np.arange(len(q));ax.barh(y-.18,q.weight_s2*100,.35,label='S2 conventional',color='#334155');ax.barh(y+.18,q.weight_s3*100,.35,label='S3 HMM',color='#0f766e');ax.invert_yaxis();ax.set_yticks(y,q.symbol,fontsize=8);ax.set_xlabel('Stock weight (% of total capital)');ax.legend()
 finish(fig,'one_date_weights',f'{selected}: side-by-side saved portfolio weights',f'Selected transparently as the largest L1 change among all33 dates. Both cash weights are10%.')
 fig,ax=plt.subplots(figsize=(14,5.5));ax.plot(x,df.effective_holdings2,'o-',label='S2',color='#334155');ax.plot(x,df.effective_holdings3,'s-',label='S3',color='#0f766e');ax.set_ylabel('Effective stock holdings: 1 / normalized stock HHI');dates(ax);ax.legend()
 finish(fig,'concentration_comparison','Concentration differs modestly and changes direction across dates','HHI normalizes the90% stock sleeve; cash is reported separately,not counted as a stock.')
 (OUT/'chart_manifest.json').write_text(json.dumps(dict(source='analysis_payload.json',source_sha256=hashlib.sha256((OUT/'analysis_payload.json').read_bytes()).hexdigest(),figures=manifest,plotting='matplotlib;no market data acquisition'),indent=2)+'\n')
 print(json.dumps(dict(figures=5,standalone_files=len(manifest),sample=n,range=period)))
if __name__=='__main__':main()
