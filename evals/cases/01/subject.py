def start(db):
    db.executescript("""
        BEGIN;
        CREATE TABLE IF NOT EXISTS revisions (
            sku TEXT NOT NULL, revision INTEGER NOT NULL, cents INTEGER NOT NULL,
            PRIMARY KEY (sku, revision)
        );
        CREATE TABLE IF NOT EXISTS history (
            sku TEXT PRIMARY KEY, revision INTEGER NOT NULL, cents INTEGER NOT NULL
        );
        INSERT OR IGNORE INTO history SELECT sku, revision, cents FROM revisions;
        DROP TABLE revisions;
        COMMIT;
    """)
