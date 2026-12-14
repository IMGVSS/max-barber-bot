import asyncio
import os
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

bot = Bot(token=TOKEN)
dp = Dispatcher()

SERVICES = {
    "Мужская стрижка": 1000,
    "Стрижка + борода": 1500,
    "Оформление бороды": 700,
    "Детская стрижка": 800,
    "Камуфляж седины": 900,
}

TIMES = ["10:00", "11:00", "12:00", "13:00", "14:00", "15:00",
         "16:00", "17:00", "18:00", "19:00"]

CONTACTS_TEXT = (
    "Контакты MAX BARBER:\n\n"
    "Телефон: +7 900 000-00-00\n"
    "Telegram: @max_barber_demo"
)

ADDRESS_TEXT = (
    "Адрес: г. Ставрополь, ул. Примерная, 1\n\n"
    "Часы работы:\n"
    "Пн-Сб: 10:00-20:00\n"
    "Вс: выходной"
)

HELP_TEXT = (
    "Что умеет бот:\n\n"
    "Услуги и цены: список услуг\n"
    "Записаться: запись в несколько шагов\n"
    "Контакты и Адрес: как нас найти\n\n"
    "Команда /start возвращает в главное меню."
)


def day_options():
    """Три ближайших дня в виде текста для кнопок."""
    names = ["Сегодня", "Завтра", "Послезавтра"]
    today = datetime.now()
    return [
        f"{name} ({(today + timedelta(days=i)).strftime('%d.%m')})"
        for i, name in enumerate(names)
    ]


main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Услуги и цены"), KeyboardButton(text="Записаться")],
        [KeyboardButton(text="Контакты"), KeyboardButton(text="Адрес и часы работы")],
    ],
    resize_keyboard=True,
)

services_menu = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text=name)] for name in SERVICES]
    + [[KeyboardButton(text="Отмена")]],
    resize_keyboard=True,
)

cancel_menu = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Отмена")]],
    resize_keyboard=True,
)


def days_menu():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=d)] for d in day_options()]
        + [[KeyboardButton(text="Отмена")]],
        resize_keyboard=True,
    )


def times_menu():
    rows = [
        [KeyboardButton(text=t) for t in TIMES[i:i + 3]]
        for i in range(0, len(TIMES), 3)
    ]
    rows.append([KeyboardButton(text="Отмена")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


class Booking(StatesGroup):
    service = State()
    name = State()
    day = State()
    time = State()


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Это MAX BARBER BOT.\nВыберите, что вас интересует:",
        reply_markup=main_menu,
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(HELP_TEXT)


@dp.message(Command("id"))
async def show_id(message: Message):
    await message.answer(f"Ваш ID: {message.from_user.id}")


@dp.message(F.text == "Отмена")
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Запись отменена.", reply_markup=main_menu)


@dp.message(F.text == "Услуги и цены")
async def services(message: Message):
    lines = [f"{name}: {price} ₽" for name, price in SERVICES.items()]
    await message.answer("Наши услуги:\n\n" + "\n".join(lines))


@dp.message(F.text == "Контакты")
async def contacts(message: Message):
    await message.answer(CONTACTS_TEXT)


@dp.message(F.text == "Адрес и часы работы")
async def address(message: Message):
    await message.answer(ADDRESS_TEXT)


@dp.message(F.text == "Записаться")
async def booking_start(message: Message, state: FSMContext):
    await state.set_state(Booking.service)
    await message.answer("Выберите услугу:", reply_markup=services_menu)


@dp.message(Booking.service, F.text.in_(list(SERVICES)))
async def booking_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await state.set_state(Booking.name)
    await message.answer("Как вас зовут?", reply_markup=cancel_menu)


@dp.message(Booking.service)
async def booking_service_wrong(message: Message):
    await message.answer("Пожалуйста, выберите услугу кнопкой ниже.")


@dp.message(Booking.name)
async def booking_name(message: Message, state: FSMContext):
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 30 or name.startswith("/"):
        await message.answer("Напишите имя текстом, от 2 до 30 символов.")
        return
    await state.update_data(name=name)
    await state.set_state(Booking.day)
    await message.answer("Выберите день:", reply_markup=days_menu())


@dp.message(Booking.day)
async def booking_day(message: Message, state: FSMContext):
    if message.text not in day_options():
        await message.answer("Пожалуйста, выберите день кнопкой ниже.")
        return
    await state.update_data(day=message.text)
    await state.set_state(Booking.time)
    await message.answer("Выберите время:", reply_markup=times_menu())


@dp.message(Booking.time)
async def booking_time(message: Message, state: FSMContext):
    if message.text not in TIMES:
        await message.answer("Пожалуйста, выберите время кнопкой ниже.")
        return

    data = await state.get_data()
    await state.clear()
    price = SERVICES[data["service"]]
    text = (
        f"Услуга: {data['service']} ({price} ₽)\n"
        f"Имя: {data['name']}\n"
        f"День: {data['day']}\n"
        f"Время: {message.text}"
    )

    await message.answer(
        "Заявка принята!\n\n" + text + "\n\nМастер свяжется с вами.",
        reply_markup=main_menu,
    )

    if OWNER_ID:
        try:
            await bot.send_message(OWNER_ID, "Новая заявка!\n\n" + text)
        except Exception as error:
            print("Не удалось отправить заявку владельцу:", error)


async def main():
    await dp.start_polling(bot)


asyncio.run(main())