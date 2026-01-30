import pandas as pd
from matplotlib.figure import Figure
from codes.analyysifunktiot import get_litshit_by_time, piirra_yhdistetty_litshit

def test_get_litshit_by_time_mocked(monkeypatch):
    # Mockataan pd.read_sql palauttamaan tekodata
    data = pd.DataFrame({
        'zone': [f"Z{i}" for i in range(10)],
        'total_minutes': [100, 90, 80, 70, 60, 50, 40, 30, 20, 10]
    })
    monkeypatch.setattr("pandas.read_sql", lambda *args, **kwargs: data)

    result = get_litshit_by_time(engine="fake", vuosi=2020, kuukausi=1)

    assert len(result) == 10
    assert set(result['type']) == {'LIT5', 'SHIT5'}
    assert result['total_minutes'].max() == 100
    assert result['total_minutes'].min() == 10

def test_piirra_yhdistetty_litshit_runs():
    df = pd.DataFrame({
        'zone': ['A', 'B', 'C', 'D', 'E'] * 2,
        'total_minutes': [10, 20, 30, 40, 50] * 2,
        'type': ['LIT5']*5 + ['SHIT5']*5
    })
    fig = piirra_yhdistetty_litshit(df[df['type']=='LIT5'], df[df['type']=='SHIT5'], 2020, 2021)
    assert isinstance(fig, Figure)