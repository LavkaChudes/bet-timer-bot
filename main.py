# ==============================================================================
#                 ФАЙЛ: main.py
#   (Версия для всех пользователей, с надежным хранением и безопасностью)
# ==============================================================================

import os
import telebot
import schedule
import time
import threading
from datetime import datetime

# --- Безопасное получение секретных данных ---
API_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')

# --- Настройки ---
# Путь к "вечной флешке" на Render (Disk). В этой папке мы будем хранить данные.
DATA_DIR = '/var/data'
# Полный путь к нашему файлу со списком пользователей
USER_IDS_FILE = os.path.join(DATA_DIR, 'user_ids.txt')

TARGET_DATE = datetime(2025, 11, 13, 20, 0, 0)
DAILY_MESSAGE_TIME = "10:00"

# --- Логика работы с файлом пользователей ---

# Убедимся, что папка для хранения существует. Если нет - создадим ее.
os.makedirs(DATA_DIR, exist_ok=True)

def get_user_ids():
    """Читает ID пользователей из файла и возвращает их в виде набора (set)."""
    if not os.path.exists(USER_IDS_FILE):
        return set()
    with open(USER_IDS_FILE, 'r') as f:
        ids = {int(line.strip()) for line in f if line.strip()}
    return ids

def add_user_to_file(user_id):
    """Добавляет нового пользователя в файл, если его там еще нет."""
    current_ids = get_user_ids()
    if user_id not in current_ids:
        with open(USER_IDS_FILE, 'a') as f:
            f.write(str(user_id) + '\n')
        print(f"Новый пользователь добавлен: {user_id}")

# --- Основная логика бота ---

bot = telebot.TeleBot(API_TOKEN)

def get_remaining_time():
    """Возвращает отформатированную строку с оставшимся временем."""
    now = datetime.now()
    remaining = TARGET_DATE - now
    if remaining.total_seconds() <= 0:
        return "Пари уже закончилось!"
    days = remaining.days
    hours = remaining.seconds // 3600
    return f"Чтобы выиграть пари, осталось {days} д. и, {hours} ч."

def send_daily_update_to_all():
    """Отправляет ежедневное сообщение всем подписанным пользователям."""
    user_ids = get_user_ids()
    if not user_ids:
        print("Нет пользователей для рассылки.")
        return
        
    message_text = get_remaining_time()
    print(f"Начинаю рассылку для {len(user_ids)} пользователей...")
    
    for user_id in user_ids:
        try:
            bot.send_message(user_id, message_text)
        except Exception as e:
            # Если пользователь заблокировал бота, мы просто игнорируем ошибку и идем дальше
            print(f"Не удалось отправить сообщение пользователю {user_id}: {e}")
    
    print("Рассылка завершена.")

# --- Обработчики сообщений ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Приветствует и подписывает нового пользователя на рассылку."""
    user_id = message.chat.id
    add_user_to_file(user_id)
    bot.reply_to(message, "Привет! Теперь ты будешь получать ежедневные обновления о пари. Напиши мне что угодно, чтобы узнать, сколько времени осталось прямо сейчас.")

@bot.message_handler(func=lambda message: True)
def send_current_status(message):
    """Отвечает по запросу любому пользователю."""
    reply_text = get_remaining_time()
    bot.reply_to(message, reply_text)

# --- Запуск ---

schedule.every().day.at(DAILY_MESSAGE_TIME).do(send_daily_update_to_all)

def run_scheduler():
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    print("Бот запускается...")
    scheduler_thread = threading.Thread(target=run_scheduler)
    scheduler_thread.start()
    print("Бот запущен и готов к работе.")
    bot.infinity_polling()