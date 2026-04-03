#!/usr/bin/env python3
"""
FREE FIRE BAN TELEGRAM BOT - 30D + PERM
Commands: /ban <token> 30d    या   /ban <token> perm
WITH OWNER APPROVAL SYSTEM
"""

import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
import sys
import json
import os
from datetime import datetime

sys.path.append('.')
# Import ban tool (save previous code as ban_tool.py)
from ban_tool import ban, format_telegram_message

# Bot Token
BOT_TOKEN = "8741750875:AAErBz72s6AHeJDeREtppZBzhKXSqtGwMoA"

# Owner Telegram User ID (अपना Telegram User ID डालो)
OWNER_ID = 8651588471  # 🔴 इसे अपने Telegram User ID से बदलो!

# File to store pending approvals
PENDING_FILE = "pending_approvals.json"

# Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Store pending approvals
pending_approvals = {}

def load_pending():
    """Load pending approvals from file"""
    global pending_approvals
    if os.path.exists(PENDING_FILE):
        try:
            with open(PENDING_FILE, 'r') as f:
                pending_approvals = json.load(f)
        except:
            pending_approvals = {}

def save_pending():
    """Save pending approvals to file"""
    with open(PENDING_FILE, 'w') as f:
        json.dump(pending_approvals, f)

# Load pending approvals on startup
load_pending()

async def is_owner(user_id):
    """Check if user is owner"""
    return user_id == OWNER_ID

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command"""
    user_id = update.effective_user.id
    
    welcome = f"""
<span class="tg-spoiler">🟢 FREE FIRE BAN BOT v2.0</span>

<b>👤 Your User ID:</b> <code>{user_id}</code>

<b>Commands:</b>
<code>/ban TOKEN 30d</code>  → 30 Days Ban ⏰
<code>/ban TOKEN perm</code> → Permanent Ban 🔥

<b>Example:</b>
<code>/ban eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 30d</code>

⚠️ <b>Note:</b> All bans need owner approval first!
    """
    
    # Show extra info if owner
    if await is_owner(user_id):
        welcome += f"\n\n✅ <b>You are the OWNER!</b>\nPending approvals: {len(pending_approvals)}"
    
    await update.message.reply_text(welcome, parse_mode='HTML')

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ban command handler with owner approval"""
    user_id = update.effective_user.id
    
    # Check if user is owner
    if await is_owner(user_id):
        # Owner can ban directly
        await process_ban(update, context, user_id)
    else:
        # Normal user - need approval
        await request_approval(update, context, user_id)

async def request_approval(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id):
    """Request owner approval for ban"""
    try:
        args = context.args
        if len(args) < 2:
            await update.message.reply_text(
                '<span class="tg-spoiler">🟢 Usage:</span>\n'
                '<code>/ban TOKEN [30d|perm]</code>',
                parse_mode='HTML'
            )
            return

        token = args[0]
        ban_type = args[1].lower()
        
        if ban_type not in ['30d', 'perm']:
            await update.message.reply_text(
                '<span class="tg-spoiler">🟢 Invalid type! Use:</span>\n'
                '<code>30d</code> या <code>perm</code>',
                parse_mode='HTML'
            )
            return

        # Create approval request ID
        request_id = f"{user_id}_{datetime.now().timestamp()}"
        
        # Store pending request
        pending_approvals[request_id] = {
            'user_id': user_id,
            'token': token,
            'ban_type': ban_type,
            'username': update.effective_user.username or "No username",
            'first_name': update.effective_user.first_name or "Unknown",
            'timestamp': datetime.now().isoformat()
        }
        save_pending()

        # Notify user
        await update.message.reply_text(
            f'<span class="tg-spoiler">⏳ REQUEST SENT TO OWNER</span>\n\n'
            f'<b>Token:</b> <code>{token[:30]}...</code>\n'
            f'<b>Type:</b> {ban_type.upper()}\n'
            f'<b>Status:</b> Waiting for owner approval ⏰\n\n'
            f'You will be notified when approved/rejected!',
            parse_mode='HTML'
        )

        # Notify owner
        await notify_owner(update, context, request_id)

    except Exception as e:
        logger.error(f"Approval request error: {e}")
        await update.message.reply_text(
            '<span class="tg-spoiler">🟢 Error occurred! Please try again.</span>',
            parse_mode='HTML'
        )

async def notify_owner(update: Update, context: ContextTypes.DEFAULT_TYPE, request_id):
    """Send approval request to owner"""
    request = pending_approvals.get(request_id)
    if not request:
        return

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ APPROVE", callback_data=f"approve_{request_id}"),
            InlineKeyboardButton("❌ REJECT", callback_data=f"reject_{request_id}")
        ]
    ])

    message = (
        f"🔔 <b>NEW BAN REQUEST!</b>\n\n"
        f"<b>User:</b> {request['first_name']} (@{request['username']})\n"
        f"<b>User ID:</b> <code>{request['user_id']}</code>\n"
        f"<b>Token:</b> <code>{request['token'][:50]}...</code>\n"
        f"<b>Type:</b> {request['ban_type'].upper()}\n"
        f"<b>Time:</b> {request['timestamp']}\n\n"
        f"<i>Click button to approve or reject</i>"
    )

    try:
        await context.bot.send_message(
            chat_id=OWNER_ID,
            text=message,
            parse_mode='HTML',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Failed to notify owner: {e}")

async def process_ban(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id, token=None, ban_type=None, request_id=None):
    """Process the actual ban"""
    try:
        # If called from approval, get token and ban_type from args
        if token is None and context.args:
            args = context.args
            if len(args) >= 2:
                token = args[0]
                ban_type = args[1].lower()

        if not token or not ban_type:
            await update.message.reply_text(
                '<span class="tg-spoiler">🟢 Invalid request!</span>',
                parse_mode='HTML'
            )
            return

        # Show processing
        processing_msg = await update.message.reply_text(
            f'<span class="tg-spoiler">🟢 Processing {ban_type.upper()} BAN...</span>\n'
            f'<code>{token[:20]}...</code>',
            parse_mode='HTML'
        )

        # Call ban function
        result = await ban(token, ban_type)

        # Delete processing message
        await processing_msg.delete()

        # Send result
        response = format_telegram_message(result)
        await update.message.reply_text(response, parse_mode='Markdown')

        # If this was from approval request, delete it from pending
        if request_id and request_id in pending_approvals:
            del pending_approvals[request_id]
            save_pending()

    except Exception as e:
        logger.error(f"Ban error: {e}")
        await update.message.reply_text(
            '<span class="tg-spoiler">🟢 Error occurred! Token invalid या server issue.</span>',
            parse_mode='HTML'
        )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle owner's approval/rejection buttons"""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    
    # Only owner can approve/reject
    if not await is_owner(user_id):
        await query.edit_message_text("❌ You are not authorized to approve/reject requests!")
        return
    
    data = query.data
    action, request_id = data.split('_', 1)
    
    request = pending_approvals.get(request_id)
    if not request:
        await query.edit_message_text("❌ This request no longer exists or has been processed!")
        return
    
    if action == "approve":
        # Approve and process ban
        await query.edit_message_text(
            f"✅ <b>REQUEST APPROVED!</b>\n\n"
            f"Processing ban for user: @{request['username']}\n"
            f"Token: <code>{request['token'][:30]}...</code>\n"
            f"Type: {request['ban_type'].upper()}",
            parse_mode='HTML'
        )
        
        # Process the ban
        try:
            result = await ban(request['token'], request['ban_type'])
            
            # Send result to owner
            response = format_telegram_message(result)
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=f"📊 Ban Result:\n{response}",
                parse_mode='Markdown'
            )
            
            # Notify user
            user_message = (
                f"✅ <b>Your ban request has been APPROVED by owner!</b>\n\n"
                f"<b>Token:</b> <code>{request['token'][:30]}...</code>\n"
                f"<b>Type:</b> {request['ban_type'].upper()}\n"
                f"<b>Status:</b> Processed ✅\n\n"
                f"{response}"
            )
            
            try:
                await context.bot.send_message(
                    chat_id=request['user_id'],
                    text=user_message,
                    parse_mode='Markdown'
                )
            except:
                pass
                
        except Exception as e:
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=f"❌ Ban failed: {str(e)}"
            )
        
        # Remove from pending
        del pending_approvals[request_id]
        save_pending()
        
    elif action == "reject":
        # Reject the request
        await query.edit_message_text(
            f"❌ <b>REQUEST REJECTED!</b>\n\n"
            f"User: @{request['username']}\n"
            f"Token: <code>{request['token'][:30]}...</code>",
            parse_mode='HTML'
        )
        
        # Notify user
        try:
            await context.bot.send_message(
                chat_id=request['user_id'],
                text=f"❌ <b>Your ban request has been REJECTED by owner!</b>\n\n"
                     f"Token: <code>{request['token'][:30]}...</code>\n"
                     f"Type: {request['ban_type'].upper()}\n\n"
                     f"Reason: Not approved by owner.",
                parse_mode='HTML'
            )
        except:
            pass
        
        # Remove from pending
        del pending_approvals[request_id]
        save_pending()

async def pending_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show pending requests (owner only)"""
    user_id = update.effective_user.id
    
    if not await is_owner(user_id):
        await update.message.reply_text("❌ Only owner can use this command!")
        return
    
    if not pending_approvals:
        await update.message.reply_text("📭 No pending approval requests.")
        return
    
    message = "📋 <b>PENDING REQUESTS:</b>\n\n"
    for req_id, req in list(pending_approvals.items())[:10]:  # Show first 10
        message += (
            f"👤 <b>User:</b> @{req['username']}\n"
            f"🆔 <b>ID:</b> <code>{req['user_id']}</code>\n"
            f"🔑 <b>Token:</b> <code>{req['token'][:20]}...</code>\n"
            f"⏱️ <b>Type:</b> {req['ban_type'].upper()}\n"
            f"📅 <b>Time:</b> {req['timestamp'][:19]}\n"
            f"─" * 20 + "\n"
        )
    
    message += f"\nTotal: {len(pending_approvals)} requests"
    
    await update.message.reply_text(message, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command"""
    user_id = update.effective_user.id
    
    help_text = """
<span class="tg-spoiler">🟢 FREE FIRE BAN HELP</span>

<b>✅ Working Commands:</b>
<code>/start</code> - Welcome
<code>/ban TOKEN 30d</code> - Request 30 Days Ban
<code>/ban TOKEN perm</code> - Request Permanent Ban
<code>/help</code> - This help
"""
    
    # Add owner commands
    if await is_owner(user_id):
        help_text += """
<b>👑 Owner Commands:</b>
<code>/pending</code> - View pending requests
- Use inline buttons to approve/reject
"""
    
    help_text += """
<b>💡 Tips:</b>
• Token copy-paste करो exactly
• 30d = 30 days temporary
• perm = lifetime ban
• Owner approval required for all bans
"""
    
    await update.message.reply_text(help_text, parse_mode='HTML')

# ============================================================
# MAIN
# ============================================================

def main():
    """Start bot"""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("ban", ban_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("pending", pending_command))
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Unknown commands
    application.add_handler(MessageHandler(filters.COMMAND, lambda u, c: None))

    print("🟢 Bot Started! Press Ctrl+C to stop")
    print(f"📱 Owner ID Set To: {OWNER_ID}")
    print("✅ Owner Approval System Active")
    
    # Run bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()