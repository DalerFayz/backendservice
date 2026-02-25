from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Boolean, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ServerStatus


class NetworkServer(Base):
    __tablename__ = "network_servers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    country: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(String(255))
    api_port: Mapped[int] = mapped_column(Integer)
    username: Mapped[str] = mapped_column(String(128))
    password: Mapped[str] = mapped_column(String(128))
    user_limit: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[ServerStatus] = mapped_column(Enum(ServerStatus), default=ServerStatus.active)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_check_ok: Mapped[bool] = mapped_column(Boolean, default=True)

    users = relationship("User", back_populates="server")


class NetworkClientConfig(Base):
    __tablename__ = "network_client_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    server_id: Mapped[int] = mapped_column(ForeignKey("network_servers.id"))

    config_data: Mapped[str] = mapped_column(Text)
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="config")
    server = relationship("NetworkServer")
