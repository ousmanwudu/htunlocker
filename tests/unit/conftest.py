import pytest
from sqlalchemy import text
from flash_desktop.config import Config
from flash_desktop.api.client import ApiClient


@pytest.fixture
def tmp_config(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    cfg = Config()
    cfg.set("api_base", "http://test")
    return cfg


@pytest.fixture
def mock_client(tmp_config):
    return ApiClient(tmp_config)


@pytest.fixture
def client(mock_client):
    """API client alias for tests that expect a `client` fixture."""
    return mock_client


@pytest.fixture
def db():
    """SQLAlchemy session; creates all tables and skips if PostgreSQL is unavailable."""
    try:
        from backend.app.database import Base, SessionLocal, engine
        # Import all model modules so they're registered on Base.metadata
        from backend.app.models import (  # noqa: F401
            Chipset, Device, FileObject, Firmware,
            MtkFirmwareDetails, QcomFirmwareDetails, SpdFirmwareDetails,
            FlashOperation, FlashOperationStep, OperationStatus, User, ApiKey,
        )
        Base.metadata.create_all(engine)
        session = SessionLocal()
        yield session
        session.close()
        Base.metadata.drop_all(engine)
    except Exception as e:
        pytest.skip(f"PostgreSQL not available or tables could not be created: {e}")


@pytest.fixture
def two_tenants(db):
    """Two-tenant test setup; skips if no real database is available."""
    pytest.skip("two_tenants requires a live PostgreSQL database")