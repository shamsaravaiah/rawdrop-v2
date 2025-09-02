import yaml, os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, Float, Date

Base = declarative_base()

class ParsedResults(Base):
    __tablename__ = "parsed_results"

    file_id = Column(String, primary_key=True, index=True)
    purchase_date = Column(Date, nullable=False)
    vendor = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    vat = Column(Float, nullable=True)
    file_path = Column(String, nullable=False)

def load_settings():
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path) as f:
        return yaml.safe_load(f)

async def init_db():
    """
    Initialize database connection + create tables.
    Returns a session factory (async).
    """
    settings = load_settings()
    db_url = settings["db"]["url"]  # ✅ pulled from config.yaml

    engine = create_async_engine(db_url, echo=True, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    return sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
