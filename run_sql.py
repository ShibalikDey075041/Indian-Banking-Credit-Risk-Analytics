"""Execute and display each SQL analysis query."""
from pathlib import Path
import sqlite3
import pandas as pd
root=Path(__file__).resolve().parent
with sqlite3.connect(root/'outputs/banking_analytics.sqlite') as db:
 for i,q in enumerate((root/'queries.sql').read_text().split(';'),1):
  if not q.strip(): continue
  print(f"\nQuery {i}\n",pd.read_sql_query(q,db).to_string(index=False))
