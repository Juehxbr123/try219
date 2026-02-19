from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal
from .models import BotEdge, BotFlow, BotNode, BotSession, Customer, Order

app: Application | None = None


def _get_published_flow(db: Session):
    return db.query(BotFlow).filter(BotFlow.is_published.is_(True)).order_by(BotFlow.id.desc()).first()


def _render_node(db: Session, telegram_id: int, node_key: str):
    session = db.query(BotSession).filter(BotSession.telegram_id == telegram_id).first()
    flow = _get_published_flow(db)
    if not flow:
        return 'Сценарий бота не опубликован.', None, None

    node = db.query(BotNode).filter(BotNode.flow_id == flow.id, BotNode.key == node_key).first()
    if not node:
        return 'Узел не найден.', None, None

    session.flow_id = flow.id
    session.current_node_key = node_key
    db.commit()

    edges = db.query(BotEdge).filter(BotEdge.flow_id == flow.id, BotEdge.from_key == node_key).all()
    keyboard = None
    if edges:
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(e.button_text, callback_data=e.to_key)] for e in edges])
    return node.text, keyboard, node.image_url


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.effective_user or not update.effective_chat:
        return
    with SessionLocal() as db:
        telegram_id = update.effective_user.id
        customer = db.query(Customer).filter(Customer.telegram_id == telegram_id).first()
        if not customer:
            customer = Customer(
                telegram_id=telegram_id,
                telegram_username=update.effective_user.username,
                full_name=update.effective_user.full_name,
            )
            db.add(customer)
            db.commit()

        session = db.query(BotSession).filter(BotSession.telegram_id == telegram_id).first()
        if not session:
            session = BotSession(telegram_id=telegram_id, current_node_key='main_menu')
            db.add(session)
            db.commit()

        text, keyboard, image_url = _render_node(db, telegram_id, 'main_menu')

    if image_url:
        await update.effective_chat.send_photo(photo=image_url, caption=text, reply_markup=keyboard)
    else:
        await update.effective_chat.send_message(text=text, reply_markup=keyboard)


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.from_user:
        return
    await query.answer()
    with SessionLocal() as db:
        text, keyboard, image_url = _render_node(db, query.from_user.id, query.data)
    if image_url:
        await query.message.reply_photo(photo=image_url, caption=text, reply_markup=keyboard)
    else:
        await query.message.reply_text(text=text, reply_markup=keyboard)


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_user:
        return
    with SessionLocal() as db:
        telegram_id = update.effective_user.id
        session = db.query(BotSession).filter(BotSession.telegram_id == telegram_id).first()
        if not session:
            session = BotSession(telegram_id=telegram_id, current_node_key='main_menu')
            db.add(session)
            db.commit()

        text_payload = update.message.text or '[файл/фото]'
        if update.message.document:
            text_payload = update.message.document.file_name
        if update.message.photo:
            text_payload = '[photo]'

        customer = db.query(Customer).filter(Customer.telegram_id == telegram_id).first()
        if not customer:
            customer = Customer(telegram_id=telegram_id, telegram_username=update.effective_user.username)
            db.add(customer)
            db.commit()

        order = Order(
            customer_id=customer.id,
            status='new',
            note=f'Сообщение из бота: {text_payload}',
            file_name=update.message.document.file_name if update.message.document else None,
        )
        db.add(order)
        db.commit()
        db.refresh(order)

        await context.bot.send_message(
            chat_id=settings.manager_chat_id,
            text=f'🆕 Новая заявка #{order.id} от @{customer.telegram_username or telegram_id}: {text_payload}',
        )

    await update.message.reply_text('Заявка получена ✅ Менеджер свяжется с вами в личных сообщениях этого бота.')


def create_bot_application() -> Application | None:
    global app
    if not settings.bot_token:
        return None
    if app:
        return app

    app = Application.builder().token(settings.bot_token).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, on_message))
    return app
