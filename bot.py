import logging
import csv
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext, ConversationHandler

# Логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# Состояния диалога
NAME, PHONE, EMAIL, MENU = range(4)

# Клавиатура
main_menu_keyboard = [['Просмотреть данные', 'Начать заново']]
main_menu_markup = ReplyKeyboardMarkup(main_menu_keyboard, resize_keyboard=True, one_time_keyboard=True)

def start(update: Update, context: CallbackContext):
    update.message.reply_text("Привет! Я соберу ваши контакты.\nКак тебя зовут?")
    return NAME

def get_name(update: Update, context: CallbackContext):
    context.user_data['name'] = update.message.text
    keyboard = [[KeyboardButton("Отправить контакт", request_contact=True)]]
    update.message.reply_text("Отлично! Теперь отправь свой номер телефона.", 
                              reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True))
    return PHONE

def get_phone(update: Update, context: CallbackContext):
    contact = update.message.contact
    if contact:
        context.user_data['phone'] = contact.phone_number
    else:
        context.user_data['phone'] = update.message.text
    update.message.reply_text("Отлично! А теперь введи e-mail:")
    return EMAIL

def get_email(update: Update, context: CallbackContext):
    context.user_data['email'] = update.message.text
    # Сохраняем в CSV
    with open('contacts.csv', 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            update.message.from_user.id,
            update.message.from_user.username,
            context.user_data['name'],
            context.user_data['phone'],
            context.user_data['email'],
            datetime.now()
        ])
    update.message.reply_text("Спасибо! Ваши данные сохранены.", reply_markup=main_menu_markup)
    return MENU

def menu(update: Update, context: CallbackContext):
    text = update.message.text
    if text == 'Просмотреть данные':
        info = f"Имя: {context.user_data.get('name')}\n" \
               f"Телефон: {context.user_data.get('phone')}\n" \
               f"E-mail: {context.user_data.get('email')}"
        update.message.reply_text(info, reply_markup=main_menu_markup)
        return MENU
    elif text == 'Начать заново':
        update.message.reply_text("Начнем заново.\nКак тебя зовут?", reply_markup=None)
        return NAME
    else:
        update.message.reply_text("Пожалуйста, выбери вариант кнопкой.", reply_markup=main_menu_markup)
        return MENU

def cancel(update: Update, context: CallbackContext):
    update.message.reply_text("До свидания!")
    return ConversationHandler.END

def main():
    import os
    from dotenv import load_dotenv
    load_dotenv()
    TOKEN = os.getenv("BOT_TOKEN")

    updater = Updater(TOKEN)
    dp = updater.dispatcher

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            NAME: [MessageHandler(Filters.text & ~Filters.command, get_name)],
            PHONE: [MessageHandler(Filters.text | Filters.contact, get_phone)],
            EMAIL: [MessageHandler(Filters.text & ~Filters.command, get_email)],
            MENU: [MessageHandler(Filters.text & ~Filters.command, menu)]
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )

    dp.add_handler(conv_handler)
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
