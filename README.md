# AION 2 Discord Promo Bot

Checks the Steam news feed for AION 2 (App ID `3393110`) every hour and posts newly discovered coupon codes to a Discord channel through a webhook.

## Free setup

1. Create a **public** GitHub repository and upload all files from this folder.
2. In the repository, open **Settings → Secrets and variables → Actions**.
3. Choose **New repository secret**:
   - Name: `DISCORD_WEBHOOK_URL`
   - Secret: your Discord channel webhook URL
4. Open **Actions** and enable workflows if GitHub asks.
5. Open **Settings → Actions → General → Workflow permissions** and ensure the workflow can read and write repository contents. The workflow file also requests `contents: write`.
6. Open **Actions → Check AION 2 promo codes → Run workflow** once.

## First run behaviour

The first run creates a baseline of the latest Steam announcements and sends **no messages**. This is intentional: it prevents the old Holiday & New Year coupon from being posted again.

After the first run, the bot checks hourly and posts only new matching announcements with an extractable `Coupon Code`.

## Notes

- The bot uses GitHub Actions, not Make credits.
- Keep the webhook URL only in GitHub Secrets. Never put it in a source file or public issue.
- Scheduled runs are set for minute 17 of every hour (UTC). GitHub may delay scheduled runs.
- GitHub Actions availability and usage limits are governed by GitHub's current plan and policies. A public repository with standard GitHub-hosted runners is the intended free setup.
- GitHub can disable scheduled workflows in repositories with no activity for an extended period; check the Actions page occasionally.
