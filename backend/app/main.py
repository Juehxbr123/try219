from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from .auth import create_token, hash_password, require_admin, verify_password
from .bot_service import create_bot_application
from .config import settings
from .database import Base, engine, get_db
from .models import BotEdge, BotFlow, BotNode, Order, OrderReply, User
from .schemas import (
    DashboardResponse,
    FlowOut,
    FlowUpdateRequest,
    LoginRequest,
    OrderOut,
    ReplyOrderRequest,
    TokenResponse,
    UpdateOrderStatus,
)


def seed_default_data(db: Session):
    if not db.query(User).filter(User.username == settings.admin_username).first():
        db.add(User(username=settings.admin_username, password_hash=hash_password(settings.admin_password), role='admin'))

    if not db.query(BotFlow).first():
        flow = BotFlow(name='Chel3D v3', is_published=True)
        db.add(flow)
        db.flush()
        nodes = [
            BotNode(flow_id=flow.id, key='main_menu', title='Главное меню', text='Главное меню:\n📐 Рассчитать печать\n📡 3D-сканирование\n❓ Нет модели / Хочу придумать\nℹ️ О нас\n📦 Наши готовые товары', image_url=''),
            BotNode(flow_id=flow.id, key='print_tech', title='Выбор технологии', text='🖨 Выберите технологию печати:'),
            BotNode(flow_id=flow.id, key='fdm_material', title='Материалы FDM', text='🧵 FDM-печать. Выберите материал:'),
            BotNode(flow_id=flow.id, key='resin_material', title='Смолы', text='💧 Фотополимерная печать. Выберите тип смолы:'),
            BotNode(flow_id=flow.id, key='params', title='Параметры печати', text='📏 Укажите параметры печати: заполнение, тип заполнения, стенки, постобработка. Затем пришлите файл или фото.'),
            BotNode(flow_id=flow.id, key='scan', title='3D сканирование', text='📡 3D-сканирование. Опишите объект и приложите фото.'),
            BotNode(flow_id=flow.id, key='modeling', title='Разработка модели', text='✏️ Опишите идею и приложите фото/эскиз.'),
            BotNode(flow_id=flow.id, key='about', title='О нас', text='🏢 Chel3D: 60+ единиц оборудования, полный цикл от идеи до изделия.'),
            BotNode(flow_id=flow.id, key='products', title='Готовые товары', text='🛍 Выберите товар и отправьте заявку.'),
        ]
        db.add_all(nodes)
        edges = [
            BotEdge(flow_id=flow.id, from_key='main_menu', button_text='📐 Рассчитать печать', to_key='print_tech'),
            BotEdge(flow_id=flow.id, from_key='main_menu', button_text='📡 3D-сканирование', to_key='scan'),
            BotEdge(flow_id=flow.id, from_key='main_menu', button_text='❓ Нет модели / Хочу придумать', to_key='modeling'),
            BotEdge(flow_id=flow.id, from_key='main_menu', button_text='ℹ️ О нас', to_key='about'),
            BotEdge(flow_id=flow.id, from_key='main_menu', button_text='📦 Наши готовые товары', to_key='products'),
            BotEdge(flow_id=flow.id, from_key='print_tech', button_text='🧵 FDM (Пластик)', to_key='fdm_material'),
            BotEdge(flow_id=flow.id, from_key='print_tech', button_text='💧 Фотополимер', to_key='resin_material'),
            BotEdge(flow_id=flow.id, from_key='fdm_material', button_text='➡️ Ввести параметры', to_key='params'),
            BotEdge(flow_id=flow.id, from_key='resin_material', button_text='➡️ Ввести параметры', to_key='params'),
            BotEdge(flow_id=flow.id, from_key='params', button_text='🏠 Главное меню', to_key='main_menu'),
        ]
        db.add_all(edges)

    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    try:
        seed_default_data(db)
    finally:
        db.close()

    bot = create_bot_application()
    if bot:
        await bot.initialize()
        await bot.start()
        await bot.updater.start_polling()

    yield

    if bot:
        await bot.updater.stop()
        await bot.stop()
        await bot.shutdown()


app = FastAPI(lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])
app.mount('/static', StaticFiles(directory='static'), name='static')


@app.get('/')
def root():
    return FileResponse('static/index.html')


@app.post('/api/auth/login', response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Неверный логин или пароль')
    return TokenResponse(access_token=create_token(user.username))


@app.get('/api/dashboard', response_model=DashboardResponse)
def dashboard(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return DashboardResponse(
        total_orders=db.query(func.count(Order.id)).scalar() or 0,
        new_orders=db.query(func.count(Order.id)).filter(Order.status == 'new').scalar() or 0,
        in_work_orders=db.query(func.count(Order.id)).filter(Order.status == 'in_work').scalar() or 0,
        done_orders=db.query(func.count(Order.id)).filter(Order.status == 'done').scalar() or 0,
        cancelled_orders=db.query(func.count(Order.id)).filter(Order.status == 'cancelled').scalar() or 0,
    )


@app.get('/api/orders', response_model=list[OrderOut])
def list_orders(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(Order).order_by(Order.created_at.desc()).all()
    result = []
    for o in rows:
        result.append(OrderOut(
            id=o.id,
            customer_username=o.customer.telegram_username if o.customer else None,
            customer_telegram_id=o.customer.telegram_id if o.customer else 0,
            status=o.status,
            technology=o.technology,
            material=o.material,
            print_params=o.print_params,
            postprocessing=o.postprocessing,
            file_name=o.file_name,
            note=o.note,
            created_at=o.created_at,
        ))
    return result


@app.patch('/api/orders/{order_id}/status')
def update_status(order_id: int, payload: UpdateOrderStatus, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    if payload.status not in {'new', 'in_work', 'done', 'cancelled'}:
        raise HTTPException(status_code=400, detail='Недопустимый статус')
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail='Заявка не найдена')
    order.status = payload.status
    db.commit()
    return {'ok': True}


@app.post('/api/orders/{order_id}/reply')
async def reply_order(order_id: int, payload: ReplyOrderRequest, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order or not order.customer:
        raise HTTPException(status_code=404, detail='Заявка не найдена')

    bot = create_bot_application()
    if not bot:
        raise HTTPException(status_code=400, detail='BOT_TOKEN не задан')

    await bot.bot.send_message(chat_id=order.customer.telegram_id, text=payload.message)
    db.add(OrderReply(order_id=order.id, message=payload.message))
    db.commit()
    return {'ok': True}


@app.get('/api/flow', response_model=FlowOut)
def get_flow(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    flow = db.query(BotFlow).order_by(BotFlow.id.desc()).first()
    if not flow:
        raise HTTPException(status_code=404, detail='Flow not found')
    nodes = [dict(key=n.key, title=n.title, text=n.text, image_url=n.image_url, input_type=n.input_type) for n in flow.nodes]
    edges = [dict(from_key=e.from_key, button_text=e.button_text, to_key=e.to_key) for e in flow.edges]
    return FlowOut(id=flow.id, name=flow.name, is_published=flow.is_published, nodes=nodes, edges=edges)


@app.put('/api/flow')
def update_flow(payload: FlowUpdateRequest, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    for flow in db.query(BotFlow).all():
        flow.is_published = False

    flow = BotFlow(name=payload.name, is_published=False)
    db.add(flow)
    db.flush()

    for n in payload.nodes:
        db.add(BotNode(flow_id=flow.id, key=n.key, title=n.title, text=n.text, image_url=n.image_url or '', input_type=n.input_type))
    for e in payload.edges:
        db.add(BotEdge(flow_id=flow.id, from_key=e.from_key, button_text=e.button_text, to_key=e.to_key))

    db.commit()
    return {'ok': True, 'flow_id': flow.id}


@app.post('/api/flow/{flow_id}/publish')
def publish_flow(flow_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    flow = db.query(BotFlow).filter(BotFlow.id == flow_id).first()
    if not flow:
        raise HTTPException(status_code=404, detail='Flow not found')
    for item in db.query(BotFlow).all():
        item.is_published = False
    flow.is_published = True
    db.commit()
    return {'ok': True}
