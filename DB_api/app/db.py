from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, Float, Date

DATABASE_URL = "postgresql+asyncpg://sham:secret@127.0.0.1:5433/receipts"

Base = declarative_base()

class ParsedResults(Base):
    __tablename__ = "parsed_results"

    file_id = Column(String, primary_key=True, index=True)
    purchase_date = Column(Date, nullable=False)
    vendor = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    vat = Column(Float, nullable=True)
    file_path = Column(String, nullable=False)


engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session
