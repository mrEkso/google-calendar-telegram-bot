import os
import pickle
import logging
import datetime
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters, CallbackQueryHandler
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

# Авторизация Google Calendar с использованием сохраненных токенов
def authenticate_google():
    creds = None
    # Файл токенов
    token_file = 'token.pickle'
    # Проверка, существуют ли сохраненные токены
    if os.path.exists(token_file):
        with open(token_file, 'rb') as token:
            creds = pickle.load(token)
    # Если нет токенов, запрашиваем авторизацию
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', ['https://www.googleapis.com/auth/calendar']
            )
            creds = flow.run_local_server(port=0)

        # Сохраняем токены для повторного использования
        with open(token_file, 'wb') as token:
            pickle.dump(creds, token)

    # Возвращаем авторизованный сервис Google Calendar
    service = build('calendar', 'v3', credentials=creds)
    return service

# Временные переменные для отслеживания статуса процесса
user_data = {}

# Обработчик /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привіт! Я бот для зручного заповнення твого Google календаря. Вибери тип події:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Подорожування 🚌", callback_data='travel')],
            [InlineKeyboardButton("Подія", callback_data='event')]
        ])
    )

# Обработчик выбора типа события
async def handle_event_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    choice = query.data

    # Зберігаємо вибір користувача
    user_data[query.from_user.id] = {'type': choice, 'start_time': datetime.datetime.now()}

    if choice == 'event':
        await query.edit_message_text(
            "Ви вибрали захід. Тепер оберіть тип заходу:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Захід", callback_data='important')],
                [InlineKeyboardButton("Їжа", callback_data='meal')],
                [InlineKeyboardButton("Зал", callback_data='sport')],
                [InlineKeyboardButton("Home", callback_data='home')],
                [InlineKeyboardButton("Waste", callback_data='waste')]
            ])
        )
    elif choice == 'travel':
        # Автоматично встановлюємо назву подорожі як "🚌 Travel"
        user_data[query.from_user.id]['subtype'] = 'travel'
        user_data[query.from_user.id]['name'] = '🚌 Travel'
        user_data[query.from_user.id]['description'] = (f"This event was created by Google-Calendar-Helper-Bot."
                                                        f"\n\n{query.from_user.first_name} is traveling at this "
                                                        f"time and may not be available for calls or meetings. "
                                                        f"You may book over it, but we encourage you to find another "
                                                        f"time to avoid scheduling conflicts.")
        await query.edit_message_text(
            f"Подорожуємо 🚌....",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Закінчено", callback_data="finish_event")]
            ])
        )

# Мапа для зручних назв спортивних варіантів
sport_names = {
    'зал_соло': 'Зал | Соло',
    'зал_сауна': 'Зал | Соло, був в сауні',
    'зал_руслан': 'Зал | Руслан',
    'зал_максон': 'Зал | Максон',
    'зал_максон_руслан': 'Зал | Максон, Руслан'
}
# Обработчик выбора типа захода
async def handle_event_subtype(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    subtype = query.data

    user_data[query.from_user.id]['subtype'] = subtype
    # Формуємо повідомлення для вибору спорту
    if subtype == 'sport':
        with open('address.txt', 'r', encoding='utf-8') as f:
            user_data[update.callback_query.from_user.id]['address'] = f.read().strip()
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("Зал | Соло", callback_data="зал_соло")],
            [InlineKeyboardButton("Зал | Соло, був в сауні", callback_data="зал_сауна")],
            [InlineKeyboardButton("Зал | Руслан", callback_data="зал_руслан")],
            [InlineKeyboardButton("Зал | Максон", callback_data="зал_максон")],
            [InlineKeyboardButton("Зал | Максон, Руслан", callback_data="зал_максон_руслан")]
        ])
        await query.edit_message_text(f"Ви вибрали спорт: {subtype}. Виберіть варіант:\n\n"
                                      f"1. Зал | Соло\n2. Зал | Соло, був в сауні\n3. Зал | Руслан\n4. Зал | Максон \n5. Зал | Максон, Руслан\n\n"
                                      f"\n\nНапишіть кастомне ім'я, якщо потрібно.",
                                      reply_markup=markup)
    else:
        await query.edit_message_text(f"Ви обрали: {subtype}. Напишіть назву заходу:")

# Обработчик названия события
async def handle_event_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    event_name = update.message.text

    # Сохраняем название
    user_data[user_id]['name'] = event_name

    # Запрашиваем завершение с кнопкой "Закінчено"
    await update.message.reply_text(
        f"Тепер чекаю на завершення події. Коли все буде закінчено, натисніть кнопку 'Закінчено'.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Закінчено", callback_data="finish_event")]
        ])
    )

# Обработчик для выбора спортивного зала
async def handle_sport_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    sport_choice = query.data

    user_id = query.from_user.id
    user_data[user_id]['name'] =  sport_names.get(sport_choice, sport_choice)  # Сохраняем выбор спорта

    # Отправляем сообщение о выбранном спортивном зале с кнопкой "Закінчено"
    await query.edit_message_text(
        f"Ви вибрали: {user_data[user_id]['name']}."
        f"Тепер чекаю на завершення події. Коли все буде закінчено, натисніть кнопку 'Закінчено'.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Закінчено", callback_data="finish_event")]  # Кнопка "Закінчено"
        ])
    )


# Обработчик завершения події
async def handle_finish_event(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    # Перевіряємо, чи була натискнута кнопка "Закінчено"
    if query.data == "finish_event":
        await finish_event(update, context)


async def finish_event(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.callback_query.from_user.id  # Використовуємо callback_query для отримання id користувача

    if user_data.get(user_id) and user_data[user_id].get('name') and user_data[user_id].get('start_time'):
        event_name = user_data[user_id]['name']
        start_time = user_data[user_id]['start_time']  # час початку
        end_time = datetime.datetime.now()

        # Визначення кольору події
        event_type = user_data[user_id].get('subtype', '')
        color_id = 1  # За замовчуванням жовтий (для подорожей)

        # Призначення кольору в залежності від типу події
        if event_type == 'travel':
            color_id = 6  # Оранжевий для подорожей
        elif event_type == 'sport':
            color_id = 1  # Фіолетовий для спорту
        elif event_type == 'important':
            color_id = 11  # Червоний для важливих подій
        elif event_type == 'home':
            color_id = 9  # Темно-синій для домашніх процедур
        elif event_type == 'waste':
            color_id = 8  # Чорний для трати часу
        elif event_type == 'meal':
            color_id = 7  # Блакитний для їжі

        event = {
            'summary': event_name,
            'description': user_data[user_id].get('description', ''),
            'start': {'dateTime': start_time.isoformat(), 'timeZone': 'Europe/Berlin'},
            'end': {'dateTime': end_time.isoformat(), 'timeZone': 'Europe/Berlin'},
            'location': user_data[user_id].get('address', ''),
            'colorId': str(color_id)
        }

        # Добавляем событие в Google Calendar
        service = authenticate_google()
        service.events().insert(calendarId='primary', body=event).execute()

        await update.callback_query.message.reply_text(f"✅ Подію '{event_name}' додано в Google Календар.")

        # Очищаем данные пользователя
        del user_data[user_id]

        # Запрашиваем повторно выбор типа події
        await update.callback_query.message.reply_text(
            "Подія завершена. Виберіть нову подію:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Подорожування 🚌", callback_data='travel')],
                [InlineKeyboardButton("Подія", callback_data='event')]
            ])
        )
    else:
        await update.callback_query.message.reply_text("Помилка: не було вибрано подію чи час.")

# Основной запуск бота
if __name__ == '__main__':
    app = ApplicationBuilder().token(open('token.txt').read().strip()).build()

    # Обробник для /start
    app.add_handler(CommandHandler('start', start))
    # Обробник для вибору типу події
    app.add_handler(CallbackQueryHandler(handle_event_choice, pattern='^(event|travel)$'))
    # Обробник для введення назви події після вибору типу
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_event_name))
    # Обробник для завершення події через кнопку
    app.add_handler(CallbackQueryHandler(handle_finish_event, pattern='^finish_event$'))
    # Обробник для підкатегорій заходу
    app.add_handler(CallbackQueryHandler(handle_event_subtype, pattern='^(meal|sport|home|important|waste)$'))
    # Обробник для вибору спортивного залу
    app.add_handler(CallbackQueryHandler(handle_sport_choice, pattern='^(зал_соло|зал_сауна|зал_руслан|зал_максон|зал_максон_руслан)$'))

    app.run_polling()

    app.run_polling()
