from typing import Optional, List
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship, declarative_base, Mapped, mapped_column
from datetime import datetime
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.sql import func
import bcrypt
import jwt

from config import settings

DATABASE_URL = settings.db

engine = create_async_engine(DATABASE_URL, echo=True)
async_session = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"


    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(20))
    last_name: Mapped[str] = mapped_column(String(20))
    password_: Mapped[str] = mapped_column(String(255))
    username: Mapped[str] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default=None)
    create_at: Mapped[datetime] = mapped_column(DateTime(), default=func.now())

    problem_user: Mapped[List["Problem"]] = relationship(back_populates="user", lazy="selectin")
    problems_worker: Mapped[List["Problem"]] = relationship(back_populates="worker", lazy="selectin")

    messages: Mapped[List["Message"]] = relationship(back_populates="user", lazy="selectin")

    @property
    def password(self):
        return self.password_
    
    @password.setter
    def password(self, pwd: str):
        hash_password = bcrypt.hashpw(password=pwd.encode('utf-8'), salt=bcrypt.gensalt())
        self.password_ = hash_password.decode('utf-8')

    def verify_password(self, pwd: str):
        return bcrypt.checkpw(pwd.encode('utf-8'), self.password_.encode('utf-8'))
    
    def get_token(self, pwd: str):
        token = None
        if self.verify_password(pwd):
            exp = datetime.now(timezone.utc()) + timedelta(minutes=30)
            payload = dict(sub=self.id, exp=exp)
            token = jwt.encode(payload=payload, key=settings.secret_key, algorithm="HS256")

        return token
    
class Problem(Base):
    __tablename__ = "problems"


    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)
    title: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default=None)
    description: Mapped[Optional[str]] = mapped_column(Text(), nullable=True, default=None)
    img: Mapped[Optional[str]] = mapped_column(String(300), nullable=True, default=None)
    done: Mapped[bool] = mapped_column(Boolean(), default=False)
    warrantly: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True, default=None)
    
    
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user: Mapped[User] = relationship(foreign_keys=["user_id"], lazy="selectin", back_populates="problem_user")
    
    worker_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    worker: Mapped[User] = relationship(foreign_keys=["worker_id"], lazy="selectin", back_populates="problems_worker")

    responce: Mapped["Responce"] = relationship(back_populates="problem", lazy="selectin")


class Responce(Base):
    __tablename__ = "responces"


    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, index=True)

    messages: Mapped[List["Message"]] = relationship(back_populates="responce", lazy="selectin")

    problem_id: Mapped[int] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"))
    problem: Mapped["Problem"] = relationship(back_populates="responce", lazy="selectin")

class Message(Base):
    __tablename__ = "messages"


    id: Mapped[int] = mapped_column(primary_key=True)
    message: Mapped[str] = mapped_column(Text())

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user: Mapped[User] = relationship(back_populates="messages", lazy="selectin", foreign_keys=["user_id"])

    responce_id: Mapped[Responce] = mapped_column(ForeignKey("responces.id", ondelete="CASCADE"))
    responce: Mapped[Responce] = relationship(back_populates="messages", lazy="selectin", foreign_keys=["responce_id"])
    