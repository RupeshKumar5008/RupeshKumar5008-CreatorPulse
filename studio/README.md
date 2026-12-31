# CreatorPulse Studio

A local workspace for importing channel analytics and preparing growth recommendations. Each channel has its own metrics and saved reports.

## Start

Requires Python 3.10 or newer.

    python3 app.py

Open http://127.0.0.1:8767 . Select **Load demo** to explore the dashboard. Import a channel under **Channels** using the downloadable CSV template.

## Enable AI recommendations

Install the optional dependencies in a virtual environment.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Set OPENAI_API_KEY in your environment before starting the app. Optionally set OPENAI_MODEL to a model available to your API project. The default is gpt-4.1-mini. API usage can incur separate charges.

Select **Generate with AI**, confirm permission to share the metrics and select it again. The request sends dates and numeric metrics to OpenAI. Video titles and channel names are excluded. AI output includes a summary, evidence, actions, measurement plans and limitations. Saved reports can be exported from Reports.

**Generate analysis** works locally without an API key.

## Data

CSV columns are date, title, impressions, views, ctr and avg_seconds. Supply at least four videos. CTR is a percentage. Use equal measurement windows and similar video formats for meaningful comparisons. The app compares earlier and recent halves using simple averages.

The local database is studio.sqlite3. Back it up to preserve the workspace. This Studio is intended for local operator use. The separate CreatorPulse-Web project provides a hosted submission portal. Import its exported video metrics after arranging them in the template format.

AI suggestions are hypotheses. Review them before sharing with a creator. The app cannot establish government interference from these metrics. Social account synchronization and public multi-user access are outside this local Studio version.

## Import from CreatorPulse Web

Run the portal's export.py with its database configured and save the output as metrics.csv. In Studio open Channels, then Import portal submissions and select that file. Each submission becomes a separate channel. Reimporting the same export creates duplicate channel records.
