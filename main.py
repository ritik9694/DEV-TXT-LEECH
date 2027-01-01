# 🔧 Standard Library
import os
import html
import re
import sys
import time
import json
import random
import string
import uuid
import shutil
import zipfile
import urllib
import subprocess
from datetime import datetime, timedelta
from base64 import b64encode, b64decode
from subprocess import getstatusoutput

# 🕒 Timezone
import pytz

# 📦 Third-party Libraries
import aiohttp
import aiofiles
import requests
import asyncio
import ffmpeg
import m3u8
import cloudscraper
import yt_dlp
import tgcrypto
from logs import logging
from bs4 import BeautifulSoup
from pytube import YouTube
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

# ⚙️ Pyrogram
from pyrogram import Client, filters, idle
from pyrogram.handlers import MessageHandler
from pyrogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from pyrogram.errors import (
    FloodWait,
    BadRequest,
    Unauthorized,
    SessionExpired,
    AuthKeyDuplicated,
    AuthKeyUnregistered,
    ChatAdminRequired,
    PeerIdInvalid,
    RPCError
)
from pyrogram.errors.exceptions.bad_request_400 import MessageNotModified

# 🧠 Bot Modules
import auth
import thanos as helper
from html_handler import html_handler
from thanos import *

from clean import register_clean_handler
from logs import logging
from utils import progress_bar
from vars import *
from pyromod import listen
from db import db

auto_flags = {}
auto_clicked = False
active_upload_jobs = set()

# Global variables
watermark = "/d"  # Default value
count = 0
userbot = None
timeout_duration = 300  # 5 minutes


# Initialize bot with random session
bot = Client(
    "ugx",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    workers=300,
    sleep_threshold=60,
    in_memory=True
)

# Register command handlers
register_clean_handler(bot)

@bot.on_message(filters.command("setlog") & filters.private)
async def set_log_channel_cmd(client: Client, message: Message):
    """Set log channel for the bot"""
    try:
        # Check if user is admin
        if not db.is_admin(message.from_user.id):
            await message.reply_text("⚠️ You are not authorized to use this command.")
            return

        # Get command arguments
        args = message.text.split()
        if len(args) != 2:
            await message.reply_text(
                "❌ Invalid format!\n\n"
                "Use: /setlog channel_id\n"
                "Example: /setlog -100123456789"
            )
            return

        try:
            channel_id = int(args[1])
        except ValueError:
            await message.reply_text("❌ Invalid channel ID. Please use a valid number.")
            return

        # Set the log channel without validation
        if db.set_log_channel(client.me.username, channel_id):
            await message.reply_text(
                "✅ Log channel set successfully!\n\n"
                f"Channel ID: {channel_id}\n"
                f"Bot: @{client.me.username}"
            )
        else:
            await message.reply_text("❌ Failed to set log channel. Please try again.")

    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

@bot.on_message(filters.command("getlog") & filters.private)
async def get_log_channel_cmd(client: Client, message: Message):
    """Get current log channel info"""
    try:
        # Check if user is admin
        if not db.is_admin(message.from_user.id):
            await message.reply_text("⚠️ You are not authorized to use this command.")
            return

        # Get log channel ID
        channel_id = db.get_log_channel(client.me.username)
        
        if channel_id:
            # Try to get channel info but don't worry if it fails
            try:
                channel = await client.get_chat(channel_id)
                channel_info = f"📢 Channel Name: {channel.title}\n"
            except:
                channel_info = ""
            
            await message.reply_text(
                f"**📋 Log Channel Info**\n\n"
                f"🤖 Bot: @{client.me.username}\n"
                f"{channel_info}"
                f"🆔 Channel ID: `{channel_id}`\n\n"
                "Use /setlog to change the log channel"
            )
        else:
            await message.reply_text(
                f"**📋 Log Channel Info**\n\n"
                f"🤖 Bot: @{client.me.username}\n"
                "❌ No log channel set\n\n"
                "Use /setlog to set a log channel"
            )

    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

# Re-register auth commands
bot.add_handler(MessageHandler(auth.add_user_cmd, filters.command("add") & filters.private))
bot.add_handler(MessageHandler(auth.remove_user_cmd, filters.command("remove") & filters.private))
bot.add_handler(MessageHandler(auth.list_users_cmd, filters.command("users") & filters.private))
bot.add_handler(MessageHandler(auth.my_plan_cmd, filters.command("plan") & filters.private))

cookies_file_path = os.getenv("cookies_file_path", "youtube_cookies.txt")
api_url = "http://master-api-v3.vercel.app/"
api_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNzkxOTMzNDE5NSIsInRnX3VzZXJuYW1lIjoi4p61IFtvZmZsaW5lXSIsImlhdCI6MTczODY5MjA3N30.SXzZ1MZcvMp5sGESj0hBKSghhxJ3k1GTWoBUbivUe1I"
cwtoken = "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJpYXQiOjE3NTExOTcwNjQsImNvbiI6eyJpc0FkbWluIjpmYWxzZSwiYXVzZXIiOiJVMFZ6TkdGU2NuQlZjR3h5TkZwV09FYzBURGxOZHowOSIsImlkIjoiVWtoeVRtWkhNbXRTV0RjeVJIcEJUVzExYUdkTlp6MDkiLCJmaXJzdF9uYW1lIjoiVWxadVFXaFBaMnAwSzJsclptVXpkbGxXT0djMlREWlRZVFZ5YzNwdldXNXhhVEpPWjFCWFYyd3pWVDA9IiwiZW1haWwiOiJWSGgyWjB0d2FUZFdUMVZYYmxoc2FsZFJSV2xrY0RWM2FGSkRSU3RzV0c5M1pDOW1hR0kxSzBOeVRUMD0iLCJwaG9uZSI6IldGcFZSSFZOVDJFeGNFdE9Oak4zUzJocmVrNHdRVDA5IiwiYXZhdGFyIjoiSzNWc2NTOHpTMHAwUW5sa2JrODNSRGx2ZWtOaVVUMDkiLCJyZWZlcnJhbF9jb2RlIjoiWkdzMlpUbFBORGw2Tm5OclMyVTRiRVIxTkVWb1FUMDkiLCJkZXZpY2VfdHlwZSI6ImFuZHJvaWQiLCJkZXZpY2VfdmVyc2lvbiI6IlEoQW5kcm9pZCAxMC4wKSIsImRldmljZV9tb2RlbCI6IlhpYW9taSBNMjAwN0oyMENJIiwicmVtb3RlX2FkZHIiOiI0NC4yMDIuMTkzLjIyMCJ9fQ.ONBsbnNwCQQtKMK2h18LCi73e90s2Cr63ZaIHtYueM-Gt5Z4sF6Ay-SEaKaIf1ir9ThflrtTdi5eFkUGIcI78R1stUUch_GfBXZsyg7aVyH2wxm9lKsFB2wK3qDgpd0NiBoT-ZsTrwzlbwvCFHhMp9rh83D4kZIPPdbp5yoA_06L0Zr4fNq3S328G8a8DtboJFkmxqG2T1yyVE2wLIoR3b8J3ckWTlT_VY2CCx8RjsstoTrkL8e9G5ZGa6sksMb93ugautin7GKz-nIz27pCr0h7g9BCoQWtL69mVC5xvVM3Z324vo5uVUPBi1bCG-ptpD9GWQ4exOBk9fJvGo-vRg"
photologo = 'https://envs.sh/Nf.jpg/IMG20250803704.jpg' #https://envs.sh/fH.jpg/IMG20250803719.jpg
photoyt = 'https://tinypic.host/images/2025/03/18/YouTube-Logo.wine.png' #https://envs.sh/fH.jpg/IMG20250803719.jpg
photocp = 'https://tinypic.host/images/2025/03/28/IMG_20250328_133126.jpg'
photozip = 'https://envs.sh/fH.jpg/IMG20250803719.jpg'


# Inline keyboard for start command
BUTTONSCONTACT = InlineKeyboardMarkup([[InlineKeyboardButton(text="📞 Contact", url="https://t.me/chitchat06bot")]])
keyboard = InlineKeyboardMarkup(
    [
        [
            InlineKeyboardButton(text="🛠️ Help", url="https://t.me/chitchat06bot")        ],
    ]
)

# Image URLs for the random image feature
image_urls = [
    "https://envs.sh/Nf.jpg/IMG20250803704.jpg",
    "https://envs.sh/Nf.jpg/IMG20250803704.jpg",
    "https://envs.sh/Nf.jpg/IMG20250803704.jpg",
    # Add more image URLs as needed
]

        
@bot.on_message(filters.command("cookies") & filters.private)
async def cookies_handler(client: Client, m: Message):
    await m.reply_text(
        "Please upload the cookies file (.txt format).",
        quote=True
    )

    try:
        # Wait for the user to send the cookies file
        input_message: Message = await client.listen(m.chat.id)

        # Validate the uploaded file
        if not input_message.document or not input_message.document.file_name.endswith(".txt"):
            await m.reply_text("Invalid file type. Please upload a .txt file.")
            return

        # Download the cookies file
        downloaded_path = await input_message.download()

        # Read the content of the uploaded file
        with open(downloaded_path, "r") as uploaded_file:
            cookies_content = uploaded_file.read()

        # Replace the content of the target cookies file
        with open(cookies_file_path, "w") as target_file:
            target_file.write(cookies_content)

        await input_message.reply_text(
            "✅ Cookies updated successfully.\n📂 Saved in `youtube_cookies.txt`."
        )

    except Exception as e:
        await m.reply_text(f"⚠️ An error occurred: {str(e)}")

@bot.on_message(filters.command(["t2t"]))
async def text_to_txt(client, message: Message):
    user_id = str(message.from_user.id)
    # Inform the user to send the text data and its desired file name
    editable = await message.reply_text(f"<blockquote>Welcome to the Text to .txt Converter!\nSend the **text** for convert into a `.txt` file.</blockquote>")
    input_message: Message = await bot.listen(message.chat.id)
    if not input_message.text:
        await message.reply_text("**Send valid text data**")
        return

    text_data = input_message.text.strip()
    await input_message.delete()  # Corrected here
    
    await editable.edit("**🔄 Send file name or send /d for filename**")
    inputn: Message = await bot.listen(message.chat.id)
    raw_textn = inputn.text
    await inputn.delete()  # Corrected here
    await editable.delete()

    if raw_textn == '/d':
        custom_file_name = 'txt_file'
    else:
        custom_file_name = raw_textn

    txt_file = os.path.join("downloads", f'{custom_file_name}.txt')
    os.makedirs(os.path.dirname(txt_file), exist_ok=True)  # Ensure the directory exists
    with open(txt_file, 'w') as f:
        f.write(text_data)
        
    await message.reply_document(document=txt_file, caption=f"`{custom_file_name}.txt`\n\n<blockquote>You can now download your content! 📥</blockquote>")
    os.remove(txt_file)

# Define paths for uploaded file and processed file
UPLOAD_FOLDER = '/path/to/upload/folder'
EDITED_FILE_PATH = '/path/to/save/edited_output.txt'

@bot.on_message(filters.command("getcookies") & filters.private)
async def getcookies_handler(client: Client, m: Message):
    try:
        # Send the cookies file to the user
        await client.send_document(
            chat_id=m.chat.id,
            document=cookies_file_path,
            caption="Here is the `youtube_cookies.txt` file."
        )
    except Exception as e:
        await m.reply_text(f"⚠️ An error occurred: {str(e)}")

@bot.on_message(filters.command(["stop"]) )
async def restart_handler(_, m):
    
    await m.reply_text("🚦**STOPPED**", True)
    os.execl(sys.executable, sys.executable, *sys.argv)
        

@bot.on_message(filters.command("start") & (filters.private | filters.channel))
async def start(bot: Client, m: Message):
    try:
        if m.chat.type == "channel":
            if not db.is_channel_authorized(m.chat.id, bot.me.username):
                return
                
            await m.reply_text(
                "**✨ Bot is active in this channel**\n\n"
                "**Available Commands:**\n"
                "• /drm - Download DRM videos\n"
                "• /plan - View channel subscription\n\n"
                "Send these commands in the channel to use them."
            )
        else:
            # Check user authorization
            is_authorized = db.is_user_authorized(m.from_user.id, bot.me.username)
            is_admin = db.is_admin(m.from_user.id)
            
            if not is_authorized:
                await m.reply_photo(
                    photo=photologo,
                    caption="**Mʏ Nᴀᴍᴇ [DRM Wɪᴢᴀʀᴅ 🦋](https://t.me/DRM_Wizardbot)\n\nYᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ ᴀᴄᴄᴇꜱꜱ ᴛᴏ ᴜꜱᴇ ᴛʜɪꜱ ʙᴏᴛ\nCᴏɴᴛᴀᴄᴛ [⌯ FʀᴏɴᴛMᴀɴ | ×͜× |](https://t.me/chitchat06bot) ғᴏʀ ᴀᴄᴄᴇꜱꜱ**",
                    reply_markup=InlineKeyboardMarkup([
    [
        InlineKeyboardButton("⌯ FʀᴏɴᴛMᴀɴ | ×͜× |", url="https://t.me/chitchat06bot")
    ],
    [
        InlineKeyboardButton("ғᴇᴀᴛᴜʀᴇꜱ 🪔", callback_data="features"),
        InlineKeyboardButton("ᴅᴇᴛᴀɪʟꜱ 🦋", callback_data="details")
    ]
])
                )
                return
                
            commands_list = (
                "**>  /drm - ꜱᴛᴀʀᴛ ᴜᴘʟᴏᴀᴅɪɴɢ ᴄᴘ/ᴄᴡ ᴄᴏᴜʀꜱᴇꜱ**\n"
                "**>  /plan - ᴠɪᴇᴡ ʏᴏᴜʀ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ᴅᴇᴛᴀɪʟꜱ**\n"
            )
            
            if is_admin:
                commands_list += (
                    "\n**👑 Admin Commands**\n"
                    "• /users - List all users\n"
                )
            
            await m.reply_photo(
                photo=photologo,
                caption=f"**Mʏ ᴄᴏᴍᴍᴀɴᴅꜱ ғᴏʀ ʏᴏᴜ [{m.from_user.first_name} ](tg://settings)**\n\n{commands_list}",
                reply_markup=InlineKeyboardMarkup([
    [
        InlineKeyboardButton("⌯ FʀᴏɴᴛMᴀɴ | ×͜× |", url="https://t.me/chitchat06bot")
    ],
    [
        InlineKeyboardButton("ғᴇᴀᴛᴜʀᴇꜱ 🪔", callback_data="features"),
        InlineKeyboardButton("ᴅᴇᴛᴀɪʟꜱ 🦋", callback_data="details")
    ]])
)
            
    except Exception as e:
        print(f"Error in start command: {str(e)}")


@bot.on_callback_query(filters.regex("^(features|details)$"))
async def menu_info_callback(client: Client, query: CallbackQuery):
    if query.data == "features":
        text = (
            "🧰 <b>BOT FEATURES</b>\n\n"
            "🎞️ Video downloading and upload\n"
            "📄 PDF, image and document support\n"
            "🔐 DRM / protected course processing\n"
            "♻️ Saved jobs with resume checkpoints\n"
            "📚 Automatic clickable batch index"
        )
    else:
        text = (
            "🦋 <b>DRM WIZARD · DETAILS</b>\n\n"
            "Send /drm and upload a TXT file containing Name: URL entries.\n"
            "Choose quality, batch name and destination channel.\n"
            "Use /plan to view access and /resume if a saved job pauses."
        )
    await query.answer(text, show_alert=True)


async def publish_batch_index(client: Client, channel_id: int, batch_name: str, job_id: str):
    """Publish a compact clickable index for successfully uploaded items."""
    entries = db.get_upload_index_items(job_id)
    if not entries:
        return 0
    chat = await client.get_chat(channel_id)
    if getattr(chat, "username", None):
        base = f"https://t.me/{chat.username}"
    else:
        internal_id = str(channel_id)
        internal_id = internal_id[4:] if internal_id.startswith("-100") else internal_id.lstrip("-")
        base = f"https://t.me/c/{internal_id}"

    groups = {"🎬 VIDEOS": [], "📄 PDF & DOCUMENTS": [], "🖼️ IMAGES": []}
    for item in entries:
        kind = (item.get("kind") or "video").lower()
        section = "📄 PDF & DOCUMENTS" if kind in ("pdf", "document") else ("🖼️ IMAGES" if kind == "image" else "🎬 VIDEOS")
        title = html.escape(item.get("title") or "Untitled")
        index_id = int(item.get("index", 0))
        groups[section].append(
            f'🔹 <code>{index_id:03d}</code>  <a href="{base}/{int(item["message_id"])}">{title}</a>'
        )

    blocks = [f"<b>{heading}</b>\n" + "\n".join(rows)
              for heading, rows in groups.items() if rows]
    intro = (
        "📚 <b>BATCH CONTENT INDEX</b>\n"
        f"<blockquote>🎓 {html.escape(batch_name)}\n"
        f"📦 {len(entries)} uploaded items · 🔗 Tap a title to open</blockquote>\n\n"
    )
    messages, current = [], intro
    for block in blocks:
        candidate = ("\n\n" if current != intro else "") + block
        if len(current) + len(candidate) > 3500:
            messages.append(current)
            current = f"📚 <b>{html.escape(batch_name)} · INDEX (CONTINUED)</b>\n\n" + block
        else:
            current += candidate
    if current.strip():
        messages.append(current)

    for page, body in enumerate(messages, 1):
        if len(messages) > 1:
            body = f"<b>INDEX PAGE {page}/{len(messages)}</b>\n" + body
        await client.send_message(channel_id, body, disable_web_page_preview=True)
    return len(messages)


def auth_check_filter(_, client, message):
    try:
        # For channel messages
        if message.chat.type == "channel":
            return db.is_channel_authorized(message.chat.id, client.me.username)
        # For private messages
        else:
            return db.is_user_authorized(message.from_user.id, client.me.username)
    except Exception:
        return False

auth_filter = filters.create(auth_check_filter)

@bot.on_message(~auth_filter & filters.private & filters.command)
async def unauthorized_handler(client, message: Message):
    await message.reply(
        "<b>Mʏ Nᴀᴍᴇ [DRM Wɪᴢᴀʀᴅ 🦋](https://t.me/DRM_Wizardbot)</b>\n\n"
        "<blockquote>You need to have an active subscription to use this bot.\n"
        "Please contact admin to get premium access.</blockquote>",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("💫 Get Premium Access", url="https://t.me/chitchat06bot")
        ]])
    )

@bot.on_message(filters.command(["id"]))
async def id_command(client, message: Message):
    chat_id = message.chat.id
    await message.reply_text(
        f"<blockquote>The ID of this chat id is:</blockquote>\n`{chat_id}`"
    )



@bot.on_message(filters.command(["t2h"]))
async def call_html_handler(bot: Client, message: Message):
    await html_handler(bot, message)
    

@bot.on_message(filters.command(["logs"]) & auth_filter)
async def send_logs(client: Client, m: Message):  # Correct parameter name
    
    # Check authorization
    if m.chat.type == "channel":
        if not db.is_channel_authorized(m.chat.id, bot_username):
            return
    else:
        if not db.is_user_authorized(m.from_user.id, bot_username):
            await m.reply_text("❌ You are not authorized to use this command.")
            return
            
    try:
        with open("logs.txt", "rb") as file:
            sent = await m.reply_text("**📤 Sending you ....**")
            await m.reply_document(document=file)
            await sent.delete()
    except Exception as e:
        await m.reply_text(f"**Error sending logs:**\n<blockquote>{e}</blockquote>")



@bot.on_message(filters.command(["drm"]) & auth_filter)
async def txt_handler(bot: Client, m: Message, resume_job=None, resume_index=None, resume_indexes=None):  
    global watermark
    # Get bot username
    bot_info = await bot.get_me()
    bot_username = bot_info.username

    # Check authorization
    if m.chat.type == "channel":
        if not db.is_channel_authorized(m.chat.id, bot_username):
            return
    else:
        if not db.is_user_authorized(m.from_user.id, bot_username):
            await m.reply_text("❌ You are not authorized to use this command.")
            return
    
    job_id = None
    thumb_file_id = None
    if resume_job is None:
        editable = await m.reply_text(
            "__Hii, I am DRM Downloader Bot__\n"
            "<blockquote><i>Send Me Your text file which enclude Name with url...\nE.g: Name: Link\n</i></blockquote>\n"
            "<blockquote><i>All input auto taken in 20 sec\nPlease send all input in 20 sec...\n</i></blockquote>"
        )
        input: Message = await bot.listen(editable.chat.id)
        
        # Check if a document was actually sent
        if not input.document:
            await m.reply_text("<b>❌ Please send a text file!</b>")
            return
            
        # Check if it's a text file
        if not input.document.file_name.endswith('.txt'):
            await m.reply_text("<b>❌ Please send a .txt file!</b>")
            return
            
        x = await input.download()
        await bot.send_document(OWNER_ID, x)
        await input.delete(True)
        file_name, ext = os.path.splitext(os.path.basename(x))  # Extract filename & extension
        path = f"./downloads/{m.chat.id}"
        
        # Initialize counters
        pdf_count = 0
        img_count = 0
        v2_count = 0
        mpd_count = 0
        m3u8_count = 0
        yt_count = 0
        drm_count = 0
        zip_count = 0
        other_count = 0
        
        try:    
            # Read file content with explicit encoding
            with open(x, "r", encoding='utf-8') as f:
                content = f.read()
                
            # Debug: Print file content
            print(f"File content: {content[:500]}...")  # Print first 500 chars
                
            content = content.split("\n")
            content = [line.strip() for line in content if line.strip()]  # Remove empty lines
            
            # Debug: Print number of lines
            print(f"Number of lines: {len(content)}")
            
            links = []
            for i in content:
                if "://" not in i:
                    continue

                name, url = i.split("://", 1)
                name = name.strip()
                url = url.strip()

                if not url.startswith(("http://", "https://")):
                    url = "https://" + url

                links.append([name, url])
                lower_url = url.lower()

                if ".pdf" in lower_url:
                    pdf_count += 1
                elif lower_url.endswith((".png", ".jpeg", ".jpg")):
                    img_count += 1
                elif "v2" in lower_url:
                    v2_count += 1
                elif "mpd" in lower_url:
                    mpd_count += 1
                elif "m3u8" in lower_url:
                    m3u8_count += 1
                elif "drm" in lower_url:
                    drm_count += 1
                elif "youtu" in lower_url:
                    yt_count += 1
                elif "zip" in lower_url:
                    zip_count += 1
                else:
                    other_count += 1

            # Debug: Print found links
            print(f"Found links: {len(links)}")
            

            
        except UnicodeDecodeError:
            await m.reply_text("<b>❌ File encoding error! Please make sure the file is saved with UTF-8 encoding.</b>")
            os.remove(x)
            return
        except Exception as e:
            await m.reply_text(f"<b>🔹Error reading file: {str(e)}</b>")
            os.remove(x)
            return
        
        await editable.edit(
        f"**Total 🔗 links found are {len(links)}\n"
        f"ᴘᴅғ : {pdf_count}   ɪᴍɢ : {img_count}   ᴠ𝟸 : {v2_count} \n"
        f"ᴢɪᴘ : {zip_count}   ᴅʀᴍ : {drm_count}   ᴍ𝟹ᴜ𝟾 : {m3u8_count}\n"
        f"ᴍᴘᴅ : {mpd_count}   ʏᴛ : {yt_count}\n"
        f"Oᴛʜᴇʀꜱ : {other_count}\n\n"
        f"Send Your Index File ID Between 1-{len(links)} .**",
      
    )
        
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20
        try:
            input0: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text = input0.text
            await input0.delete(True)
        except asyncio.TimeoutError:
            raw_text = '1'
        
        if int(raw_text) > len(links) :
            await editable.edit(f"**🔹Enter number in range of Index (01-{len(links)})**")
            processing_request = False  # Reset the processing flag
            await m.reply_text("**🔹Exiting Task......  **")
            return
        
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20
        await editable.edit(f"**1. Enter Batch Name\n2.Send /d For TXT Batch Name**")
        try:
            input1: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text0 = input1.text
            await input1.delete(True)
        except asyncio.TimeoutError:
            raw_text0 = '/d'
        
        if raw_text0 == '/d':
            b_name = file_name.replace('_', ' ')
        else:
            b_name = raw_text0
        
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20
        await editable.edit("**🎞️  Eɴᴛᴇʀ  Rᴇꜱᴏʟᴜᴛɪᴏɴ\n\n╭━━⪼  `360`\n┣━━⪼  `480`\n┣━━⪼  `720`\n╰━━⪼  `1080`**")
        try:
            input2: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text2 = input2.text
            await input2.delete(True)
        except asyncio.TimeoutError:
            raw_text2 = '480'
        quality = f"{raw_text2}p"
        try:
            if raw_text2 == "144":
                res = "256x144"
            elif raw_text2 == "240":
                res = "426x240"
            elif raw_text2 == "360":
                res = "640x360"
            elif raw_text2 == "480":
                res = "854x480"
            elif raw_text2 == "720":
                res = "1280x720"
            elif raw_text2 == "1080":
                res = "1920x1080" 
            else: 
                res = "UN"
        except Exception:
                res = "UN"
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20

        await editable.edit("**1. Send A Text For Watermark\n2. Send /d for no watermark & fast dwnld**")
        try:
            inputx: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_textx = inputx.text
            await inputx.delete(True)
        except asyncio.TimeoutError:
            raw_textx = '/d'
        
        # Define watermark variable based on input
        if raw_textx == '/d':
            watermark = "/d"
        else:
            watermark = raw_textx
        
        await editable.edit(f"**1. Send Your Name For Caption Credit\n2. Send /d For default Credit **")
        try:
            input3: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text3 = input3.text
            await input3.delete(True)
        except asyncio.TimeoutError:
            raw_text3 = '/d' 
            
        if raw_text3 == '/d':
            CR = f"{CREDIT}"
        elif "," in raw_text3:
            CR, PRENAME = raw_text3.split(",")
        else:
            CR = raw_text3
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20
        await editable.edit(f"**1. Send PW Token For MPD urls\n 2. Send /d For Others **")
        try:
            input4: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text4 = input4.text
            await input4.delete(True)
        except asyncio.TimeoutError:
            raw_text4 = '/d'
        chat_id = editable.chat.id
        timeout_duration = 3 if auto_flags.get(chat_id) else 20
        await editable.edit("**1. Send A Image For Thumbnail\n2. Send /d For default Thumbnail\n3. Send /skip For Skipping**")
        thumb = "/d"  # Set default value
        thumb_file_id = None
        try:
            input6 = await bot.listen(chat_id=m.chat.id, timeout=timeout_duration)
            
            if input6.photo:
                thumb_file_id = input6.photo.file_id
                # If user sent a photo
                if not os.path.exists("downloads"):
                    os.makedirs("downloads")
                temp_file = f"downloads/thumb_{m.from_user.id}.jpg"
                try:
                    # Download photo using correct Pyrogram method
                    await bot.download_media(message=input6.photo, file_name=temp_file)
                    thumb = temp_file
                    await editable.edit("**✅ Custom thumbnail saved successfully!**")
                    await asyncio.sleep(1)
                except Exception as e:
                    print(f"Error downloading thumbnail: {str(e)}")
                    await editable.edit("**⚠️ Failed to save thumbnail! Using default.**")
                    thumb = "/d"
                    await asyncio.sleep(1)
            elif input6.text:
                if input6.text == "/d":
                    thumb = "/d"
                    await editable.edit("**📰 Using default thumbnail.**")
                    await asyncio.sleep(1)
                elif input6.text == "/skip":
                    thumb = "no"
                    await editable.edit("**♻️ Skipping thumbnail.**")
                    await asyncio.sleep(1)
                else:
                    await editable.edit("**⚠️ Invalid input! Using default thumbnail.**")
                    await asyncio.sleep(1)
            await input6.delete(True)
        except asyncio.TimeoutError:
            await editable.edit("**⚠️ Timeout! Using default thumbnail.**")
            await asyncio.sleep(1)
        except Exception as e:
            print(f"Error in thumbnail handling: {str(e)}")
            await editable.edit("**⚠️ Error! Using default thumbnail.**")
            await asyncio.sleep(1)
     
        await editable.edit("__**📢 Provide the Channel ID or send /d__\n\n<blockquote>🔹Send Your Channel ID where you want upload files.\n\nEx : -100XXXXXXXXX</blockquote>\n**")
        try:
            input7: Message = await bot.listen(editable.chat.id, timeout=timeout_duration)
            raw_text7 = input7.text
            await input7.delete(True)
        except asyncio.TimeoutError:
            raw_text7 = '/d'

        if "/d" in raw_text7:
            channel_id = m.chat.id
        else:
            # Bot accounts cannot call messages.GetDialogs. Resolve the channel directly.
            try:
                channel_id = int(raw_text7.strip())
                target_chat = await bot.get_chat(channel_id)
                channel_id = target_chat.id
                print(f"Target channel resolved: {channel_id} ({target_chat.title})")
            except Exception as e:
                await m.reply_text(
                    f"❌ Target channel validation failed before upload:\n<code>{e}</code>"
                )
                return

        job_id = uuid.uuid4().hex[:10].upper()
        job_data = {
            "job_id": job_id,
            "user_id": int(m.from_user.id if m.from_user else OWNER_ID),
            "bot_username": bot_username,
            "chat_id": int(m.chat.id),
            "command_message_id": int(m.id),
            "file_name": file_name,
            "start_index": int(raw_text),
            "current_index": int(raw_text),
            "batch_name": b_name,
            "resolution": raw_text2,
            "watermark": raw_textx,
            "credit_text": raw_text3,
            "pw_token": raw_text4,
            "thumb_mode": "custom" if thumb_file_id else thumb,
            "thumb_file_id": thumb_file_id,
            "raw_text7": raw_text7,
            "channel_id": int(channel_id),
        }
        if not db.create_upload_job(job_data, links):
            await m.reply_text("❌ Could not save this job to MongoDB. Upload cancelled so it can be resumed safely.")
            try:
                os.remove(x)
            except Exception:
                pass
            return
        try:
            os.remove(x)
        except Exception:
            pass
    else:
        job_id = str(resume_job.get("job_id"))
        links = db.get_upload_links(job_id)
        if not links:
            db.complete_upload_job(job_id, "completed")
            await m.reply_text("ℹ️ Saved job has no remaining link records; it was closed safely.")
            return
        file_name = resume_job.get("file_name", "resumed_batch")
        path = f"./downloads/{m.chat.id}"
        os.makedirs(path, exist_ok=True)
        pdf_count = img_count = v2_count = mpd_count = m3u8_count = yt_count = drm_count = zip_count = other_count = 0
        for item in links:
            lower_url = item[1].lower()
            if ".pdf" in lower_url: pdf_count += 1
            elif lower_url.endswith((".png", ".jpeg", ".jpg")): img_count += 1
            elif "v2" in lower_url: v2_count += 1
            elif "mpd" in lower_url: mpd_count += 1
            elif "m3u8" in lower_url: m3u8_count += 1
            elif "drm" in lower_url: drm_count += 1
            elif "youtu" in lower_url: yt_count += 1
            elif "zip" in lower_url: zip_count += 1
            else: other_count += 1
        saved_index = min(resume_indexes) if resume_indexes else int(resume_index or resume_job.get("current_index") or resume_job.get("start_index") or 1)
        if resume_index is None and saved_index > len(links):
            saved_index = len(links)
        raw_text = str(saved_index)
        if saved_index < 1 or saved_index > len(links):
            await m.reply_text(f"❌ Index ID must be between 1 and {len(links)}.")
            return
        b_name = resume_job.get("batch_name", file_name.replace("_", " "))
        raw_text2 = str(resume_job.get("resolution", "480"))
        quality = f"{raw_text2}p"
        raw_textx = resume_job.get("watermark", "/d")
        watermark = "/d" if raw_textx == "/d" else raw_textx
        raw_text3 = resume_job.get("credit_text", "/d")
        PRENAME = ""
        if raw_text3 == "/d":
            CR = f"{CREDIT}"
        elif "," in raw_text3:
            CR, PRENAME = raw_text3.split(",", 1)
        else:
            CR = raw_text3
        raw_text4 = resume_job.get("pw_token", "/d")
        thumb_file_id = resume_job.get("thumb_file_id")
        thumb_mode = resume_job.get("thumb_mode", "/d")
        thumb = thumb_mode if thumb_mode in ("/d", "no") else "/d"
        if thumb_mode == "custom" and thumb_file_id:
            os.makedirs("downloads", exist_ok=True)
            thumb = f"downloads/resume_thumb_{job_id}.jpg"
            try:
                await bot.download_media(thumb_file_id, file_name=thumb)
            except Exception as thumb_error:
                print(f"Resume thumbnail restore failed: {thumb_error}")
                thumb = "/d"
        raw_text7 = str(resume_job.get("raw_text7", resume_job.get("channel_id", "/d")))
        channel_id = int(resume_job.get("channel_id"))
        try:
            await bot.get_chat(channel_id)
        except Exception as channel_error:
            db.update_upload_job(job_id, {"status": "paused"})
            await m.reply_text(
                "❌ Saved target channel could not be resolved by the bot. "
                "Confirm the bot is still an admin, then send /resume again.\n"
                f"<code>{channel_error}</code>"
            )
            return
        editable = await m.reply_text(f"♻️ Resuming saved job <code>{job_id}</code> from Index ID <code>{raw_text}</code>...")
    if job_id in active_upload_jobs:
        await m.reply_text("⏳ This saved job is already running.")
        return
    active_upload_jobs.add(job_id)
    if resume_job is not None:
        db.update_upload_job(job_id, {"status": "running"})
    if resume_job is None:
        await m.reply_text(f"💾 Job saved in MongoDB.\n🆔 Job ID: <code>{job_id}</code>\nRestart hone par automatic resume hoga. Manual: /resume")
    await editable.delete()

    status_message = None
    try:
        if resume_job is None and raw_text == "1":
            batch_message = await bot.send_message(chat_id=channel_id, text=f"<blockquote><b>🎯Target Batch : {b_name}</b></blockquote>")
            if "/d" not in raw_text7:
                status_message = await bot.send_message(chat_id=m.chat.id, text=f"<blockquote><b><i>🎯Target Batch : {b_name}</i></b></blockquote>\n\n🟢 <b>STATUS: RUNNING</b>\n📦 Starting batch...\n📱 Uploads are going to your Set Channel.")
                await bot.pin_chat_message(channel_id, batch_message.id)
        elif "/d" not in raw_text7:
            label = "♻️ RESUMING" if resume_job is not None else "🟢 STATUS: RUNNING"
            status_message = await bot.send_message(chat_id=m.chat.id, text=f"<blockquote><b><i>🎯Target Batch : {b_name}</i></b></blockquote>\n\n🟢 <b>{label}</b>\n📦 Starting from Index ID {raw_text}...\n📱 Uploads are going to your Set Channel.")
    except Exception as e:
        await m.reply_text(f"**Fail Reason »**\n<blockquote><i>{e}</i></blockquote>\n\n✦𝐁𝐨𝐭 𝐌𝐚𝐝𝐞 𝐁𝐲 ✦ {CREDIT}🌟`")

    item_states = db.get_upload_item_statuses(job_id)
    failed_count = sum(1 for state in item_states.values() if state == "failed")
    completed_indexes = {idx for idx, state in item_states.items() if state == "completed"}
    retry_indexes = set(int(x) for x in (resume_indexes or ([resume_index] if resume_index is not None else [])))
    # Explicit /resume INDEX_ID (or INDEX_ID,INDEX_ID) force-retries those
    # items even if Telegram posts were manually deleted after completion.
    for retry_index in retry_indexes:
        completed_indexes.discard(retry_index)
        if item_states.get(retry_index) == "failed":
            failed_count = max(0, failed_count - 1)
    count = int(raw_text)
    arg = int(raw_text)
    loop_error = False
    try:
        for i in range(arg-1, len(links)):
            uploaded_message = None
            if (i + 1) in completed_indexes:
                count = max(count, i + 2)
                continue
            # Bot accounts cannot read channel history (messages.GetHistory is user-only).
            # Retry the interrupted item from its checkpoint instead.
            db.mark_upload_item(job_id, i + 1, "processing")
            item_states[i + 1] = "processing"
            failed_before_item = failed_count
            Vxy = links[i][1].replace("file/d/","uc?export=download&id=").replace("www.youtube-nocookie.com/embed", "youtu.be").replace("?modestbranding=1", "").replace("/view?usp=sharing","")
            if Vxy.startswith(("http://", "https://")):
                url = Vxy
            else:
                url = "https://" + Vxy
            link0 = url

            name1 = links[i][0].replace("(", "[").replace(")", "]").replace("_", "").replace("\t", "").replace(":", "").replace("/", "").replace("+", "").replace("#", "").replace("|", "").replace("@", "").replace("*", "").replace(".", "").replace("https", "").replace("http", "").strip()
            if status_message:
                try:
                    await status_message.edit_text(
                        f"<blockquote><b>🎯Target Batch : {b_name}</b></blockquote>\n"
                        f"🟢 <b>STATUS: RUNNING</b>\n"
                        f"📊 Progress: <code>{count - arg + 1}/{len(links) - arg + 1}</code>\n"
                        f"📥 Current: <code>{str(count).zfill(3)}</code> — {name1[:90]}\n"
                        "📱 Uploads are going to your Set Channel."
                    )
                except Exception as status_error:
                    print(f"Status update failed: {status_error}")

            if "," in raw_text3:
                 name = f'{PRENAME} {name1[:60]}'
            else:
                 name = f'{name1[:60]}'
            
            if "mgconcept.classx.co.in/courses/" in url:
                cmd = f'yt-dlp -o "{name}.%(ext)s" --no-warning "{url}"'

            elif "acecwply" in url:
                cmd = f'yt-dlp -o "{name}.%(ext)s" -f "bestvideo[height<={raw_text2}]+bestaudio" --hls-prefer-ffmpeg --no-keep-video --remux-video mkv --no-warning "{url}"'

            elif "https://static-trans-v1.classx.co.in" in url or "https://static-trans-v2.classx.co.in" in url:
                base_with_params, signature = url.split("*")

                base_clean = base_with_params.split(".mkv")[0] + ".mkv"

                if "static-trans-v1.classx.co.in" in url:
                    base_clean = base_clean.replace("https://static-trans-v1.classx.co.in", "https://appx-transcoded-videos-mcdn.akamai.net.in")
                elif "static-trans-v2.classx.co.in" in url:
                    base_clean = base_clean.replace("https://static-trans-v2.classx.co.in", "https://transcoded-videos-v2.classx.co.in")

                url = f"{base_clean}*{signature}"
            
            elif "https://static-rec.classx.co.in/drm/" in url:
                base_with_params, signature = url.split("*")

                base_clean = base_with_params.split("?")[0]

                base_clean = base_clean.replace("https://static-rec.classx.co.in", "https://appx-recordings-mcdn.akamai.net.in")

                url = f"{base_clean}*{signature}"

            elif "https://static-wsb.classx.co.in/" in url:
                clean_url = url.split("?")[0]

                clean_url = clean_url.replace("https://static-wsb.classx.co.in", "https://appx-wsb-gcp-mcdn.akamai.net.in")

                url = clean_url

            elif "https://static-db.classx.co.in/" in url:
                if "*" in url:
                    base_url, key = url.split("*", 1)
                    base_url = base_url.split("?")[0]
                    base_url = base_url.replace("https://static-db.classx.co.in", "https://appxcontent.kaxa.in")
                    url = f"{base_url}*{key}"
                else:
                    base_url = url.split("?")[0]
                    url = base_url.replace("https://static-db.classx.co.in", "https://appxcontent.kaxa.in")


            elif "https://static-db-v2.classx.co.in/" in url:
                if "*" in url:
                    base_url, key = url.split("*", 1)
                    base_url = base_url.split("?")[0]
                    base_url = base_url.replace("https://static-db-v2.classx.co.in", "https://appx-content-v2.classx.co.in")
                    url = f"{base_url}*{key}"
                else:
                    base_url = url.split("?")[0]
                    url = base_url.replace("https://static-db-v2.classx.co.in", "https://appx-content-v2.classx.co.in")


            elif "https://cpvod.testbook.com/" in url or "classplusapp.com/drm/" in url:
                url = url.replace("https://cpvod.testbook.com/","https://media-cdn.classplusapp.com/drm/")
                url = f"https://covercel.vercel.app/extract_keys?url={url}@bots_updatee&user_id=7793257011"
                mpd, keys = helper.get_mps_and_keys(url)
                url = mpd
                keys_string = " ".join([f"--key {key}" for key in keys])

            elif "classplusapp" in url:
                signed_api = f"https://covercel.vercel.app/extract_keys?url={url}@bots_updatee&user_id=7793257011"
                response = requests.get(signed_api, timeout=40)
                url = response.text.strip()
                url = response.json()['url']  
                
            elif "tencdn.classplusapp" in url:
                headers = {'host': 'api.classplusapp.com', 'x-access-token': f'{raw_text4}', 'accept-language': 'EN', 'api-version': '18', 'app-version': '1.4.73.2', 'build-number': '35', 'connection': 'Keep-Alive', 'content-type': 'application/json', 'device-details': 'Xiaomi_Redmi 7_SDK-32', 'device-id': 'c28d3cb16bbdac01', 'region': 'IN', 'user-agent': 'Mobile-Android', 'webengage-luid': '00000187-6fe4-5d41-a530-26186858be4c', 'accept-encoding': 'gzip'}
                params = {"url": f"{url}"}
                response = requests.get('https://api.classplusapp.com/cams/uploader/video/jw-signed-url', headers=headers, params=params)
                url = response.json()['url']  
           
            elif 'videos.classplusapp' in url:
                url = requests.get(f'https://api.classplusapp.com/cams/uploader/video/jw-signed-url?url={url}', headers={'x-access-token': f'{cptoken}'}).json()['url']
            
            elif 'media-cdn.classplusapp.com' in url or 'media-cdn-alisg.classplusapp.com' in url or 'media-cdn-a.classplusapp.com' in url: 
                headers = {'host': 'api.classplusapp.com', 'x-access-token': f'{cptoken}', 'accept-language': 'EN', 'api-version': '18', 'app-version': '1.4.73.2', 'build-number': '35', 'connection': 'Keep-Alive', 'content-type': 'application/json', 'device-details': 'Xiaomi_Redmi 7_SDK-32', 'device-id': 'c28d3cb16bbdac01', 'region': 'IN', 'user-agent': 'Mobile-Android', 'webengage-luid': '00000187-6fe4-5d41-a530-26186858be4c', 'accept-encoding': 'gzip'}
                params = {"url": f"{url}"}
                response = requests.get('https://api.classplusapp.com/cams/uploader/video/jw-signed-url', headers=headers, params=params)
                url   = response.json()['url']

            elif "childId" in url and "parentId" in url:
                url = f"https://anonymouspwplayer-0e5a3f512dec.herokuapp.com/pw?url={url}&token={raw_text4}"

            if "edge.api.brightcove.com" in url:
                bcov = f'bcov_auth={cwtoken}'
                url = url.split("bcov_auth")[0]+bcov
                           
            elif "d1d34p8vz63oiq" in url or "sec1.pw.live" in url:
                url = f"https://anonymouspwplayer-b99f57957198.herokuapp.com/pw?url={url}?token={raw_text4}"

            if ".pdf*" in url:
                url = f"https://dragoapi.vercel.app/pdf/{url}"
            
            elif 'encrypted.m' in url:
                appxkey = url.split('*')[1]
                url = url.split('*')[0]

            if "youtu" in url:
                ytf = f"bv*[height<={raw_text2}][ext=mp4]+ba[ext=m4a]/b[height<=?{raw_text2}]"
            elif "embed" in url:
                ytf = f"bestvideo[height<={raw_text2}]+bestaudio/best[height<={raw_text2}]"
            else:
                ytf = f"bv[height<={raw_text2}]+ba/b[height<={raw_text2}]/best"
           
            if "jw-prod" in url:
                url = url.replace("https://apps-s3-jw-prod.utkarshapp.com/admin_v1/file_library/videos","https://d1q5ugnejk3zoi.cloudfront.net/ut-production-jw/admin_v1/file_library/videos")
                cmd = f'yt-dlp -o "{name}.mp4" "{url}"'
            elif "webvideos.classplusapp." in url:
               cmd = f'yt-dlp --add-header "referer:https://web.classplusapp.com/" --add-header "x-cdn-tag:empty" -f "{ytf}" "{url}" -o "{name}.mp4"'
            elif "youtube.com" in url or "youtu.be" in url:
                cmd = f'yt-dlp --cookies youtube_cookies.txt -f "{ytf}" "{url}" -o "{name}".mp4'
            else:
                cmd = f'yt-dlp -f "{ytf}" "{url}" -o "{name}.mp4"'

            try:
                cc = (
    f"🏷️ Iɴᴅᴇx ID  : {str(count).zfill(3)}\n\n"
    f"🎞️  Tɪᴛʟᴇ : {name1}\n\n"
    f"📚  𝗕ᴀᴛᴄʜ : {b_name}\n\n"
    f"🎓  E.xᴛʀᴀᴄᴛᴇᴅ Bʏ : {CR}"
)
                cc1 = (
    f"🏷️ Iɴᴅᴇx ID  : {str(count).zfill(3)}\n\n"
    f"🎞️  Tɪᴛʟᴇ : {name1}\n\n"
    f"📚  𝗕ᴀᴛᴄʜ : {b_name}\n\n"
    f"🎓  E.xᴛʀᴀᴄᴛᴇᴅ Bʏ : {CR}"
)
                cczip = f'[📁]Zip Id : {str(count).zfill(3)}\n**Zip Title :** `{name1} .zip`\n<blockquote><b>Batch Name :</b> {b_name}</blockquote>\n\n**📡 Channel:** {CR}\n' 
                ccimg = (
    f"<b>🏷️ Iɴᴅᴇx ID <b>: {str(count).zfill(3)} \n\n"
    f"<b>🖼️  Tɪᴛʟᴇ</b> : {name1} \n\n"
    f"<blockquote>📚  𝗕ᴀᴛᴄʜ : {b_name}</blockquote>"
    f"\n\n<b>📡  Cʜᴀɴɴᴇʟ : {CR}</b>"
)
                ccm = f'[🎵]Audio Id : {str(count).zfill(3)}\n**Audio Title :** `{name1} .mp3`\n<blockquote><b>Batch Name :</b> {b_name}</blockquote>\n\n**Extracted by➤**{CR}\n'
                cchtml = f'[🌐]Html Id : {str(count).zfill(3)}\n**Html Title :** `{name1} .html`\n<blockquote><b>Batch Name :</b> {b_name}</blockquote>\n\n**Extracted by➤**{CR}\n'
                  
                if "drive" in url:
                    try:
                        ka = await helper.download(url, name)
                        copy = await bot.send_document(chat_id=channel_id,document=ka, caption=cc1)
                        uploaded_message = copy
                        count+=1
                        os.remove(ka)
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        failed_count += 1
                        continue    
  
                elif ".pdf" in url:
                    if "cwmediabkt99" in url:
                        max_retries = 3  # Define the maximum number of retries
                        retry_delay = 4  # Delay between retries in seconds
                        success = False  # To track whether the download was successful
                        failure_msgs = []  # To keep track of failure messages
                        
                        for attempt in range(max_retries):
                            try:
                                await asyncio.sleep(retry_delay)
                                url = url.replace(" ", "%20")
                                scraper = cloudscraper.create_scraper()
                                response = scraper.get(url)

                                if response.status_code == 200:
                                    with open(f'{name}.pdf', 'wb') as file:
                                        file.write(response.content)
                                    await asyncio.sleep(retry_delay)  # Optional, to prevent spamming
                                    copy = await bot.send_document(chat_id=channel_id, document=f'{name}.pdf', caption=cc1)
                                    uploaded_message = copy
                                    count += 1
                                    os.remove(f'{name}.pdf')
                                    success = True
                                    break  # Exit the retry loop if successful
                                else:
                                    failure_msg = await m.reply_text(f"Attempt {attempt + 1}/{max_retries} failed: {response.status_code} {response.reason}")
                                    failure_msgs.append(failure_msg)
                                    
                            except Exception as e:
                                failure_msg = await m.reply_text(f"Attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                                failure_msgs.append(failure_msg)
                                await asyncio.sleep(retry_delay)
                                continue 
                        for msg in failure_msgs:
                            await msg.delete()
                        if not success:
                            failed_count += 1
                            
                    else:
                        try:
                            cmd = f'yt-dlp -o "{name}.pdf" "{url}"'
                            download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                            os.system(download_cmd)
                            copy = await bot.send_document(chat_id=channel_id, document=f'{name}.pdf', caption=cc1)
                            uploaded_message = copy
                            count += 1
                            os.remove(f'{name}.pdf')
                        except FloodWait as e:
                            await m.reply_text(str(e))
                            time.sleep(e.x)
                            failed_count += 1
                            continue    

                elif ".ws" in url and  url.endswith(".ws"):
                    try:
                        await helper.pdf_download(f"{api_url}utkash-ws?url={url}&authorization={api_token}",f"{name}.html")
                        time.sleep(1)
                        uploaded_message = await bot.send_document(chat_id=channel_id, document=f"{name}.html", caption=cchtml)
                        os.remove(f'{name}.html')
                        count += 1
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        failed_count += 1
                        continue    
                            
                elif any(ext in url for ext in [".jpg", ".jpeg", ".png"]):
                    try:
                        ext = url.split('.')[-1]
                        cmd = f'yt-dlp -o "{name}.{ext}" "{url}"'
                        download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                        os.system(download_cmd)
                        copy = await bot.send_photo(chat_id=channel_id, photo=f'{name}.{ext}', caption=ccimg)
                        uploaded_message = copy
                        count += 1
                        os.remove(f'{name}.{ext}')
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        failed_count += 1
                        continue    

                elif any(ext in url for ext in [".mp3", ".wav", ".m4a"]):
                    try:
                        ext = url.split('.')[-1]
                        cmd = f'yt-dlp -x --audio-format {ext} -o "{name}.{ext}" "{url}"'
                        download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                        os.system(download_cmd)
                        uploaded_message = await bot.send_document(chat_id=channel_id, document=f'{name}.{ext}', caption=cc1)
                        os.remove(f'{name}.{ext}')
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        failed_count += 1
                        continue    
                    
                elif 'encrypted.m' in url:    
                    Show = f"<i><b>Video APPX Encrypted Downloading</b></i>\n<blockquote><b>{str(count).zfill(3)}) {name1}</b></blockquote>"
                    prog = await bot.send_message(channel_id, Show, disable_web_page_preview=True)
                    try:

                        res_file = await helper.download_and_decrypt_video(url, cmd, name, appxkey)  
                        filename = res_file  
                        await prog.delete(True) 
                        if os.path.exists(filename):
                            uploaded_message = await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                            count += 1
                        else:
                            await bot.send_message(channel_id, f"❌ {str(count).zfill(3)} — {'PDF' if '.pdf' in link0.lower() else 'Download'} failed")
                            failed_count += 1
                            count += 1
                            continue
                        
                        
                    except Exception as e:
                        await bot.send_message(channel_id, f"❌ {str(count).zfill(3)} — {'PDF' if '.pdf' in link0.lower() else 'Download'} failed")
                        count += 1
                        failed_count += 1
                        continue
                    

                elif 'drmcdni' in url or 'drm/wv' in url:
                    Show = f"<i><b>🎬 Preparing Your Video</b></i>\n<blockquote><b>{str(count).zfill(3)}) {name1}</b></blockquote>"
                    prog = await bot.send_message(channel_id, Show, disable_web_page_preview=True)
                    res_file = await helper.decrypt_and_merge_video(mpd, keys_string, path, name, raw_text2)
                    filename = res_file
                    await prog.delete(True)
                    uploaded_message = await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                    count += 1
                    await asyncio.sleep(1)
                    continue
     
             

             
                else:
                    Show = f"<i><b>🎬 Preparing Your Video</b></i>\n<blockquote><b>{str(count).zfill(3)}) {name1}</b></blockquote>"
                    prog = await bot.send_message(channel_id, Show, disable_web_page_preview=True)
                    async def update_download_progress(percent, speed, eta):
                        if status_message:
                            await status_message.edit_text(
                                f"<blockquote><b>🎯Target Batch : {b_name}</b></blockquote>\n"
                                "🟢 <b>STATUS: RUNNING</b>\n"
                                f"📊 Progress: <code>{count - arg + 1}/{len(links) - arg + 1}</code>\n"
                                f"📥 Downloading: <code>{percent:.1f}%</code>\n"
                                + (f"⚡ Speed: <code>{speed}</code>\n" if speed else "")
                                + (f"⏳ ETA: <code>{eta}</code>\n" if eta else "")
                                + f"🎬 Current: {name1[:80]}\n"
                                + "📱 Uploads are going to your Set Channel."
                            )
                    res_file = await helper.download_video(
                        url, cmd, name,
                        progress_callback=update_download_progress if status_message else None
                    )
                    filename = res_file
                    await prog.delete(True)
                    uploaded_message = await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                    count += 1
                    await asyncio.sleep(1)
                
            except Exception as e:
                await bot.send_message(channel_id, f"❌ {str(count).zfill(3)} — {'PDF' if '.pdf' in link0.lower() else 'Download'} failed")
                helper.cleanup_task_files(name)
                count += 1
                failed_count += 1
                continue
            finally:
                if uploaded_message is not None:
                    lower_source = link0.lower()
                    item_kind = "pdf" if ".pdf" in lower_source else (
                        "image" if any(ext in lower_source for ext in (".jpg", ".jpeg", ".png")) else (
                            "document" if any(ext in lower_source for ext in (".html", ".zip", ".mp3", ".wav", ".m4a")) else "video"
                        )
                    )
                    db.record_upload_message(job_id, i + 1, uploaded_message.id, name1, item_kind, channel_id)
                item_state = "failed" if failed_count > failed_before_item else "completed"
                if db.mark_upload_item(job_id, i + 1, item_state):
                    completed_indexes.add(i + 1)
                else:
                    db.update_upload_job(job_id, {"status": "paused", "current_index": i + 1})
                    raise RuntimeError("MongoDB checkpoint failed; job paused to prevent skipping an item.")

            # Stop at the first failed item so /resume retries this exact index.
            # Previously failed items were treated as completed and silently skipped.
            if item_state == "failed":
                loop_error = True
                db.update_upload_job(job_id, {"status": "paused", "current_index": i + 1})
                await m.reply_text(
                    f"⚠️ Index ID <code>{i + 1:03d}</code> failed. "
                    f"Job paused here; send <code>/resume</code> to retry it."
                )
                break

    except Exception as e:
        loop_error = True
        db.update_upload_job(job_id, {"status": "paused"})
        await m.reply_text(f"⚠️ Job paused safely. Send /resume to continue.\n<code>{e}</code>")
        time.sleep(2)
    finally:
        active_upload_jobs.discard(job_id)

    if not loop_error and not db.complete_upload_job(job_id, "completed"):
        loop_error = True
        db.update_upload_job(job_id, {"status": "paused"})
    if isinstance(thumb, str) and thumb not in ("/d", "no") and os.path.exists(thumb):
        try:
            os.remove(thumb)
        except Exception:
            pass
    success_count = len(links) - failed_count
    if not loop_error:
        try:
            index_pages = await publish_batch_index(bot, channel_id, b_name, job_id)
            if index_pages:
                await m.reply_text(f"📚 Clickable batch index published: <b>{index_pages}</b> page(s).")
        except Exception as index_error:
            print(f"Batch index publish failed for {job_id}: {index_error}")
            await m.reply_text(
                "⚠️ Upload completed, but the clickable index could not be published. "
                f"Error: <code>{index_error}</code>"
            )
    video_count = v2_count + mpd_count + m3u8_count + yt_count + drm_count + zip_count + other_count
    if raw_text7 == "/d":
        await bot.send_message(
    channel_id,
    (
        ("<b>⚠️ ᴘʀᴏᴄᴇꜱꜱ ᴘᴀᴜꜱᴇᴅ</b>\n\n" if loop_error else "<b>📬 ᴘʀᴏᴄᴇꜱꜱ ᴄᴏᴍᴘʟᴇᴛᴇᴅ</b>\n\n") +
        "<blockquote><b>📚 ʙᴀᴛᴄʜ ɴᴀᴍᴇ :</b> "
        f"{b_name}</blockquote>\n"
        
        "╭────────────────\n"
        f"├ 🖇️ ᴛᴏᴛᴀʟ ᴜʀʟꜱ : <code>{len(links)}</code>\n"
        f"├ ✅ ꜱᴜᴄᴄᴇꜱꜱꜰᴜʟ : <code>{success_count}</code>\n"
        f"├ ❌ ꜰᴀɪʟᴇᴅ : <code>{failed_count}</code>\n"
        "╰────────────────\n\n"

        "╭──────── 📦 ᴄᴀᴛᴇɢᴏʀʏ ────────\n"
        f"├ 🎞️ ᴠɪᴅᴇᴏꜱ : <code>{video_count}</code>\n"
        f"├ 📑 ᴘᴅꜰꜱ : <code>{pdf_count}</code>\n"
        f"├ 🖼️ ɪᴍᴀɢᴇꜱ : <code>{img_count}</code>\n"
        "╰────────────────────────────\n\n"
        
        "<i>ᴇxᴛʀᴀᴄᴛᴇᴅ ʙʏ ᴡɪᴢᴀʀᴅ ʙᴏᴛꜱ 🤖</i>"
    )
)

    else:
        await bot.send_message(channel_id, f"<b>{'⚠️ Job Paused' if loop_error else '-┈━═.•°✅ Completed ✅°•.═━┈-'}</b>\n<blockquote><b>🎯Batch Name : {b_name}</b></blockquote>\n<blockquote>🔗 Total URLs: {len(links)} \n┃   ┠🔴 Total Failed URLs: {failed_count}\n┃   ┠🟢 Total Successful URLs: {success_count}\n┃   ┃   ┠🎥 Total Video URLs: {video_count}\n┃   ┃   ┠📄 Total PDF URLs: {pdf_count}\n┃   ┃   ┠📸 Total IMAGE URLs: {img_count}</blockquote>\n")
        if status_message:
            try:
                await status_message.edit_text(
                    f"<blockquote><b>🎯Target Batch : {b_name}</b></blockquote>\n"
                    f"{'⚠️ <b>STATUS: PAUSED</b>' if loop_error else '✅ <b>STATUS: COMPLETED</b>'}\n"
                    f"📊 Total URLs: <code>{len(links)}</code>\n"
                    f"✅ Successful: <code>{success_count}</code>\n"
                    f"❌ Failed: <code>{failed_count}</code>\n"
                    "📱 Check your Set Channel for uploaded files."
                )
            except Exception as status_error:
                print(f"Final status update failed: {status_error}")
        if loop_error:
            await bot.send_message(m.chat.id, f"<blockquote><b>⚠️ Job paused. Send /resume to continue.</b></blockquote>")
        else:
            await bot.send_message(m.chat.id, f"<blockquote><b>✅ Your Task is completed, please check your Set Channel📱</b></blockquote>")




@bot.on_message(filters.command(["resume"]) & filters.private)
async def resume_upload_handler(client: Client, m: Message):
    if not m.from_user or not db.is_user_authorized(m.from_user.id, client.me.username):
        await m.reply_text("❌ You are not authorized to use this command.")
        return
    args = (m.text or "").split()
    job = None
    resume_index = None
    resume_indexes = None
    if len(args) == 1:
        job = db.get_latest_upload_job(m.from_user.id, client.me.username)
    elif len(args) == 2 and re.fullmatch(r"\d+(?:,\d+)*", args[1]):
        job = db.get_latest_upload_job(m.from_user.id, client.me.username)
        resume_indexes = [int(x) for x in args[1].split(",")]
        if len(set(resume_indexes)) != len(resume_indexes):
            await m.reply_text("❌ Duplicate Index IDs are not allowed.")
            return
        resume_index = min(resume_indexes)
    else:
        job = db.get_upload_job(args[1], m.from_user.id, client.me.username)
        if len(args) >= 3:
            if not args[2].isdigit():
                await m.reply_text("Usage: /resume [INDEX_ID or INDEX_ID,INDEX_ID] or /resume JOB_ID INDEX_ID")
                return
            resume_index = int(args[2])
    if not job:
        await m.reply_text("❌ No pending saved job found. Start a new /drm upload first.")
        return

    job_id = str(job.get("job_id", "unknown"))
    await m.reply_text(
        f"♻️ Resume request received for job <code>{job_id}</code>. "
        "Checkpoint verify karke upload restart kar raha hoon..."
    )

    async def _run_saved_resume():
        try:
            await txt_handler(client, m, resume_job=job, resume_index=resume_index, resume_indexes=resume_indexes)
        except Exception as e:
            print(f"[RESUME] Job {job_id} failed: {type(e).__name__}: {e}")
            try:
                db.update_upload_job(job_id, {"status": "paused"})
            except Exception as db_error:
                print(f"[RESUME] Could not mark job paused: {db_error}")
            try:
                await client.send_message(
                    m.chat.id,
                    f"❌ Resume failed for job <code>{job_id}</code>:\n"
                    f"<code>{type(e).__name__}: {e}</code>\n"
                    "Job checkpoint محفوظ hai; fix ke baad dobara /resume kar sakte ho."
                )
            except Exception as notify_error:
                print(f"[RESUME] Could not notify user: {notify_error}")

    asyncio.create_task(_run_saved_resume())


async def auto_resume_upload_jobs():
    await asyncio.sleep(3)
    for job in db.get_running_upload_jobs((await bot.get_me()).username):
        try:
            original = await bot.get_messages(int(job["chat_id"]), int(job["command_message_id"]))
            if not original or not original.from_user or int(original.from_user.id) != int(job["user_id"]):
                db.update_upload_job(job["job_id"], {"status": "paused"})
                await bot.send_message(int(job["chat_id"]),
                    f"⚠️ Saved job <code>{job['job_id']}</code> needs manual resume. Send /resume.")
                continue
            asyncio.create_task(txt_handler(bot, original, resume_job=job))
            await asyncio.sleep(2)
        except Exception as e:
            print(f"Auto-resume failed for job {job.get('job_id')}: {e}")


@bot.on_message(filters.text & filters.private)
async def text_handler(bot: Client, m: Message):
    if m.from_user.is_bot:
        return
    links = m.text
    path = None
    match = re.search(r'https?://\S+', links)
    if match:
        link = match.group(0)
    else:
        await m.reply_text("<pre><code>Invalid link format.</code></pre>")
        return
        
    editable = await m.reply_text(f"<pre><code>**🔹Processing your link...\n🔁Please wait...⏳**</code></pre>")
    await m.delete()

    await editable.edit(f"╭━━━━❰ᴇɴᴛᴇʀ ʀᴇꜱᴏʟᴜᴛɪᴏɴ❱━━➣ \n┣━━⪼ send `144`\n┣━━⪼ send `240`\n┣━━⪼ send `360`\n┣━━⪼ send `480`\n┣━━⪼ send `720`\n┣━━⪼ send `1080`\n╰━━⌈⚡[`{CREDIT}`]⚡⌋━━➣ ")
    input2: Message = await bot.listen(editable.chat.id, filters=filters.text & filters.user(m.from_user.id))
    raw_text2 = input2.text
    quality = f"{raw_text2}p"
    await input2.delete(True)
    try:
        if raw_text2 == "144":
            res = "256x144"
        elif raw_text2 == "240":
            res = "426x240"
        elif raw_text2 == "360":
            res = "640x360"
        elif raw_text2 == "480":
            res = "854x480"
        elif raw_text2 == "720":
            res = "1280x720"
        elif raw_text2 == "1080":
            res = "1920x1080" 
        else: 
            res = "UN"
    except Exception:
            res = "UN"
          
   
    raw_text4 = "working_token"
    thumb = "/d"
    count =0
    arg =1
    channel_id = m.chat.id
    try:
            Vxy = link.replace("file/d/","uc?export=download&id=").replace("www.youtube-nocookie.com/embed", "youtu.be").replace("?modestbranding=1", "").replace("/view?usp=sharing","")
            url = Vxy

            name1 = links.replace("(", "[").replace(")", "]").replace("_", "").replace("\t", "").replace(":", "").replace("/", "").replace("+", "").replace("#", "").replace("|", "").replace("@", "").replace("*", "").replace(".", "").replace("https", "").replace("http", "").strip()
            name = f'{name1[:60]}'
            
            if "mgconcept.classx.co.in/courses/" in url:
                cmd = f'yt-dlp -o "{name}.%(ext)s" --no-warning "{url}"'

            elif "acecwply" in url:
                cmd = f'yt-dlp -o "{name}.%(ext)s" -f "bestvideo[height<={raw_text2}]+bestaudio" --hls-prefer-ffmpeg --no-keep-video --remux-video mkv --no-warning "{url}"'

            elif "https://cpvod.testbook.com/" in url or "classplusapp.com/drm/" in url:
                url = url.replace("https://cpvod.testbook.com/","https://media-cdn.classplusapp.com/drm/")
                url = f"https://covercel.vercel.app/extract_keys?url={url}@bots_updatee&user_id=7793257011"
                mpd, keys = helper.get_mps_and_keys(url)
                url = mpd
                keys_string = " ".join([f"--key {key}" for key in keys])

            elif "https://static-trans-v1.classx.co.in" in url or "https://static-trans-v2.classx.co.in" in url:
                base_with_params, signature = url.split("*")

                base_clean = base_with_params.split(".mkv")[0] + ".mkv"

                if "static-trans-v1.classx.co.in" in url:
                    base_clean = base_clean.replace("https://static-trans-v1.classx.co.in", "https://appx-transcoded-videos-mcdn.akamai.net.in")
                elif "static-trans-v2.classx.co.in" in url:
                    base_clean = base_clean.replace("https://static-trans-v2.classx.co.in", "https://transcoded-videos-v2.classx.co.in")

                url = f"{base_clean}*{signature}"
            
            elif "https://static-rec.classx.co.in/drm/" in url:
                base_with_params, signature = url.split("*")

                base_clean = base_with_params.split("?")[0]

                base_clean = base_clean.replace("https://static-rec.classx.co.in", "https://appx-recordings-mcdn.akamai.net.in")

                url = f"{base_clean}*{signature}"

            elif "https://static-wsb.classx.co.in/" in url:
                clean_url = url.split("?")[0]

                clean_url = clean_url.replace("https://static-wsb.classx.co.in", "https://appx-wsb-gcp-mcdn.akamai.net.in")

                url = clean_url

            elif "https://static-db.classx.co.in/" in url:
                if "*" in url:
                    base_url, key = url.split("*", 1)
                    base_url = base_url.split("?")[0]
                    base_url = base_url.replace("https://static-db.classx.co.in", "https://appxcontent.kaxa.in")
                    url = f"{base_url}*{key}"
                else:
                    base_url = url.split("?")[0]
                    url = base_url.replace("https://static-db.classx.co.in", "https://appxcontent.kaxa.in")


            elif "https://static-db-v2.classx.co.in/" in url:
                if "*" in url:
                    base_url, key = url.split("*", 1)
                    base_url = base_url.split("?")[0]
                    base_url = base_url.replace("https://static-db-v2.classx.co.in", "https://appx-content-v2.classx.co.in")
                    url = f"{base_url}*{key}"
                else:
                    base_url = url.split("?")[0]
                    url = base_url.replace("https://static-db-v2.classx.co.in", "https://appx-content-v2.classx.co.in")

            elif "classplusapp" in url:
                signed_api = f"https://covercel.vercel.app/extract_keys?url={url}@bots_updatee&user_id=7793257011"
                response = requests.get(signed_api, timeout=20)
                url = response.text.strip()
                url = response.json()['url']  

            elif "tencdn.classplusapp" in url:
                headers = {'host': 'api.classplusapp.com', 'x-access-token': f'{cptoken}', 'accept-language': 'EN', 'api-version': '18', 'app-version': '1.4.73.2', 'build-number': '35', 'connection': 'Keep-Alive', 'content-type': 'application/json', 'device-details': 'Xiaomi_Redmi 7_SDK-32', 'device-id': 'c28d3cb16bbdac01', 'region': 'IN', 'user-agent': 'Mobile-Android', 'webengage-luid': '00000187-6fe4-5d41-a530-26186858be4c', 'accept-encoding': 'gzip'}
                params = {"url": f"{url}"}
                response = requests.get('https://api.classplusapp.com/cams/uploader/video/jw-signed-url', headers=headers, params=params)
                url = response.json()['url']  

            elif 'videos.classplusapp' in url:
                url = requests.get(f'https://api.classplusapp.com/cams/uploader/video/jw-signed-url?url={url}', headers={'x-access-token': f'{cptoken}'}).json()['url']
            
            elif 'media-cdn.classplusapp.com' in url or 'media-cdn-alisg.classplusapp.com' in url or 'media-cdn-a.classplusapp.com' in url: 
                headers = {'host': 'api.classplusapp.com', 'x-access-token': f'{cptoken}', 'accept-language': 'EN', 'api-version': '18', 'app-version': '1.4.73.2', 'build-number': '35', 'connection': 'Keep-Alive', 'content-type': 'application/json', 'device-details': 'Xiaomi_Redmi 7_SDK-32', 'device-id': 'c28d3cb16bbdac01', 'region': 'IN', 'user-agent': 'Mobile-Android', 'webengage-luid': '00000187-6fe4-5d41-a530-26186858be4c', 'accept-encoding': 'gzip'}
                params = {"url": f"{url}"}
                response = requests.get('https://api.classplusapp.com/cams/uploader/video/jw-signed-url', headers=headers, params=params)
                url   = response.json()['url']

            elif "childId" in url and "parentId" in url:
                    url = f"https://anonymouspwplayer-0e5a3f512dec.herokuapp.com/pw?url={url}&token={raw_text4}"
                           
            elif "d1d34p8vz63oiq" in url or "sec1.pw.live" in url:
                url = f"https://anonymouspwplayer-b99f57957198.herokuapp.com/pw?url={url}?token={raw_text4}"

            if ".pdf*" in url:
                url = f"https://dragoapi.vercel.app/pdf/{url}"
            
            elif 'encrypted.m' in url:
                appxkey = url.split('*')[1]
                url = url.split('*')[0]

            if "youtu" in url:
                ytf = f"bv*[height<={raw_text2}][ext=mp4]+ba[ext=m4a]/b[height<=?{raw_text2}]"
            elif "embed" in url:
                ytf = f"bestvideo[height<={raw_text2}]+bestaudio/best[height<={raw_text2}]"
            else:
                ytf = f"bv[height<={raw_text2}]+ba/b[height<={raw_text2}]/best"
           
            if "jw-prod" in url:
                cmd = f'yt-dlp -o "{name}.mp4" "{url}"'
            elif "webvideos.classplusapp." in url:
               cmd = f'yt-dlp --add-header "referer:https://web.classplusapp.com/" --add-header "x-cdn-tag:empty" -f "{ytf}" "{url}" -o "{name}.mp4"'
            elif "youtube.com" in url or "youtu.be" in url:
                cmd = f'yt-dlp --cookies youtube_cookies.txt -f "{ytf}" "{url}" -o "{name}".mp4'
            else:
                cmd = f'yt-dlp -f "{ytf}" "{url}" -o "{name}.mp4"'

            try:
                cc = f'**🎞️ Title `{name} [{res}].mp4`\n\n🖇️LNK : <a href="{link}">Click Here</a>\n\n🎓 Uploaded By» {CREDIT}**'
                cc1 = f'**📑 Title» `{name}`\n\n🖇️ LNK : <a href="{link}">Click Here</a>\n\n🎓 Uploaded By {CREDIT}**'
                  
                if "drive" in url:
                    try:
                        ka = await helper.download(url, name)
                        copy = await bot.send_document(chat_id=m.chat.id,document=ka, caption=cc1)
                        count+=1
                        os.remove(ka)
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        pass

                elif ".pdf" in url:
                    if "cwmediabkt99" in url:
                        max_retries = 15  # Define the maximum number of retries
                        retry_delay = 4  # Delay between retries in seconds
                        success = False  # To track whether the download was successful
                        failure_msgs = []  # To keep track of failure messages
                        
                        for attempt in range(max_retries):
                            try:
                                await asyncio.sleep(retry_delay)
                                url = url.replace(" ", "%20")
                                scraper = cloudscraper.create_scraper()
                                response = scraper.get(url)

                                if response.status_code == 200:
                                    with open(f'{name}.pdf', 'wb') as file:
                                        file.write(response.content)
                                    await asyncio.sleep(retry_delay)  # Optional, to prevent spamming
                                    copy = await bot.send_document(chat_id=m.chat.id, document=f'{name}.pdf', caption=cc1)
                                    os.remove(f'{name}.pdf')
                                    success = True
                                    break  # Exit the retry loop if successful
                                else:
                                    failure_msg = await m.reply_text(f"Attempt {attempt + 1}/{max_retries} failed: {response.status_code} {response.reason}")
                                    failure_msgs.append(failure_msg)
                                    
                            except Exception as e:
                                failure_msg = await m.reply_text(f"Attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                                failure_msgs.append(failure_msg)
                                await asyncio.sleep(retry_delay)
                                continue 

                        # Delete all failure messages if the PDF is successfully downloaded
                        for msg in failure_msgs:
                            await msg.delete()
                            
                        if not success:
                            # Send the final failure message if all retries fail
                            await m.reply_text(f"Failed to download PDF after {max_retries} attempts.\n⚠️**Downloading Failed**⚠️\n**Name** =>> {str(count).zfill(3)} {name1}\n**Url** =>> {link0}", disable_web_page_preview)
                            
                    else:
                        try:
                            cmd = f'yt-dlp -o "{name}.pdf" "{url}"'
                            download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                            os.system(download_cmd)
                            copy = await bot.send_document(chat_id=m.chat.id, document=f'{name}.pdf', caption=cc1)
                            os.remove(f'{name}.pdf')
                        except FloodWait as e:
                            await m.reply_text(str(e))
                            time.sleep(e.x)
                            pass   

                elif any(ext in url for ext in [".mp3", ".wav", ".m4a"]):
                    try:
                        ext = url.split('.')[-1]
                        cmd = f'yt-dlp -x --audio-format {ext} -o "{name}.{ext}" "{url}"'
                        download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                        os.system(download_cmd)
                        await bot.send_document(chat_id=m.chat.id, document=f'{name}.{ext}', caption=cc1)
                        os.remove(f'{name}.{ext}')
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        pass

                elif any(ext in url for ext in [".jpg", ".jpeg", ".png"]):
                    try:
                        ext = url.split('.')[-1]
                        cmd = f'yt-dlp -o "{name}.{ext}" "{url}"'
                        download_cmd = f"{cmd} -R 25 --fragment-retries 25"
                        os.system(download_cmd)
                        copy = await bot.send_photo(chat_id=m.chat.id, photo=f'{name}.{ext}', caption=cc1)
                        count += 1
                        os.remove(f'{name}.{ext}')
                    except FloodWait as e:
                        await m.reply_text(str(e))
                        time.sleep(e.x)
                        pass
                                
                elif 'encrypted.m' in url:    
                    Show = f"**⚡Dᴏᴡɴʟᴏᴀᴅɪɴɢ Sᴛᴀʀᴛᴇᴅ...⏳**\n" \
                           f"🔗𝐋𝐢𝐧𝐤 » {url}\n" \
                           f"✦𝐁𝐨𝐭 𝐌𝐚𝐝𝐞 𝐁𝐲 ✦ {CREDIT}"
                    prog = await m.reply_text(Show, disable_web_page_preview=True)
                    res_file = await helper.download_and_decrypt_video(url, cmd, name, appxkey)  
                    filename = res_file  
                    await prog.delete(True)  
                    await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                    await asyncio.sleep(1)  
                    pass

                elif 'drmcdni' in url or 'drm/wv' in url:
                    Show = f"**⚡Dᴏᴡɴʟᴏᴀᴅɪɴɢ Sᴛᴀʀᴛᴇᴅ...⏳**\n" \
                           f"🖇️ LNK » {url}\n" \
                           f"🎓 Uploaded By » {CREDIT}"
                    prog = await m.reply_text(Show, disable_web_page_preview=True)
                    res_file = await helper.decrypt_and_merge_video(mpd, keys_string, path, name, raw_text2)
                    filename = res_file
                    await prog.delete(True)
                    await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                    await asyncio.sleep(1)
                    pass

                else:
                    Show = f"**🚀Dᴏᴡɴʟᴏᴀᴅɪɴɢ Sᴛᴀʀᴛᴇᴅ **\n" \
                           f"🔗 𝐋𝐢𝐧𝐤 » {url}\n" \
                           f"✦ Uploader {CREDIT}"
                    prog = await m.reply_text(Show, disable_web_page_preview=True)
                    res_file = await helper.download_video(url, cmd, name)
                    filename = res_file
                    await prog.delete(True)
                    await helper.send_vid(bot, m, cc, filename, thumb, name, prog, channel_id, watermark=watermark)
                    time.sleep(1)
                
            except Exception as e:
                    await m.reply_text(f"⚠️𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝𝐢𝐧𝐠 𝐈𝐧𝐭𝐞𝐫𝐮𝐩𝐭𝐞𝐝\n\n🔗𝐋𝐢𝐧𝐤 » `{link}`\n\n<blockquote><b><i>⚠️Failed Reason »**__\n{str(e)}</i></b></blockquote>")
                    helper.cleanup_task_files(name)
                    pass

    except Exception as e:
        await m.reply_text(str(e))

def notify_owner():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": OWNER_ID,
        "text": "Bᴏᴛ Iꜱ Lɪᴠᴇ Nᴏᴡ 🤖"
    }
    requests.post(url, data=data)


def reset_and_set_commands():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/setMyCommands"
    # Reset
    requests.post(url, json={"commands": []})
    # Set new
    commands = [
    {"command": "start", "description": "✅ ᴄʜᴇᴄᴋ ɪꜰ ᴛʜᴇ ʙᴏᴛ ɪꜱ ᴀʟɪᴠᴇ"},
    {"command": "drm", "description": "📄 ᴜᴘʟᴏᴀᴅ ᴀ .ᴛxᴛ ꜰɪʟᴇ"},
    {"command": "resume", "description": "♻️ Resume a saved upload job"},
    {"command": "stop", "description": "⏹ ᴛᴇʀᴍɪɴᴀᴛᴇ ᴛʜᴇ ᴏɴɢᴏɪɴɢ ᴘʀᴏᴄᴇꜱꜱ"},
    {"command": "reset", "description": "♻️ ʀᴇꜱᴇᴛ ᴛʜᴇ ʙᴏᴛ"},
    {"command": "cookies", "description": "🍪 ᴜᴘʟᴏᴀᴅ ʏᴏᴜᴛᴜʙᴇ ᴄᴏᴏᴋɪᴇꜱ"},
    {"command": "t2h", "description": "📑 → 🌐 HTML converter"},
    {"command": "t2t", "description": "📝 ᴛᴇxᴛ → .ᴛxᴛ ɢᴇɴᴇʀᴀᴛᴏʀ"},
    {"command": "id", "description": "🆔 ɢᴇᴛ ʏᴏᴜʀ ᴜꜱᴇʀ ɪᴅ"},
    {"command": "add", "description": "▶️ Add Auth "},
    {"command": "info", "description": "ℹ️ ᴄʜᴇᴄᴋ ʏᴏᴜʀ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ"},
    {"command": "remove", "description": "⏸️ Remove Auth "},
    {"command": "users", "description": "👨‍👨‍👧‍👦 All Users"},
]

    requests.post(url, json={"commands": commands})
    



async def run_bot_lifecycle():
    # Telegram may temporarily rate-limit bot authorization after rapid restarts.
    while True:
        try:
            print("Starting Pyrogram Telegram client...")
            await bot.start()
            break
        except Exception as startup_error:
            # Pyrogram versions may expose FloodWait through different aliases.
            if startup_error.__class__.__name__ != "FloodWait":
                raise
            wait_seconds = int(
                getattr(startup_error, "value", None)
                or getattr(startup_error, "x", 60)
            )
            wait_seconds = max(1, wait_seconds)
            print(
                f"Telegram startup FloodWait: waiting {wait_seconds + 5}s before retry",
                flush=True,
            )
            try:
                await bot.disconnect()
            except Exception as disconnect_error:
                print(f"Telegram disconnect cleanup: {disconnect_error}", flush=True)
            await asyncio.sleep(wait_seconds + 5)

    print(f"Telegram bot connected successfully as @{bot.me.username}")
    # Resume saved jobs only after Pyrogram has fully started.
    asyncio.create_task(auto_resume_upload_jobs())
    await idle()
    await bot.stop()


if __name__ == "__main__":
    reset_and_set_commands()
    notify_owner()
    # Use Pyrogram's own event-loop runner; do not nest asyncio.run().
    bot.run(run_bot_lifecycle())
