import logging
import datetime
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram import Update
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

# Авторизация Google Calendar
def authenticate_google():
    flow = InstalledAppFlow.from_client_secrets_file(
        'client_secret.json', ['https://www.googleapis.com/auth/calendar']
    )
    creds = flow.run_local_server(port=0)
    service = build('calendar', 'v3', credentials=creds)
    return service

# обработчик /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я бот для удобного заполнения твоего Google календаря. Используй команду /add для добавления событий.")

# Создание события в Google Calendar
async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        text = update.message.text
        parts = text.split(' ', 3)

        if len(parts) < 4:
            await update.message.reply_text("Используйте формат: /add ДД.ММ.ГГГГ ЧЧ:ММ Название события")
            return

        _, date_str, time_str, summary = parts
        event_datetime = datetime.datetime.strptime(f"{date_str} {time_str}", "%d.%m.%Y %H:%M")

        event = {
            'summary': summary,
            'start': {'dateTime': event_datetime.isoformat(), 'timeZone': 'Europe/Berlin'},
            'end': {'dateTime': (event_datetime + datetime.timedelta(hours=1)).isoformat(), 'timeZone': 'Europe/Berlin'},
        }

        service = authenticate_google()
        service.events().insert(calendarId='primary', body=event).execute()

        await update.message.reply_text(f"✅ Событие '{summary}' добавлено в Google Календарь.")

    except Exception as e:
        logging.error(e)
        await update.message.reply_text("Ошибка при добавлении события. Проверьте формат ввода.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Чтобы добавить событие, отправь: /add ДД.ММ.ГГГГ ЧЧ:ММ Название события")

if __name__ == '__main__':
    app = ApplicationBuilder().token(open('token.txt').read().strip()).build()

    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('add', add))
    app.add_handler(CommandHandler('help', help_command))

    app.run_polling()
