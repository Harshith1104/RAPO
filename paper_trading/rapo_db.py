"""PostgreSQL storage for RAPO. Each ledger resolves names in its own schema."""
from contextlib import contextmanager
from pathlib import Path
import os
from tempfile import NamedTemporaryFile

MIGRATIONS = Path(__file__).parent / 'migrations' / 'rapo'


class Postgres:
    def __init__(self, dsn, ca=None):
        from psycopg.conninfo import make_conninfo

        # Fail closed on startup without exposing credentials in error messages.
        if not dsn:
            raise ValueError('RAPO_DATABASE_URL is required')
        try:
            self.dsn = make_conninfo(dsn)
        except ValueError:
            raise ValueError('Invalid RAPO_DATABASE_URL') from None
        self.ca = ca

    @contextmanager
    def connect(self):
        import psycopg

        with NamedTemporaryFile() as cert:
            options = {'connect_timeout': 5, 'options': '-c statement_timeout=10000 -c search_path=pg_catalog'}
            if self.ca:
                cert.write(self.ca.encode())
                cert.flush()
                options.update(sslmode='verify-full', sslrootcert=cert.name)
            try:
                db = psycopg.connect(self.dsn, **options)
            except psycopg.Error:
                raise RuntimeError('RAPO PostgreSQL connection failed') from None
        with db:
            yield db

    def migrate(self, keys):
        from psycopg import sql

        with self.connect() as db:
            db.execute('SELECT pg_advisory_xact_lock(71630, 0)')
            for schema, key in [('rapo_study', None), *((self.schema(key), key) for key in keys)]:
                db.execute(sql.SQL('CREATE SCHEMA IF NOT EXISTS {}').format(sql.Identifier(schema)))
                self.use_schema(db, schema)
                db.execute('CREATE TABLE IF NOT EXISTS migrations (version text PRIMARY KEY)')
                scope = 'ledger' if key else 'study'
                for path in sorted(MIGRATIONS.glob(f'*_{scope}.sql')):
                    if db.execute('SELECT 1 FROM migrations WHERE version=%s', (path.name,)).fetchone():
                        continue
                    db.execute(path.read_text())
                    if key and path.name == '001_ledger.sql':
                        db.execute('INSERT INTO identity VALUES (%s)', (key,))
                    db.execute('INSERT INTO migrations VALUES (%s)', (path.name,))
                if key and db.execute('SELECT id FROM identity').fetchall() != [(key,)]:
                    raise ValueError('Ledger identity mismatch')

    @staticmethod
    def schema(key):
        if key not in ('S1', 'S2', 'S3'):
            raise ValueError('Unknown strategy')
        return f'rapo_{key.lower()}'

    @staticmethod
    def use_schema(db, schema):
        from psycopg import sql

        db.execute(sql.SQL('SET LOCAL search_path TO {}, pg_catalog').format(sql.Identifier(schema)))

    @contextmanager
    def ledger(self, key, *, write=False):
        with self.connect() as db:
            if not write:
                db.execute('SET TRANSACTION READ ONLY')
            self.use_schema(db, self.schema(key))
            if write:
                db.execute('SELECT pg_advisory_xact_lock(71630, %s)', (int(key[1]),))
            yield db

    def record_observation(self, session, report):
        from psycopg.types.json import Jsonb

        with self.connect() as db:
            db.execute('INSERT INTO rapo_study.observations VALUES (%s, %s) ON CONFLICT DO NOTHING',
                       (session, Jsonb(report)))

    def observations(self):
        with self.connect() as db:
            return db.execute('SELECT session::text, report FROM rapo_study.observations '
                              'ORDER BY session DESC LIMIT 186').fetchall()[::-1]

    def record_close(self, report):
        from psycopg.types.json import Jsonb

        with self.connect() as db:
            db.execute('INSERT INTO rapo_study.exchange_closes VALUES (%s, %s) ON CONFLICT DO NOTHING',
                       (report['session'], Jsonb(report)))

    def close_reports(self, limit):
        with self.connect() as db:
            return [row[0] for row in db.execute(
                'SELECT report FROM rapo_study.exchange_closes ORDER BY session DESC LIMIT %s', (limit,),
            )][::-1]


def production_store():
    dsn = os.environ.get('RAPO_DATABASE_URL')
    ca = os.environ.get('RAPO_DATABASE_CA_PEM')
    if os.environ.get('RAPO_REQUIRE_POSTGRES') == '1' and not (dsn and ca and ca.strip()):
        raise RuntimeError('Set RAPO_DATABASE_URL and RAPO_DATABASE_CA_PEM')
    return Postgres(dsn, ca) if dsn else None
