# CreatorPulse

Creator analytics workspace for reviewing channel performance and preparing measurable growth experiments.

## Components

| Component | Purpose | Run locally |
| --- | --- | --- |
| Studio | Channel library, performance charts, local and AI recommendations, saved reports and exports | `python3 studio/app.py` |
| Portal | Voluntary CSV submissions, individual reports and aggregate statistics | `python3 portal/server.py` |
| Tests | Studio analysis checks | `python3 -m unittest discover -s tests -v` |

Studio opens at http://127.0.0.1:8767 and Portal at http://127.0.0.1:8766.

## Quick start

Use Python 3.10 or newer. From the repository root run the Studio command above and select **Load demo**. To import a creator, open Channels and download the CSV template. Use comparable measurement windows across videos.

## AI reports

Create a Python virtual environment and install the Studio requirements.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r studio/requirements.txt
python studio/app.py
```

Set `OPENAI_API_KEY` in the environment before starting Studio. Optionally set `OPENAI_MODEL` to a model available to your API project. The default is `gpt-4.1-mini`. API usage may incur charges. Choose **Generate with AI** and confirm permission to send dates and numeric metrics. Channel names and titles are excluded from the model request. Local analysis works without an API key.

Reports include evidence, a proposed action, a measurement plan and limitations. Review recommendations before sharing them.

## Portal and Studio workflow

1. Creators upload a CSV in Portal and consent to storage and aggregate statistics.
2. Export portal data with `python3 portal/export.py > metrics.csv` using the same database configuration as the portal.
3. In Studio open Channels and import the portal export.
4. Generate a report and export it from Reports.

For a hosted PostgreSQL database, install `portal/requirements.txt` and set `DATABASE_URL` in the export environment. Each import creates channel records. Reimporting the same export creates duplicates.

## Hosting the portal

The portal includes a Render Blueprint in `portal/render.yaml`, a Procfile and PostgreSQL support. Use the portal folder as the service root and configure the Blueprint path for your repository layout. Review the hosting and database plans before provisioning. Set DATABASE_URL to a persistent PostgreSQL database. The local Studio is designed for a single operator and is not a public multi-user service.

## Data and limitations

Studio stores data in `studio/studio.sqlite3`. Portal uses local SQLite or PostgreSQL. Back up the relevant database. Publish a privacy notice and establish retention and deletion processes before collecting real creator data. Portal report links expose the submitted titles and metrics to anyone with the link. Creators should remove personal information from titles.

Comparisons use simple averages of earlier and recent videos. Video age, format and outliers can affect results. Recommendations are hypotheses and cannot establish government interference. Social platform account synchronization is not included.

## Project checks

GitHub Actions runs Python compilation, Studio analysis tests and JavaScript syntax checks on pushes and pull requests.

## Records viewer

Open http://127.0.0.1:8767/viewer from Studio to browse all saved video records and suggestions. The viewer has a channel filter and refresh control. This is a local display without account authentication. It does not enforce separate user permissions. Studio remains a single operator workspace.

## Agency workspace

The Agency tab supports the updated business plan.

- Track prospects from identification through a paid pilot.
- Review audit, pilot and monthly package scopes and suggested prices.
- Record experiments with a hypothesis, action, metric, review date and outcome.
- Log delivery hours, direct costs and revenue in INR. The summary shows revenue after direct costs and excludes overhead and tax.
- Choose English or Hindi when generating a report. Local Hindi reports use templates. AI reports request Hindi from the model.

Agency records remain in the local Studio database. Prices and milestones are planning assumptions. Review generated Hindi and AI recommendations before sharing them with clients.

Content planning also supports English and Hindi draft concepts, with optional OpenAI generation after permission to send the brief. Save and review ideas in the Agency tab. Comparable creator research records capture public references, observations and takeaways. Drafts are starting points for human review.

## Media workspace

The Media tab stores local video and image files up to 100 MB each. Preview a video, pause at a frame, add a title and save a PNG thumbnail. Create a publication record with a channel, platform, media, caption and optional linked idea. After publishing on the platform, record its URL and update views, likes, shares and subscribers gained.

Publishing status and metrics are entered manually. Social account connections, automatic publishing, account login and subscription billing are not implemented. Studio is for local use. Back up both studio.sqlite3 and the studio/media_files directory to retain media.
