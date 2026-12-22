"""Reproducibility checks on a fresh pipeline run."""
from pathlib import Path
import sqlite3, json
import pandas as pd
p=Path(__file__).resolve().parent/'outputs'
audit=pd.read_csv(p/'source_audit.csv')
assert audit.rows.sum()==42 and audit.numeric_cells_checked.sum()==194
assert audit[['null_cells','duplicate_keys','source_mismatches']].to_numpy().sum()==0
split=pd.read_csv(p/'split_assignments.csv')
assert split.record_id.is_unique
assert split.split.value_counts().to_dict()=={'train':600,'validation':200,'test':200}
metrics=pd.read_csv(p/'test_metrics.csv')
assert len(metrics)==2 and ((metrics.tp+metrics.tn+metrics.fp+metrics.fn)==200).all()
assert ((metrics.fn*5+metrics.fp)==metrics.cost).all()
with sqlite3.connect(p/'banking_analytics.sqlite') as db:
 assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 assert db.execute('SELECT count(*) FROM credit_benchmark').fetchone()[0]==1000
assert '<script>' in (p/'dashboard.html').read_text()
print('All data, split, metric, SQLite and HTML checks passed.')
