from datetime import datetime

from pydantic import BaseModel


class TokenResponse(BaseModel):
    access_token: str


class LoginRequest(BaseModel):
    username: str
    password: str


class DashboardResponse(BaseModel):
    total_orders: int
    new_orders: int
    in_work_orders: int
    done_orders: int
    cancelled_orders: int


class OrderOut(BaseModel):
    id: int
    customer_username: str | None
    customer_telegram_id: int
    status: str
    technology: str | None
    material: str | None
    print_params: str | None
    postprocessing: str | None
    file_name: str | None
    note: str | None
    created_at: datetime


class UpdateOrderStatus(BaseModel):
    status: str


class ReplyOrderRequest(BaseModel):
    message: str


class BotNodeIn(BaseModel):
    key: str
    title: str
    text: str
    image_url: str | None = None
    input_type: str = 'buttons'


class BotEdgeIn(BaseModel):
    from_key: str
    button_text: str
    to_key: str


class FlowUpdateRequest(BaseModel):
    name: str
    nodes: list[BotNodeIn]
    edges: list[BotEdgeIn]


class FlowOut(BaseModel):
    id: int
    name: str
    is_published: bool
    nodes: list[BotNodeIn]
    edges: list[BotEdgeIn]
