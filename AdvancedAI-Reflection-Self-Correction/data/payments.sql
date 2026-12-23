-- status is one of SETTLED, REVERSED, DECLINED. Only SETTLED rows are real spend.
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY,
    merchant TEXT NOT NULL,
    amount_inr REAL NOT NULL,
    txn_date TEXT NOT NULL,  -- YYYY-MM-DD
    status TEXT NOT NULL
);
INSERT INTO transactions (merchant, amount_inr, txn_date, status) VALUES
    ('HomeKart Online', 7500, '2026-11-02', 'SETTLED'),
    ('HomeKart Online', 9000, '2026-11-05', 'REVERSED'),
    ('IndiRail', 4200, '2026-11-08', 'SETTLED'),
    ('IndiRail', 5100, '2026-11-21', 'SETTLED'),
    ('StreamFlix', 649, '2026-11-11', 'SETTLED'),
    ('GadgetWorld', 30000, '2026-11-15', 'DECLINED'),
    ('IndiRail', 8800, '2026-10-30', 'SETTLED');
