import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./alertcoach-test.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-not-used-in-production")

