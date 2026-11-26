import numpy as np
import pandas as pd
import pytest
from research.forensic_b44.audit import ic,available,holm
from research.forensic_b44.governance import corrected_counts

def test_manual_rank_arithmetic_and_ties():
    assert ic([1,2,3,4],[1,3,2,4])==pytest.approx(.8)
    assert ic([1,1,2],[2,2,1])==pytest.approx(-1)
    assert np.isnan(ic([1,1,1],[1,2,3]))

@pytest.mark.parametrize('when',['2023-01-03','2023-01-04'])
def test_future_and_same_session_attack_rejected(when):
    with pytest.raises(ValueError):available(when,'2023-01-03')

def test_prior_information_admitted():available('2023-01-02','2023-01-03')

def test_holm_monotone_adjustment():
    assert holm([.01,.02,.5])==pytest.approx([.03,.04,.5])

def test_reporting_denominator_regression():
    d=pd.DataFrame([dict(decision='a',model='main',status='SUCCESS'),dict(decision='b',model='main',status='SUCCESS'),dict(decision='a',model='sensitivity',status='SUCCESS')])
    old_counts={m:2 for m in d.model.unique()}
    corrected=corrected_counts(d,{'a','b'})
    assert old_counts['sensitivity']!=1 # minimal reproduction of old assign(len(common)) defect
    assert corrected=={'main':2,'sensitivity':1}
