from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default='admin')


class Customer(Base):
    __tablename__ = 'customers'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    telegram_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    orders: Mapped[list['Order']] = relationship('Order', back_populates='customer')


class Order(Base):
    __tablename__ = 'orders'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('customers.id'), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default='new')
    source: Mapped[str] = mapped_column(String(20), default='telegram')
    technology: Mapped[str | None] = mapped_column(String(100), nullable=True)
    material: Mapped[str | None] = mapped_column(String(100), nullable=True)
    print_params: Mapped[str | None] = mapped_column(Text, nullable=True)
    postprocessing: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    customer: Mapped['Customer'] = relationship('Customer', back_populates='orders')
    replies: Mapped[list['OrderReply']] = relationship('OrderReply', back_populates='order')


class OrderReply(Base):
    __tablename__ = 'order_replies'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id'), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    order: Mapped['Order'] = relationship('Order', back_populates='replies')


class BotFlow(Base):
    __tablename__ = 'bot_flows'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), default='Chel3D Main Flow')
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    nodes: Mapped[list['BotNode']] = relationship('BotNode', back_populates='flow', cascade='all,delete-orphan')
    edges: Mapped[list['BotEdge']] = relationship('BotEdge', back_populates='flow', cascade='all,delete-orphan')


class BotNode(Base):
    __tablename__ = 'bot_nodes'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flow_id: Mapped[int] = mapped_column(ForeignKey('bot_flows.id'), nullable=False)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    input_type: Mapped[str] = mapped_column(String(40), default='buttons')

    flow: Mapped['BotFlow'] = relationship('BotFlow', back_populates='nodes')


class BotEdge(Base):
    __tablename__ = 'bot_edges'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flow_id: Mapped[int] = mapped_column(ForeignKey('bot_flows.id'), nullable=False)
    from_key: Mapped[str] = mapped_column(String(120), nullable=False)
    button_text: Mapped[str] = mapped_column(String(255), nullable=False)
    to_key: Mapped[str] = mapped_column(String(120), nullable=False)

    flow: Mapped['BotFlow'] = relationship('BotFlow', back_populates='edges')


class BotSession(Base):
    __tablename__ = 'bot_sessions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    flow_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_node_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_input: Mapped[str | None] = mapped_column(Text, nullable=True)
