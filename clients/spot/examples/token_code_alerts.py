"""Optional example: watch public GitHub repos of listed tokens for lost code and codebase changes.

Uses lost-code-cex-alerts (MIT, Python standard library only, not affiliated with Binance):
    pip install lost-code-cex-alerts
    # or, once the optional extra is available: pip install "binance-sdk-spot[code-alerts]"

Read-only: it only sends HTTP GET requests to the public GitHub API. The first run records a
baseline and prints no alerts; later runs print alerts for changes since the previous run.
Set GITHUB_TOKEN for higher GitHub API rate limits (optional).
Informational only; not financial or trading advice.
"""

import json
import os

from lost_code_cex_alerts import CexCodeWatcher, JsonFileStateStore

STATE_PATH = os.getenv("TOKEN_CODE_ALERTS_STATE", "token_code_alerts_state.json")


def internal_message(alert):
    """Stand-in for an exchange's internal routing (Slack, Teams, ticket, email)."""
    print("[%s] %s %s: %s" % (alert.severity, alert.symbol, alert.event_type, alert.title))


def main():
    watcher = CexCodeWatcher(
        exchange="Binance",
        state_store=JsonFileStateStore(STATE_PATH),
        on_alert=internal_message,
    )
    print("Watching %d token repositories for %s" % (len(watcher.tokens), watcher.exchange))
    result = watcher.poll()
    if result.baseline:
        print("Baseline recorded at %s; run again later to detect changes." % result.checked_at)
    for note in watcher.alerts_to_user_notifications(result.alerts):
        print(json.dumps(note, indent=2, sort_keys=True))
    for err in result.errors:
        print("Transient GitHub error (no alert raised): %s" % json.dumps(err, sort_keys=True))


if __name__ == "__main__":
    main()
