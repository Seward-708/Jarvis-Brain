# Start here

The channel makes one-shot office cat memes. Everything runs on your Mac for free. Claude's nightly review uses your Claude plan. **Nothing is ever uploaded for you.**

- How a meme is made: [memes/README.md](memes/README.md)
- Who does what: [memes/TEAM.md](memes/TEAM.md)

## Talk to the team from your phone with Hermes (optional)

1. Install Hermes, if `hermes --version` does not work yet:
   ```bash
   curl -fsSL https://hermesagent.com/install.sh | bash
   ```
2. Choose a free local model (many GB). A local model is weaker than Claude, so let Claude do the reviewing.
   ```bash
   hermes model
   ```
3. Give Hermes the meme team and test the approval lock:
   ```bash
   bash connect-hermes.sh
   ```
4. **Only you can do this:** in Telegram, message **@BotFather**, send `/newbot`, and copy the token. Then run this, choose Telegram, paste the token there (never in a chat), and allow only your own account:
   ```bash
   hermes gateway setup
   ```
   ```bash
   hermes gateway install
   ```
5. Say hello to your bot, send `/sethome`, then ask it: "What's next for the meme team?"

Hermes asks you again before anything is approved or packed. The nightly job is separate and does not need Hermes.

---
The old slideshow studio (`studio/`, `setup.sh`, `studio.sh`, `plans/`, `knowledge/`) is paused.
