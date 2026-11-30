"""Regression checks for the issue-time rule and the March clock gap."""
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine.study import load_data,feature_frame,choose_alpha,predictors
y=load_data()
frame=feature_frame(y)
cut=pd.Timestamp('2024-02-12 05:00:00')
changed=y.copy()
changed.loc[cut:]+=2000
altered=feature_frame(changed)
pd.testing.assert_frame_equal(frame.loc[:cut].drop(columns='actual'),altered.loc[:cut].drop(columns='actual'))
train=frame.loc[frame.index<cut];other=altered.loc[altered.index<cut]
assert predictors(train,True)==predictors(other,True) and choose_alpha(train,True)==choose_alpha(other,True)
assert pd.Timestamp('2024-03-31 01:00') in frame.index
assert frame.loc['2024-03-31 02:00':].empty
print('PASS future-demand perturbation leaves earlier predictors, selection and alpha unchanged; 31 March gap blocks later predictions')
