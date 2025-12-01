from sqlalchemy import Column, Integer, String, DateTime, JSON
from sqlalchemy.sql import func
from database import Base

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    canal = Column(String, index=True)
    usuario = Column(String, index=True)
    mensaje = Column(String)
    categoria = Column(String, index=True)
    fecha = Column(DateTime(timezone=True), server_default=func.now())
    message_metadata = Column(JSON, nullable=True)
