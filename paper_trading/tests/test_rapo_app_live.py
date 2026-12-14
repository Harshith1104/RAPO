"""Standalone RAPO local startup and private market-data WebSocket contract tests."""
from contextlib import asynccontextmanager
import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from paper_trading.rapo_app import (archive_websocket_session, create_app, equity_catalog,
                                    valid_archive_authorization, valid_archive_websocket_session)
from paper_trading.rapo_db import Postgres


def test_v3_protobuf_sources_are_in_docker_build_context():
    root = Path(__file__).resolve().parents[2]
    required = ('paper_trading/upstox_v3/MarketDataFeed.proto',
                'paper_trading/upstox_v3/MarketDataFeed_pb2.py')
    docker_ignore = (root / 'ops/rapo/Dockerfile.dockerignore').read_text().splitlines()
    dockerfile = (root / 'ops/rapo/Dockerfile').read_text()
    for name in required:
        assert (root / name).is_file()
        assert '!' + name in docker_ignore
    assert 'COPY paper_trading/upstox_v3/ paper_trading/upstox_v3/' in dockerfile


def test_exchange_identity_catalog_includes_held_symbols_outside_study_universe():
    catalog = equity_catalog()
    assert catalog['APOLLOHOSP']['isin'] == 'INE437A01024'
    assert catalog['APOLLOHOSP']['instrument_key'] == 'NSE_EQ|INE437A01024'


def test_archive_basic_auth_parser_is_constant_time_input_and_rejects_bad_headers():
    credentials = b'rapo-private:long-enough-test-password'
    auth = 'Basic ' + base64.b64encode(credentials).decode()
    assert valid_archive_authorization(auth, credentials)
    assert not valid_archive_authorization('Bearer ' + base64.b64encode(credentials).decode(), credentials)
    assert not valid_archive_authorization('Basic not-base64', credentials)
    assert not valid_archive_authorization(None, credentials)


def test_websocket_cookie_is_short_lived_and_credential_signed():
    credentials = b'rapo-private:long-enough-test-password'
    current = archive_websocket_session(credentials, at=1_800)
    assert valid_archive_websocket_session(current, credentials, at=1_801)
    assert not valid_archive_websocket_session(current, credentials, at=3_600)
    assert not valid_archive_websocket_session(current + 'x', credentials, at=1_801)
    assert not valid_archive_websocket_session(current, b'changed-private-credentials', at=1_801)


def test_private_live_websocket_uses_authenticated_http_cookie(monkeypatch, tmp_path):
    monkeypatch.setenv('RAPO_ARCHIVED_ACCOUNT_ENABLED', '1')
    monkeypatch.setenv('RAPO_ARCHIVE_USERNAME', 'rapo-private')
    monkeypatch.setenv('RAPO_ARCHIVE_PASSWORD', 'long-enough-test-password')
    monkeypatch.setenv('UPSTOX_DATA_MODE', 'live')
    monkeypatch.delenv('RAPO_UPSTOX_ACCESS_TOKEN', raising=False)
    frontend = tmp_path / 'frontend'
    frontend.mkdir()
    (frontend / 'index.html').write_text('<html></html>')
    app = create_app(frontend, storage=object.__new__(Postgres))

    @asynccontextmanager
    async def no_database_lifespan(app):
        yield

    app.router.lifespan_context = no_database_lifespan
    auth = 'Basic ' + base64.b64encode(b'rapo-private:long-enough-test-password').decode()
    with TestClient(app) as client:
        with pytest.raises(WebSocketDisconnect) as rejected:
            with client.websocket_connect('/api/rapo/live-feed'):
                pass
        assert rejected.value.code == 4401
        market_status = client.get('/api/rapo/market-snapshot', headers={'Authorization': auth})
        assert market_status.status_code == 200
        assert market_status.json()['status'] == 'AUTHENTICATION_REQUIRED'
        assert '_rapo_ws=' in market_status.headers['set-cookie']
        assert 'httponly' in market_status.headers['set-cookie'].lower()
        # Browser WebSocket APIs cannot set an Authorization header; same-origin
        # HTTP auth establishes this narrowly scoped cookie first.
        with client.websocket_connect('/api/rapo/live-feed') as websocket:
            data = websocket.receive_json()
            assert data['type'] == 'status'
            assert data['status']['mode'] == 'disabled'
            assert 'token' not in str(data).lower()
        assert client.get('/api/rapo/market-snapshot').status_code == 401


def test_sqlite_startup_and_initialization_remain_local_and_independent(monkeypatch, tmp_path):
    monkeypatch.delenv('RAPO_DATABASE_URL', raising=False)
    monkeypatch.delenv('RAPO_REQUIRE_POSTGRES', raising=False)
    monkeypatch.setenv('UPSTOX_DATA_MODE', 'disabled')
    monkeypatch.setenv('RAPO_RUNTIME_DIR', str(tmp_path / 'rapo-runtime'))
    frontend = tmp_path / 'frontend'
    frontend.mkdir()
    (frontend / 'index.html').write_text('<html></html>')
    app = create_app(frontend)
    with TestClient(app) as client:
        health = client.get('/healthz')
        assert health.status_code == 200
        assert health.json()['execution'] == 'PAPER_ONLY'
        assert app.state.live_feed.public_status()['connection'] == 'DISABLED'
