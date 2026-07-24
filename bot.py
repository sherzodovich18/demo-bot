# -*- coding: utf-8 -*-
"""
=====================================================
 DEMO SAVDO BOTI — restoran/do'kon uchun buyurtma boti
=====================================================
Bu bot nima qiladi:
  1. Mijoz /start bosadi -> menyu chiqadi
  2. Menyuda taomlar RASMLAR bilan ko'rinadi
  3. Taom tanlaydi -> savatchaga qo'shiladi
  4. "Buyurtma berish" -> telefon raqam so'raydi
  5. Yetkazish manzilini so'raydi (lokatsiya yoki matn)
  6. Mijoz buyurtmani tasdiqlaydi
  7. Buyurtma SIZGA (admin) Telegram orqali keladi

Ishga tushirish:
  Terminalda:  python bot.py
=====================================================
"""

import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery,
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    InputMediaPhoto,
)

# ============ SOZLAMALAR ============
# Token va ID .env faylidan yoki Railway environment variables dan o'qiladi
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")   # @BotFather dan olingan token
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))  # O'z Telegram ID'ingiz

# ============ MENYU (mahsulotlar ro'yxati + rasmlar) ============
# Haqiqiy mijozda: nomi, narx va rasm manzilini mijoznikiga almashtirasiz
MENU = {
    "lavash": {"nomi": "Lavash",         "narx": 25000, "rasm": "https://images.unsplash.com/photo-1529006557810-274b9b2fc783?w=400"},
    "burger": {"nomi": "Gamburger",      "narx": 22000, "rasm": "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=400"},
    "pitsa":  {"nomi": "Pitsa (kichik)", "narx": 55000, "rasm": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400"},
    "hotdog": {"nomi": "Xot-dog",        "narx": 15000, "rasm": "https://images.unsplash.com/photo-1612392062631-94dd858cba88?w=400"},
    "fri":    {"nomi": "Kartoshka fri",  "narx": 14000, "rasm": "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=400"},
    "cola":   {"nomi": "Coca-Cola 0.5l", "narx": 8000,  "rasm": "https://images.unsplash.com/photo-1554866585-cd94860890b7?w=400"},
    "choy":   {"nomi": "Ko'k choy",      "narx": 5000,  "rasm": "https://images.unsplash.com/photo-1544787219-7f47ccb76574?w=400"},
}

# Savatchalar xotirada saqlanadi: {foydalanuvchi_id: {mahsulot_id: soni}}
savatchalar = {}

# Buyurtma jarayoni holatlari
class Buyurtma(StatesGroup):
    telefon = State()      # telefon kiritishni kutish
    manzil = State()       # manzil kiritishni kutish
    tasdiqlash = State()   # tasdiqlash tugmasini kutish

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# ---------- Yordamchi funksiyalar ----------

def asosiy_menyu() -> ReplyKeyboardMarkup:
    """Pastdagi asosiy tugmalar: Menyu, Savatcha, Aloqa."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍔 Menyu"), KeyboardButton(text="🛒 Savatcha")],
            [KeyboardButton(text="📞 Aloqa")],
        ],
        resize_keyboard=True,
    )


def menyu_tugmalari() -> InlineKeyboardMarkup:
    """Har bir taom uchun 'qo'shish' tugmasi."""
    tugmalar = [
        [InlineKeyboardButton(
            text=f"➕ {m['nomi']} — {m['narx']:,} so'm".replace(",", " "),
            callback_data=f"qoshish:{mid}",
        )]
        for mid, m in MENU.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=tugmalar)


def savatcha_matni(user_id: int):
    """Savatchadagi mahsulotlar ro'yxati va umumiy summa."""
    savat = savatchalar.get(user_id, {})
    if not savat:
        return "🛒 Savatchangiz bo'sh.", 0
    qatorlar, jami = [], 0
    for mid, soni in savat.items():
        m = MENU[mid]
        summa = m["narx"] * soni
        jami += summa
        qatorlar.append(f"• {m['nomi']} × {soni} = {summa:,} so'm".replace(",", " "))
    qatorlar.append(f"\n💰 Jami: {jami:,} so'm".replace(",", " "))
    return "\n".join(qatorlar), jami


# ---------- Komandalar va tugmalar ----------

@dp.message(CommandStart())
async def start(msg: Message):
    """Mijoz /start yozganda ishlaydi."""
    await msg.answer(
        "Assalomu alaykum! 👋\n"
        "Bizning botga xush kelibsiz. Buyurtma berish uchun menyudan tanlang 👇",
        reply_markup=asosiy_menyu(),
    )


@dp.message(F.text == "🍔 Menyu")
async def menyu(msg: Message):
    """'Menyu' bosilganda taomlarni RASMLAR bilan albom qilib yuboradi."""
    albom = [
        InputMediaPhoto(
            media=m["rasm"],
            caption=f"{m['nomi']} — {m['narx']:,} so'm".replace(",", " "),
        )
        for m in MENU.values()
    ]
    await msg.answer_media_group(media=albom)
    await msg.answer(
        "Taomni savatchaga qo'shish uchun tugmasini bosing 👇",
        reply_markup=menyu_tugmalari(),
    )


@dp.callback_query(F.data.startswith("qoshish:"))
async def savatga_qoshish(call: CallbackQuery):
    """Taom tugmasi bosilganda savatchaga qo'shadi."""
    mid = call.data.split(":")[1]
    savat = savatchalar.setdefault(call.from_user.id, {})
    savat[mid] = savat.get(mid, 0) + 1
    nomi = MENU[mid]["nomi"]
    await call.answer(f"✅ {nomi} savatchaga qo'shildi!", show_alert=False)


@dp.message(F.text == "🛒 Savatcha")
async def savatcha(msg: Message):
    """'Savatcha' bosilganda savatni ko'rsatadi."""
    matn, jami = savatcha_matni(msg.from_user.id)
    tugmalar = None
    if jami > 0:
        tugmalar = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="buyurtma"),
            InlineKeyboardButton(text="🗑 Tozalash", callback_data="tozalash"),
        ]])
    await msg.answer(matn, reply_markup=tugmalar)


@dp.callback_query(F.data == "tozalash")
async def tozalash(call: CallbackQuery):
    """Savatchani bo'shatadi."""
    savatchalar.pop(call.from_user.id, None)
    await call.message.edit_text("🗑 Savatcha tozalandi.")
    await call.answer()


@dp.message(F.text == "📞 Aloqa")
async def aloqa(msg: Message):
    await msg.answer(
        "📍 Manzil: Toshkent sh., Amir Temur shoh ko'chasi, 1-uy\n"
        "📞 Telefon: +998 90 123 45 67\n"
        "🕐 Ish vaqti: 09:00 – 23:00"
    )


# ---------- Buyurtma jarayoni (3 qadam) ----------

@dp.callback_query(F.data == "buyurtma")
async def buyurtma_boshlash(call: CallbackQuery, state: FSMContext):
    """1-qadam: telefon raqam so'raydi."""
    await state.set_state(Buyurtma.telefon)
    tugma = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )
    await call.message.answer(
        "Telefon raqamingizni yuboring (tugmani bosing yoki yozing) 👇",
        reply_markup=tugma,
    )
    await call.answer()


@dp.message(Buyurtma.telefon)
async def telefon_qabul(msg: Message, state: FSMContext):
    """2-qadam: telefonni saqlab, yetkazish manzilini so'raydi."""
    telefon = msg.contact.phone_number if msg.contact else msg.text
    await state.update_data(telefon=telefon)
    await state.set_state(Buyurtma.manzil)
    tugma = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )
    await msg.answer(
        "Yetkazib berish manzilini yozing yoki lokatsiya yuboring 👇",
        reply_markup=tugma,
    )


@dp.message(Buyurtma.manzil)
async def manzil_qabul(msg: Message, state: FSMContext):
    """3-qadam: manzilni saqlab, yakuniy tasdiqlash oynasini chiqaradi."""
    if msg.location:
        await state.update_data(
            manzil_turi="lok",
            lat=msg.location.latitude,
            lon=msg.location.longitude,
        )
        manzil_txt = "lokatsiya yuborildi ✔"
    else:
        await state.update_data(manzil_turi="matn", manzil=msg.text)
        manzil_txt = msg.text

    data = await state.get_data()
    matn, jami = savatcha_matni(msg.from_user.id)
    await state.set_state(Buyurtma.tasdiqlash)
    tugmalar = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="tasdiq"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="bekor"),
    ]])
    await msg.answer(
        "📋 Buyurtmangizni tekshiring:\n\n"
        f"{matn}\n\n"
        f"📱 Telefon: {data['telefon']}\n"
        f"📍 Manzil: {manzil_txt}",
        reply_markup=tugmalar,
    )


@dp.callback_query(F.data == "tasdiq", Buyurtma.tasdiqlash)
async def tasdiqlash(call: CallbackQuery, state: FSMContext):
    """Tasdiqlanganda buyurtmani adminga yuboradi."""
    data = await state.get_data()
    matn, jami = savatcha_matni(call.from_user.id)

    # 1) Agar lokatsiya bo'lsa — avval xaritani yuboramiz
    if data["manzil_turi"] == "lok":
        await bot.send_location(ADMIN_ID, latitude=data["lat"], longitude=data["lon"])
        manzil_txt = "lokatsiya (yuqoridagi xabar)"
    else:
        manzil_txt = data["manzil"]

    # 2) Buyurtma matnini adminga yuboramiz
    await bot.send_message(
        ADMIN_ID,
        "🆕 YANGI BUYURTMA!\n\n"
        f"👤 Mijoz: {call.from_user.full_name}\n"
        f"📱 Telefon: {data['telefon']}\n"
        f"📍 Manzil: {manzil_txt}\n\n"
        f"{matn}",
    )

    # 3) Mijozga tasdiq xabari
    await call.message.edit_text(
        "✅ Buyurtmangiz qabul qilindi!\n"
        "Tez orada operatorimiz siz bilan bog'lanadi. Rahmat! 😊"
    )
    await call.message.answer("Yana biror narsa buyurtma qilasizmi? 👇", reply_markup=asosiy_menyu())

    # 4) Savatchani tozalash va holatni tugatish
    savatchalar.pop(call.from_user.id, None)
    await state.clear()
    await call.answer()


@dp.callback_query(F.data == "bekor", Buyurtma.tasdiqlash)
async def bekor_qilish(call: CallbackQuery, state: FSMContext):
    """Buyurtmani bekor qiladi (savatcha saqlanib qoladi)."""
    await state.clear()
    await call.message.edit_text("❌ Buyurtma bekor qilindi.")
    await call.message.answer("Asosiy menyu:", reply_markup=asosiy_menyu())
    await call.answer()


# ---------- Botni ishga tushirish ----------

async def main():
    print("Bot ishga tushdi... To'xtatish uchun Ctrl+C bosing.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
