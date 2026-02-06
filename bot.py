import asyncio
import json
import os
from typing import Dict, Any, List, Optional

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext


# =========================================================
#                    🔧 НАСТРОЙКИ
# =========================================================
TOKEN = "8163532652:AAHw9iahybo4dwyEFV7nPFnzykwKC6DENJc".strip()  # <-- вставь НОВЫЙ токен после Revoke в BotFather

CAKE = "🍰"
REF_BONUS = 5  # +5 тортиков за нового приглашённого

# Менеджер/админ, куда направляем по оплате и куда отправляют скрин (MEGA бесплатно)
MANAGER_USERNAME = "@CakeBotManager"

# Юзернейм для кнопки “Предложить”
ADMIN_USERNAME_PUBLIC = "@CakeBotManager"

# ID администратора (твой)
ADMIN_IDS = {8169895129}

# 3 канала на случай блокировки (твои)
CHANNEL_LINKS = [
    "https://t.me/huguhtbhij",
    "https://t.me/hybugyfwwa",
    "https://t.me/hybygrcgted",
]

# =========================================================
#                    💾 ХРАНИЛИЩЕ (JSON)
# =========================================================
DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")

BOT_USERNAME: Optional[str] = None


def ensure_storage():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f, ensure_ascii=False, indent=2)
    if not os.path.exists(PRODUCTS_FILE):
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)


def load_users() -> Dict[str, Any]:
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_users(data: Dict[str, Any]):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_products() -> List[Dict[str, Any]]:
    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_products(data: List[Dict[str, Any]]):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def user_exists(user_id: int) -> bool:
    users = load_users()
    return str(user_id) in users


def ensure_user(user_id: int):
    users = load_users()
    if str(user_id) not in users:
        users[str(user_id)] = {
            "balance": 0,
            "referred_by": None,
            "referrals": 0
        }
        save_users(users)


def get_balance(user_id: int) -> int:
    ensure_user(user_id)
    users = load_users()
    return int(users[str(user_id)].get("balance", 0))


def set_balance(user_id: int, amount: int):
    ensure_user(user_id)
    users = load_users()
    users[str(user_id)]["balance"] = int(amount)
    save_users(users)


def add_balance(user_id: int, delta: int):
    set_balance(user_id, get_balance(user_id) + int(delta))


def inc_referrals(user_id: int, delta: int = 1):
    ensure_user(user_id)
    users = load_users()
    users[str(user_id)]["referrals"] = int(users[str(user_id)].get("referrals", 0)) + int(delta)
    save_users(users)


def get_referrals(user_id: int) -> int:
    ensure_user(user_id)
    users = load_users()
    return int(users[str(user_id)].get("referrals", 0))


def set_referred_by(user_id: int, referrer_id: int):
    ensure_user(user_id)
    users = load_users()
    users[str(user_id)]["referred_by"] = int(referrer_id)
    save_users(users)


# =========================================================
#                    FSM
# =========================================================
class TopUp(StatesGroup):
    amount = State()


class AdminAddProduct(StatesGroup):
    name = State()
    price = State()
    link = State()


class AdminSetBalance(StatesGroup):
    user_id = State()
    amount = State()


class AdminAddBalance(StatesGroup):
    user_id = State()
    amount = State()


class AdminBroadcast(StatesGroup):
    text = State()


# =========================================================
#                    КЛАВИАТУРЫ
# =========================================================
def main_menu(user_id: int) -> InlineKeyboardMarkup:
    bal = get_balance(user_id)
    kb = [
        [InlineKeyboardButton(text="👑 Premium подписка", callback_data="premium")],
        [InlineKeyboardButton(text=f"💰 Баланс: {bal} {CAKE}", callback_data="balance")],
        [InlineKeyboardButton(text="💳 Пополнить баланс", callback_data="topup")],
        [InlineKeyboardButton(text="☁️ MEGA облака", callback_data="mega")],
        [InlineKeyboardButton(text="🆓 MEGA БЕСПЛАТНО", callback_data="mega_free")],
        [InlineKeyboardButton(text="💡 Предложить", callback_data="suggest")],
        [InlineKeyboardButton(text="🔗 Переходник", callback_data="links")],
    ]
    if is_admin(user_id):
        kb.append([InlineKeyboardButton(text="🛠 Админ-панель", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def manager_kb(back_cb: str = "back_menu") -> InlineKeyboardMarkup:
    url = f"https://t.me/{MANAGER_USERNAME[1:]}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✉️ Написать менеджеру", url=url)],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=back_cb)],
    ])


def premium_kb() -> InlineKeyboardMarkup:
    url = f"https://t.me/{MANAGER_USERNAME[1:]}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1 день – 179 ₽", url=url)],
        [InlineKeyboardButton(text="3 дня – 209 ₽", url=url)],
        [InlineKeyboardButton(text="7 дней – 299 ₽", url=url)],
        [InlineKeyboardButton(text="15 дней – 449 ₽", url=url)],
        [InlineKeyboardButton(text="30 дней – 799 ₽", url=url)],
        [InlineKeyboardButton(text="НАВСЕГДА – 1499 ₽", url=url)],
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_menu")],
    ])


def products_kb() -> InlineKeyboardMarkup:
    prods = load_products()
    rows = []
    for p in prods:
        rows.append([
            InlineKeyboardButton(
                text=f"{p['name']} — {p['price']} {CAKE}",
                callback_data=f"buy:{p['id']}"
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить товар", callback_data="admin_add_product")],
        [InlineKeyboardButton(text="📦 Список товаров", callback_data="admin_list_products")],
        [InlineKeyboardButton(text="🗑 Удалить товар", callback_data="admin_delete_choose")],
        [InlineKeyboardButton(text="🎂 Установить баланс", callback_data="admin_set_balance")],
        [InlineKeyboardButton(text="🎂➕ Начислить баланс", callback_data="admin_add_balance")],
        [InlineKeyboardButton(text="📣 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_menu")],
    ])


def admin_delete_kb() -> InlineKeyboardMarkup:
    prods = load_products()
    rows = []
    for p in prods:
        rows.append([
            InlineKeyboardButton(
                text=f"🗑 {p['name']} — {p['price']} {CAKE}",
                callback_data=f"admin_del:{p['id']}"
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# =========================================================
#                    БОТ
# =========================================================
bot = Bot(token=TOKEN)
dp = Dispatcher()


def make_ref_link(user_id: int) -> str:
    if not BOT_USERNAME:
        return "Реф-ссылка появится после запуска бота."
    return f"https://t.me/{BOT_USERNAME}?start={user_id}"


def parse_start_ref(message: Message) -> Optional[int]:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        return None
    arg = parts[1].strip()
    return int(arg) if arg.isdigit() else None


# =========================================================
#                    /start + рефералка
# =========================================================
@dp.message(Command("start"))
async def start(message: Message, state: FSMContext):
    ensure_storage()
    await state.clear()

    user_id = message.from_user.id
    ref_id = parse_start_ref(message)
    first_time = not user_exists(user_id)

    ensure_user(user_id)

    # начисляем бонус рефереру только за реально нового пользователя
    if first_time and ref_id and ref_id != user_id:
        ensure_user(ref_id)
        set_referred_by(user_id, ref_id)
        add_balance(ref_id, REF_BONUS)
        inc_referrals(ref_id, 1)

        try:
            await bot.send_message(
                ref_id,
                f"🎉 У тебя новый реферал!\n"
                f"Начислено: +{REF_BONUS} {CAKE}\n"
                f"Баланс: {get_balance(ref_id)} {CAKE}"
            )
        except Exception:
            pass

        await message.answer(
            f"✨ Добро пожаловать!\n"
            f"Вы пришли по приглашению 💛\n\n"
            f"🎁 Ваш друг получил +{REF_BONUS} {CAKE}."
        )

    await message.answer(
        "🍰 Добро пожаловать!\nВыберите раздел в меню ниже:",
        reply_markup=main_menu(user_id)
    )


@dp.callback_query(F.data == "back_menu")
async def back_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    ensure_user(call.from_user.id)
    await call.message.edit_text("🏠 Главное меню:", reply_markup=main_menu(call.from_user.id))


# =========================================================
#                    Баланс + реф-ссылка
# =========================================================
@dp.callback_query(F.data == "balance")
async def balance(call: CallbackQuery):
    uid = call.from_user.id
    ensure_user(uid)

    bal = get_balance(uid)
    refs = get_referrals(uid)
    ref_link = make_ref_link(uid)

    await call.message.answer(
        f"💰 Ваш баланс: {bal} {CAKE}\n"
        f"👥 Приглашено: {refs}\n\n"
        f"🔗 Ваша реферальная ссылка:\n{ref_link}\n\n"
        f"🎁 За каждого нового пользователя по вашей ссылке: +{REF_BONUS} {CAKE}",
        reply_markup=main_menu(uid)
    )


# =========================================================
#                    Premium
# =========================================================
@dp.callback_query(F.data == "premium")
async def premium(call: CallbackQuery):
    ensure_user(call.from_user.id)
    text = (
        "💳1 день - 179RUB\n"
        "💵3 дня - 209RUB\n"
        "💷7 дней - 299RUB\n"
        "💶15 дней - 449RUB\n"
        "💸30 дней - 799RUB\n"
        "🤑НАВСЕГДА - 1499RUB\n\n"
        "(Если вы покупаете через банк, то нажимайте на соответствующую кнопку)\n\n"
        "🫅Преимущество 👑Premium статуса:\n"
        "🔞Безлимитный доступ к видео и фото🔞\n"
        "🔥Самый запрещенный и жаркий контент🔥\n"
        "🍓Доступ в приватный канал и архивам🍓(ЕСЛИ ПОДПИСКА НАВСЕГДА!)\n"
        "(Если бот забанят, подписка будет работать в новом)"
    )
    await call.message.edit_text(text, reply_markup=premium_kb())


# =========================================================
#                    Пополнение
# =========================================================
@dp.callback_query(F.data == "topup")
async def topup(call: CallbackQuery, state: FSMContext):
    ensure_user(call.from_user.id)
    await call.message.answer("🎂 Сколько тортиков вы хотите пополнить? (числом)")
    await state.set_state(TopUp.amount)


@dp.message(TopUp.amount)
async def topup_amount(message: Message, state: FSMContext):
    ensure_user(message.from_user.id)
    if not (message.text or "").isdigit():
        await message.answer("Введите число (например 100)")
        return

    cakes = int(message.text)
    rub = cakes / 2  # 1 рубль = 2 тортика

    await message.answer(
        f"🧾 Заявка на пополнение:\n"
        f"➕ {cakes} {CAKE}\n"
        f"💵 Цена: {rub} ₽\n\n"
        f"Для оплаты банком РФ пишите: {MANAGER_USERNAME}",
        reply_markup=manager_kb()
    )
    await state.clear()


# =========================================================
#                    MEGA облака (платные)
# =========================================================
@dp.callback_query(F.data == "mega")
async def mega(call: CallbackQuery):
    ensure_user(call.from_user.id)
    prods = load_products()
    if not prods:
        await call.message.answer("☁️ В разделе пока нет товаров 🍰", reply_markup=main_menu(call.from_user.id))
        return
    await call.message.answer("☁️ MEGA облака — выберите товар:", reply_markup=products_kb())


@dp.callback_query(F.data.startswith("buy:"))
async def buy(call: CallbackQuery):
    ensure_user(call.from_user.id)
    user_id = call.from_user.id
    pid = call.data.split(":", 1)[1]

    prods = load_products()
    product = next((p for p in prods if str(p["id"]) == str(pid)), None)
    if not product:
        await call.message.answer("Товар не найден 😕", reply_markup=main_menu(user_id))
        return

    price = int(product["price"])
    bal = get_balance(user_id)

    if bal < price:
        await call.message.answer(
            f"❌ Недостаточно средств.\n"
            f"Цена: {price} {CAKE}\n"
            f"Ваш баланс: {bal} {CAKE}\n\n"
            "Пополните баланс и попробуйте снова.",
            reply_markup=main_menu(user_id)
        )
        return

    # покупать можно сколько угодно раз
    set_balance(user_id, bal - price)

    await call.message.answer(
        f"✅ Покупка успешна!\n"
        f"Списано: {price} {CAKE}\n"
        f"Остаток: {get_balance(user_id)} {CAKE}\n\n"
        f"🔗 Ваша ссылка на товар:\n{product['link']}",
        reply_markup=main_menu(user_id)
    )


# =========================================================
#                    🆓 MEGA БЕСПЛАТНО
# =========================================================
@dp.callback_query(F.data == "mega_free")
async def mega_free(call: CallbackQuery):
    ensure_user(call.from_user.id)

    text = (
        "🆓 *MEGA БЕСПЛАТНО*\n\n"
        "Для получания любого бесплатного пака из нашего каталога товара нужно лишь немного усилий, а именно:\n\n"
        "1) ✍️ Разослать *30 комментариев* в TikTok под видео с тематикой *детского питания*\n"
        "2) ❤️ Поставить на *свой комментарий* лайк\n"
        "3) 📸 Сделать *скриншот* и отправить админу на проверку\n\n"
        "📝 *Текст комментария:*\n"
        "`@SapCake - \"лучшее/то что ты искал\"`\n\n"
        f"👤 Администратор: {MANAGER_USERNAME}"
    )

    await call.message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✉️ Отправить скрин админу", url=f"https://t.me/{MANAGER_USERNAME[1:]}")],
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_menu")]
        ])
    )


# =========================================================
#                    💡 Предложить
# =========================================================
@dp.callback_query(F.data == "suggest")
async def suggest(call: CallbackQuery):
    ensure_user(call.from_user.id)
    await call.message.answer(
        "💡 *Есть идея или предложение?*\n\n"
        "Напиши админу — всё читаем и улучшаем 👇\n\n"
        f"👤 Админ: {ADMIN_USERNAME_PUBLIC}\n\n"
        "✨ Можешь написать:\n"
        "• что добавить\n"
        "• что исправить\n"
        "• какой товар/раздел хочется видеть",
        parse_mode="Markdown",
        reply_markup=main_menu(call.from_user.id)
    )


# =========================================================
#                    🔗 Переходник (3 канала)
# =========================================================
@dp.callback_query(F.data == "links")
async def links(call: CallbackQuery):
    ensure_user(call.from_user.id)

    ch_text = "\n".join([f"{i+1}️⃣ {link}" for i, link in enumerate(CHANNEL_LINKS)])
    await call.message.answer(
        f"🛡 *Наши каналы на случай блокировки:*\n\n{ch_text}",
        parse_mode="Markdown",
        reply_markup=main_menu(call.from_user.id)
    )


# =========================================================
#                    Админ-панель
# =========================================================
@dp.callback_query(F.data == "admin")
async def admin(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    await state.clear()
    await call.message.edit_text("🛠 Админ-панель:", reply_markup=admin_panel_kb())


@dp.callback_query(F.data == "admin_add_product")
async def admin_add_product(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await call.message.answer("➕ Введите название товара:")
    await state.set_state(AdminAddProduct.name)


@dp.message(AdminAddProduct.name)
async def admin_add_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    await state.update_data(name=message.text.strip())
    await message.answer(f"Введите цену в {CAKE} (числом):")
    await state.set_state(AdminAddProduct.price)


@dp.message(AdminAddProduct.price)
async def admin_add_price(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    if not (message.text or "").isdigit():
        await message.answer("Цена должна быть числом")
        return
    await state.update_data(price=int(message.text))
    await message.answer("Добавьте ссылку на товар:")
    await state.set_state(AdminAddProduct.link)


@dp.message(AdminAddProduct.link)
async def admin_add_link(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    data = await state.get_data()
    prods = load_products()
    new_id = 1 if not prods else (max(int(p["id"]) for p in prods) + 1)

    prods.append({
        "id": new_id,
        "name": data["name"],
        "price": int(data["price"]),
        "link": message.text.strip()
    })
    save_products(prods)

    await message.answer("✅ Товар добавлен и появился в MEGA облака.", reply_markup=admin_panel_kb())
    await state.clear()


@dp.callback_query(F.data == "admin_list_products")
async def admin_list_products(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    prods = load_products()
    if not prods:
        await call.message.answer("Товаров нет.", reply_markup=admin_panel_kb())
        return

    lines = ["📦 *Товары:*"]
    for p in prods:
        lines.append(f"• ID {p['id']}: {p['name']} — {p['price']} {CAKE}")
    await call.message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=admin_panel_kb())


@dp.callback_query(F.data == "admin_delete_choose")
async def admin_delete_choose(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    prods = load_products()
    if not prods:
        await call.message.answer("Товаров нет.", reply_markup=admin_panel_kb())
        return
    await call.message.answer("Выберите товар для удаления:", reply_markup=admin_delete_kb())


@dp.callback_query(F.data.startswith("admin_del:"))
async def admin_delete(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return

    pid = call.data.split(":", 1)[1]
    prods = load_products()
    new_prods = [p for p in prods if str(p["id"]) != str(pid)]
    save_products(new_prods)

    await call.message.answer("🗑 Товар удалён.", reply_markup=admin_panel_kb())


@dp.callback_query(F.data == "admin_set_balance")
async def admin_set_balance(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await call.message.answer("Введите Telegram ID пользователя:")
    await state.set_state(AdminSetBalance.user_id)


@dp.message(AdminSetBalance.user_id)
async def admin_set_balance_uid(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    if not (message.text or "").isdigit():
        await message.answer("Нужно число (ID пользователя)")
        return
    await state.update_data(user_id=int(message.text))
    await message.answer(f"Введите новый баланс в {CAKE}:")
    await state.set_state(AdminSetBalance.amount)


@dp.message(AdminSetBalance.amount)
async def admin_set_balance_amount(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    if not (message.text or "").isdigit():
        await message.answer("Нужно число")
        return

    data = await state.get_data()
    uid = int(data["user_id"])
    amount = int(message.text)

    ensure_user(uid)
    set_balance(uid, amount)
    await message.answer(f"✅ Баланс пользователю {uid} установлен: {amount} {CAKE}", reply_markup=admin_panel_kb())
    await state.clear()


@dp.callback_query(F.data == "admin_add_balance")
async def admin_add_balance(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await call.message.answer("Введите Telegram ID пользователя:")
    await state.set_state(AdminAddBalance.user_id)


@dp.message(AdminAddBalance.user_id)
async def admin_add_balance_uid(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    if not (message.text or "").isdigit():
        await message.answer("Нужно число (ID пользователя)")
        return
    await state.update_data(user_id=int(message.text))
    await message.answer(f"Сколько {CAKE} начислить?")
    await state.set_state(AdminAddBalance.amount)


@dp.message(AdminAddBalance.amount)
async def admin_add_balance_amount(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    if not (message.text or "").isdigit():
        await message.answer("Нужно число")
        return

    data = await state.get_data()
    uid = int(data["user_id"])
    delta = int(message.text)

    ensure_user(uid)
    add_balance(uid, delta)

    await message.answer(
        f"✅ Начислено пользователю {uid}: +{delta} {CAKE}\n"
        f"Теперь баланс: {get_balance(uid)} {CAKE}",
        reply_markup=admin_panel_kb()
    )
    await state.clear()


@dp.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    await call.message.answer(
        "📣 Напишите *текст* для рассылки всем пользователям.\n\n"
        "Чтобы отменить — отправьте /cancel",
        parse_mode="Markdown"
    )
    await state.set_state(AdminBroadcast.text)


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    ensure_user(message.from_user.id)
    await message.answer("Отменено ✅", reply_markup=main_menu(message.from_user.id))


@dp.message(AdminBroadcast.text)
async def do_broadcast(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    text = message.text
    users = load_users()
    user_ids = list(users.keys())

    sent, failed = 0, 0
    for uid_str in user_ids:
        try:
            await bot.send_message(int(uid_str), text)
            sent += 1
        except Exception:
            failed += 1

    await message.answer(
        f"✅ Рассылка завершена.\n"
        f"Отправлено: {sent}\n"
        f"Ошибок: {failed}",
        reply_markup=admin_panel_kb()
    )
    await state.clear()


# =========================================================
#                    ЗАПУСК
# =========================================================
async def main():
    global BOT_USERNAME
    ensure_storage()

    me = await bot.get_me()
    BOT_USERNAME = me.username

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
