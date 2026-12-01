# Wellness Telegram sales bot

A first MVP for selling the Wellness PDF course through Telegram.

## Included

- Welcome message and course catalogue
- Course outline and FAQ
- Required acceptance of purchase terms before checkout
- Telegram Stars invoice flow (XTR)
- Pre-checkout validation and delivery only after successful_payment
- PDF delivery to the buyer
- SQLite records for customers, consent and successful orders
- Optional admin notification
- /terms, /support and /paysupport commands

## Important pricing note

The course's public reference price is 990 RUB. Telegram requires digital goods sold inside Telegram to be paid for in Telegram Stars (XTR). Stars are not a fixed RUB conversion. Choose and configure COURSE_PRICE_STARS after checking the actual Stars price and the seller's net proceeds in Telegram. The bot intentionally disables checkout while COURSE_PRICE_STARS=0.

## Setup on Timeweb

1. Create a Telegram bot with @BotFather and copy its token.
2. Upload this `bot/` folder to the Timeweb server.
3. Create a virtual environment and install dependencies:

   ```bash
   cd ~/wellness-bot/bot
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`, then fill in BOT_TOKEN, COURSE_PRICE_STARS, SUPPORT_CONTACT, and the absolute paths.
5. Upload the final course PDF to the server at COURSE_PDF_PATH.
6. Run a private test bot first:

   ```bash
   python main.py
   ```

7. After testing, configure a persistent process/service in Timeweb. Do not rely on an interactive SSH session for production.

## Security

- Never commit `.env`, bot tokens, database files or paid course PDFs to GitHub.
- The repository is public; do not put the course PDF in it.
- Restrict access to the server and keep backups of the SQLite database.
- Use Telegram's test environment/bot for payment-flow testing before accepting real payments.
- Replace the placeholder terms with the final approved offer and refund terms before launch.

## Before launch

- Confirm the final Stars price.
- Add the real support account and admin Telegram ID.
- Upload the final PDF and verify it opens correctly.
- Review offer, privacy notice, tax receipt process and refund/support procedure.
- Test successful payment, duplicate updates, failed delivery and support flow.
