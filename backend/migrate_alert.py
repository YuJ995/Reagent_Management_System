import sys
sys.path.insert(0, '.')
from app.database import engine
from sqlalchemy import inspect, text

cols = [c['name'] for c in inspect(engine).get_columns('reagents')]
if 'expiry_alert_days' not in cols:
    with engine.begin() as c:
        c.execute(text("ALTER TABLE reagents ADD COLUMN expiry_alert_days INT NOT NULL DEFAULT 0 COMMENT '有效期预警天数(0=不预警)'"))
    print('added expiry_alert_days')
else:
    print('already exists')
