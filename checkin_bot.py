import asyncio
import os
from telegram import Bot
from dotenv import load_dotenv


load_dotenv()
BOT_TOKEN = os.environ["CHECKIN_BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"] 

DAY_TEXT = (
    "Rate your day overall?\n\n"
)
WORK_TEXT = (
    " How much did you remember Allah today?\n\n"
)

async def main():
    async with Bot(token=BOT_TOKEN) as bot:
        await bot.send_message(chat_id=CHAT_ID, text=DAY_TEXT)
        await bot.send_message(chat_id=CHAT_ID, text=WORK_TEXT)


if __name__ == "__main__":
    asyncio.run(main())