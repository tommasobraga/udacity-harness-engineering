```bash
.venv/bin/python -c "import json
from pathlib import Path
from shift_monitor.warm import WarmStore
w = WarmStore(Path('data/warm.sqlite')); w.initialize()
w.insert_many(json.load(open('fixtures/defects.json')))
"
.venv/bin/shift-monitor run-shift \
  --shift C \
  --warm-db data/warm.sqlite \
  --since 2026-04-29T22:00:00Z \
  --recorded-response fixtures/recorded_responses/shift_C_2026-04-30.json
```
