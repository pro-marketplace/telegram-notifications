"""
Telegram Notifications Extension

Отправка уведомлений через Telegram Bot API.
Уведомления о заказах, статусах, напоминания и т.д.
"""

import json
import os
from datetime import datetime

import telebot


# =============================================================================
# CONFIGURATION
# =============================================================================

def get_bot_token() -> str:
    """Get Telegram bot token."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN not configured")
    return token


def get_default_chat_id() -> str:
    """Get default chat ID for notifications."""
    return os.environ.get("TELEGRAM_CHAT_ID", "")


def get_bot() -> telebot.TeleBot:
    """Create bot instance."""
    return telebot.TeleBot(get_bot_token())


# =============================================================================
# CORS HELPERS
# =============================================================================

def get_cors_headers() -> dict:
    allowed_origins = os.environ.get("ALLOWED_ORIGINS", "*")
    return {
        "Access-Control-Allow-Origin": allowed_origins,
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
    }


def cors_response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {**get_cors_headers(), "Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def options_response() -> dict:
    return {
        "statusCode": 204,
        "headers": get_cors_headers(),
        "body": "",
    }


# =============================================================================
# ACTION HANDLERS
# =============================================================================

def handle_send(body: dict) -> dict:
    """
    POST ?action=send
    Send text message.
    """
    text = body.get("text", "").strip()
    chat_id = body.get("chat_id") or get_default_chat_id()
    parse_mode = body.get("parse_mode", "HTML")
    silent = body.get("silent", False)

    if not text:
        return cors_response(400, {"error": "text is required"})

    if not chat_id:
        return cors_response(400, {"error": "chat_id is required"})

    if len(text) > 4096:
        return cors_response(400, {"error": "Message too long (max 4096 characters)"})

    try:
        bot = get_bot()
        result = bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode=parse_mode,
            disable_notification=silent,
            disable_web_page_preview=True,
        )
        return cors_response(200, {
            "success": True,
            "message_id": result.message_id,
        })
    except telebot.apihelper.ApiTelegramException as e:
        return cors_response(400, {
            "error": e.description,
            "error_code": e.error_code,
        })
    except Exception as e:
        return cors_response(500, {"error": str(e)})


def handle_send_photo(body: dict) -> dict:
    """
    POST ?action=send-photo
    Send photo with caption.
    """
    photo_url = body.get("photo_url", "").strip()
    caption = body.get("caption", "").strip()
    chat_id = body.get("chat_id") or get_default_chat_id()
    parse_mode = body.get("parse_mode", "HTML")

    if not photo_url:
        return cors_response(400, {"error": "photo_url is required"})

    if not chat_id:
        return cors_response(400, {"error": "chat_id is required"})

    try:
        bot = get_bot()
        result = bot.send_photo(
            chat_id=chat_id,
            photo=photo_url,
            caption=caption if caption else None,
            parse_mode=parse_mode,
        )
        return cors_response(200, {
            "success": True,
            "message_id": result.message_id,
        })
    except telebot.apihelper.ApiTelegramException as e:
        return cors_response(400, {
            "error": e.description,
            "error_code": e.error_code,
        })
    except Exception as e:
        return cors_response(500, {"error": str(e)})


def handle_test(body: dict) -> dict:
    """
    POST ?action=test
    Send test message to verify configuration.
    """
    chat_id = body.get("chat_id") or get_default_chat_id()

    if not chat_id:
        return cors_response(400, {"error": "chat_id is required"})

    text = f"""<b>Тестовое сообщение</b>

Если вы видите это сообщение — Telegram-уведомления настроены правильно!

<i>Время: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</i>"""

    try:
        bot = get_bot()
        result = bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
        )
        return cors_response(200, {
            "success": True,
            "message": "Test message sent",
            "message_id": result.message_id,
        })
    except telebot.apihelper.ApiTelegramException as e:
        return cors_response(400, {
            "error": e.description,
            "error_code": e.error_code,
        })
    except Exception as e:
        return cors_response(500, {"error": str(e)})


# =============================================================================
# MAIN HANDLER
# =============================================================================

def handler(event: dict, context) -> dict:
    """Main entry point."""
    method = event.get("httpMethod", "GET")

    if method == "OPTIONS":
        return options_response()

    params = event.get("queryStringParameters") or {}
    action = params.get("action", "")

    body = {}
    if method == "POST":
        raw_body = event.get("body", "{}")
        try:
            body = json.loads(raw_body) if raw_body else {}
        except json.JSONDecodeError:
            return cors_response(400, {"error": "Invalid JSON"})

    if action == "send" and method == "POST":
        return handle_send(body)
    elif action == "send-photo" and method == "POST":
        return handle_send_photo(body)
    elif action == "test" and method == "POST":
        return handle_test(body)
    else:
        return cors_response(400, {"error": f"Unknown action: {action}"})
