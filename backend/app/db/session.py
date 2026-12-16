
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


# Create the database engine.
# On Vercel several copies of the app can run at once, and each copy has
# its own pool, while Supabase's free plan only allows a limited number of
# connections. So keep each pool small, and recycle connections after
# 5 minutes so an idle copy doesn't hold on to them.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=2,
    max_overflow=3,
    pool_recycle=300
)


# Create the session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)


# Dependency for providing database sessions
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
