import logging
import os
import json
import sqlite3
import requests
from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage

# BOT SOZLAMALARI
API_TOKEN = os.environ.get("API_TOKEN", "").strip()
if not API_TOKEN:
    raise RuntimeError('Set API_TOKEN in the environment before starting the bot.')
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
BASE_URL = "https://api.uzautotrailer.uz"
API_URL = f"{BASE_URL}/products"
WEBAPP_URL = "https://uzautotrailer.uz/uatbot/"

# CPANEL UCHUN TO'LIQ YO'L
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "users.db"))

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

class OrderState(StatesGroup):
    waiting_for_phone = State()

# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, lang TEXT)''')
    conn.commit()
    conn.close()

def set_lang(user_id, lang):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO users (user_id, lang) VALUES (?, ?)', (user_id, lang))
    conn.commit()
    conn.close()

def get_lang(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT lang FROM users WHERE user_id = ?', (user_id,))
    res = cursor.fetchone()
    conn.close()
    return res[0] if res else None

# --- MATNLAR ---
TEXTS = {
    'uz': {
        'main_menu': "Asosiy menyu",
        'open_app': "🛍 Katalog ilovasi",
        'products': "🚛 Mahsulotlar",
        'contact': "📞 Aloqa va Manzil",
        'lang': "🌐 Tilni o'zgartirish",
        'choose_cat': "Kategoriyani tanlang:",
        'wait': "Yuklanmoqda...",
        'address': (
            "<b>Bizning kontaktlar:</b>\n"
            "📞 +998 71 202 32 23\n"
            "📞 +998 71 202 88 66\n\n"
            "🏢 <b>Bosh ofis:</b>\nToshkent sh., Mirzo Ulug'bek ko'chasi, 30-uy.\n"
            "🗺 <a href='https://yandex.uz/maps/org/uzautotrailer/234745806070/?ll=69.319757%2C41.319400&z=16'>Bosh ofis (Yandex xarita)</a>\n\n"
            "🏭 <b>Ishlab chiqarish:</b>\nSamarqand vil., Jomboy tum., Jomboy sh., Toshkent ko'ch., 2-uy.\n"
            "🗺 <a href='https://yandex.uz/maps/193843/jambay/?ll=67.075183%2C39.690080&mode=poi&poi%5Bpoint%5D=67.072574%2C39.689772&poi%5Buri%5D=ymapsbm1%3A%2F%2Forg%3Foid%3D242429445745&z=17.2'>Ishlab chiqarish (Yandex xarita)</a>"
        ),
        'choose_lang': "Tilni tanlang:",
        'price': "Narxi",
        'order_btn': "📝 Ariza qoldirish",
        'back_btn': "⬅️ Orqaga",
        'ask_phone': "Iltimos, pastdagi tugmani bosib telefon raqamingizni yuboring yoki raqamni yozing (Masalan: +998901234567):",
        'phone_btn': "📱 Telefon raqamni yuborish",
        'order_success': "Rahmat! Arizangiz qabul qilindi, mutaxassislarimiz tez orada bog'lanishadi.",
        'invalid_product': "Bu mahsulot topilmadi yoki hozir sotuvda emas. Katalogdan qaytadan tanlang.",
        'app_error': "Arizani qayta yuborib ko‘ring. Muammo davom etsa, botdagi mahsulotlar bo‘limidan foydalaning."
    },
    'ru': {
        'main_menu': "Главное меню",
        'open_app': "🛍 Каталог",
        'products': "🚛 Продукция UAT",
        'contact': "📞 Контакты и Адрес",
        'lang': "🌐 Изменить язык",
        'choose_cat': "Выберите категорию:",
        'wait': "Загрузка...",
        'address': (
            "<b>Наши контакты:</b>\n"
            "📞 +998 71 202 32 23\n"
            "📞 +998 71 202 88 66\n\n"
            "🏢 <b>Головной офис:</b>\nг. Ташкент, ул. Mirzo-Ulug'beka, 30.\n"
            "🗺 <a href='https://yandex.uz/maps/org/uzautotrailer/234745806070/?ll=69.319757%2C41.319400&z=16'>Головной офис (Яндекс карта)</a>\n\n"
            "🏭 <b>Производство:</b>\nСамаркандская обл., Жамбайский р-н, г. Жамбай, ул. Ташкентская, 2.\n"
            "🗺 <a href='https://yandex.uz/maps/193843/jambay/?ll=67.075183%2C39.690080&mode=poi&poi%5Bpoint%5D=67.072574%2C39.689772&poi%5Buri%5D=ymapsbm1%3A%2F%2Forg%3Foid%3D242429445745&z=17.2'>Производство (Яндекс карта)</a>"
        ),
        'choose_lang': "Выберите язык:",
        'price': "Цена",
        'order_btn': "📝 Оставить заявку",
        'back_btn': "⬅️ Назад",
        'ask_phone': "Пожалуйста, отправьте ваш номер телефона через кнопку или напишите вручную (Например: +998901234567):",
        'phone_btn': "📱 Отправить номер телефона",
        'order_success': "Спасибо! Заявка принята, наши специалисты свяжутся с вами в ближайшее время.",
        'invalid_product': "Товар не найден или сейчас недоступен. Выберите его ещё раз в каталоге.",
        'app_error': "Попробуйте отправить заявку ещё раз. Если проблема повторится, откройте раздел продукции в боте."
    }
}

# --- YORDAMCHI FUNKSIYALAR ---
def get_main_keyboard(lang):
    t = TEXTS[lang]
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2).add(t['products'], t['contact'], t['lang'])
    keyboard.add(KeyboardButton(text=t['open_app'], web_app=WebAppInfo(url=WEBAPP_URL)))
    return keyboard

def get_phone_keyboard(lang):
    return ReplyKeyboardMarkup(resize_keyboard=True).add(KeyboardButton(TEXTS[lang]['phone_btn'], request_contact=True))

def format_specs(product, lang):
    specs = product.get('techSpecs', [])
    if not specs: return ""
    sections = {}
    for s in specs:
        sec_name = s['section'].get(f'title{lang.capitalize()}') or s['section'].get('titleRu')
        if sec_name not in sections: sections[sec_name] = []
        key = s.get(f'key{lang.capitalize()}') or s.get('keyRu')
        val = s.get(f'val{lang.capitalize()}') or s.get('valRu')
        if key and val: sections[sec_name].append(f"<b>{key}:</b> {val}")
    res = ""
    for sec, items in sections.items():
        res += f"\n<b>{sec}:</b>\n" + "\n".join(items) + "\n"
    return res

async def show_categories(chat_id, lang):
    try:
        r = requests.get(API_URL, timeout=10).json()
        active_products = [p for p in r if p.get('isActive') == True]
        categories = {}
        for p in active_products:
            cat = p.get('category')
            if cat: categories[cat.get('id')] = cat.get(f'title{lang.capitalize()}') or cat.get('titleRu')
        
        kb = InlineKeyboardMarkup(row_width=2)
        buttons = [InlineKeyboardButton(text=v, callback_data=f"cat_{k}") for k, v in categories.items()]
        kb.add(*buttons)
        await bot.send_message(chat_id, TEXTS[lang]['choose_cat'], reply_markup=kb)
    except Exception as e:
        await bot.send_message(chat_id, f"Error: {e}")

# --- HANDLERLAR ---

@dp.message_handler(commands=['start'])
async def cmd_start(message: types.Message):
    init_db()
    lang = get_lang(message.from_user.id)
    if not lang:
        await message.answer("Tilni tanlang / Выберите язык:", reply_markup=ReplyKeyboardMarkup(resize_keyboard=True).add("O'zbekcha 🇺🇿", "Русский 🇷🇺"))
    else:
        await message.answer(TEXTS[lang]['main_menu'], reply_markup=get_main_keyboard(lang))

@dp.message_handler(lambda m: m.text in ["O'zbekcha 🇺🇿", "Русский 🇷🇺"])
async def set_user_lang(message: types.Message):
    lang = 'uz' if "O'zbekcha" in message.text else 'ru'
    set_lang(message.from_user.id, lang)
    await message.answer(TEXTS[lang]['main_menu'], reply_markup=get_main_keyboard(lang))

# 1. RAQAMNI QABUL QILISH (ENG TEPADA TURISHI SHART!)
@dp.message_handler(state=OrderState.waiting_for_phone, content_types=['contact', 'text'])
async def get_phone_number(message: types.Message, state: FSMContext):
    lang = get_lang(message.from_user.id)
    # Agarda foydalanuvchi kontakt yuborsa yoki matn ko'rinishida yozsa ham qabul qiladi
    phone = message.contact.phone_number if message.contact else message.text
    data = await state.get_data()
    product_name = data.get('product_name')

    admin_msg = f"🆕 <b>Yangi ariza (bot)</b>\n━━━━━━━━━━━━━━━\n" \
                f"👤 <b>Mijoz:</b> <a href='tg://user?id={message.from_user.id}'>{message.from_user.full_name}</a>\n" \
                f"📞 <b>Tel:</b> <code>{phone}</code>\n" \
                f"🚛 <b>Mahsulot:</b> {product_name}\n" \
                f"━━━━━━━━━━━━━━━"
    
    try:
        await bot.send_message(ADMIN_ID, admin_msg, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Kanalga yuborishda xato: {e}")

    await message.answer(TEXTS[lang]['order_success'], reply_markup=get_main_keyboard(lang))
    await state.finish()

# 2. MINI APP'DAN KELGAN MAHSULOT TANLOVI
@dp.message_handler(content_types=['web_app_data'])
async def handle_web_app_data(message: types.Message, state: FSMContext):
    lang = get_lang(message.from_user.id) or 'uz'
    try:
        app_data = json.loads(message.web_app_data.data)
        if not isinstance(app_data, dict) or app_data.get('action') != 'order':
            return

        product_id = str(app_data.get('product_id', '')).strip()
        if not product_id or len(product_id) > 80:
            await message.answer(TEXTS[lang]['invalid_product'])
            return

        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
        products = response.json()
        product = next(
            (item for item in products if str(item.get('id')) == product_id and item.get('isActive') is True),
            None,
        )
        if not product:
            await message.answer(TEXTS[lang]['invalid_product'])
            return

        product_name = product.get(f"title{lang.capitalize()}") or product.get('titleRu') or 'Mahsulot'
        await state.update_data(product_name=product_name)
        await OrderState.waiting_for_phone.set()
        await message.answer(TEXTS[lang]['ask_phone'], reply_markup=get_phone_keyboard(lang))
    except Exception:
        logging.exception("Mini App arizasini qabul qilishda xato")
        await message.answer(TEXTS[lang]['app_error'])

# 3. ASOSIY MENYU (FAQAT ARIZA JARAYONIDA BO'LMAGANDA ISHLAYDI)
@dp.message_handler(lambda m: get_lang(m.from_user.id) is not None)
async def main_logic(message: types.Message):
    lang = get_lang(message.from_user.id)
    t = TEXTS[lang]
    if message.text == t['products']:
        await show_categories(message.chat.id, lang)
    elif message.text == t['contact']:
        await message.answer(t['address'], parse_mode="HTML", disable_web_page_preview=True)
    elif message.text == t['lang']:
        await message.answer(t['choose_lang'], reply_markup=ReplyKeyboardMarkup(resize_keyboard=True).add("O'zbekcha 🇺🇿", "Русский 🇷🇺"))

# --- CALLBACKS ---
@dp.callback_query_handler(lambda c: c.data.startswith('cat_'))
async def process_category_view(callback_query: types.CallbackQuery):
    lang = get_lang(callback_query.from_user.id)
    parts = callback_query.data.split('_')
    cat_id = parts[1]
    if len(parts) > 2:
        try: await bot.delete_message(callback_query.message.chat.id, int(parts[2]))
        except: pass
    r = requests.get(API_URL).json()
    products = [p for p in r if p.get('categoryId') == cat_id and p.get('isActive') == True]
    kb = InlineKeyboardMarkup(row_width=1)
    for p in products:
        kb.add(InlineKeyboardButton(text=p.get(f'title{lang.capitalize()}') or p.get('titleRu'), callback_data=f"prod_{p['id']}"))
    kb.row(InlineKeyboardButton(text=TEXTS[lang]['back_btn'], callback_data="back_to_cats"))
    await bot.edit_message_text(TEXTS[lang]['products'], callback_query.message.chat.id, callback_query.message.message_id, reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data == "back_to_cats")
async def back_to_cats(callback_query: types.CallbackQuery):
    lang = get_lang(callback_query.from_user.id)
    await bot.delete_message(callback_query.message.chat.id, callback_query.message.message_id)
    await show_categories(callback_query.message.chat.id, lang)

@dp.callback_query_handler(lambda c: c.data.startswith('prod_'))
async def process_product_view(callback_query: types.CallbackQuery):
    lang = get_lang(callback_query.from_user.id)
    product_id = callback_query.data.split('_')[1]
    r = requests.get(API_URL).json()
    p = next((item for item in r if item["id"] == product_id), None)
    if p:
        await bot.delete_message(callback_query.message.chat.id, callback_query.message.message_id)
        photo_msg = await bot.send_photo(callback_query.message.chat.id, photo=BASE_URL + p.get('image', ''))
        full_text = f"<b>{p.get(f'title{lang.capitalize()}') or p.get('titleRu')}</b>\n" + format_specs(p, lang)
        full_text += f"\n💰 <b>{TEXTS[lang]['price']}:</b> {p.get('price', '---')} sum\n\n{TEXTS[lang]['address']}"
        kb = InlineKeyboardMarkup(row_width=1).add(
            InlineKeyboardButton(TEXTS[lang]['order_btn'], callback_data=f"order_{product_id}"),
            InlineKeyboardButton(TEXTS[lang]['back_btn'], callback_data=f"cat_{p.get('categoryId')}_{photo_msg.message_id}")
        )
        await bot.send_message(callback_query.message.chat.id, text=full_text, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)

@dp.callback_query_handler(lambda c: c.data.startswith('order_'), state="*")
async def process_order(callback_query: types.CallbackQuery, state: FSMContext):
    lang = get_lang(callback_query.from_user.id)
    product_id = callback_query.data.split('_')[1]
    r = requests.get(API_URL).json()
    p = next((i for i in r if i["id"] == product_id), None)
    await state.update_data(product_name=p.get('titleRu', "Noma'lum"))
    await OrderState.waiting_for_phone.set()
    await bot.send_message(callback_query.message.chat.id, TEXTS[lang]['ask_phone'], reply_markup=get_phone_keyboard(lang))
    await callback_query.answer()

if __name__ == '__main__':
    init_db()
    executor.start_polling(dp, skip_updates=True)
