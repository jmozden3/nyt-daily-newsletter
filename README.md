 # NYT Daily Newsletter Overview

This repository contains a script that emails you an article once a day from the New York Times. I have defined the type of article sent each day. On Monday I'm sent an article about Business, on Tuesday about Tech, on Wednesday about NYC-specific food, etc. etc. 

I created this script because because I like reading the NYT but sometimes don't want the hassle of looking through the paper for an article I'm interested in. This way, I get news I know I will like sent to my email, and keeps me reading a little bit every single day. 

From a technical perspective, the script picks a category (via `WEEKLY_SCHEDULE` in `nyt_newsletter.py`), queries the NYT APIs, formats the response, and sends a short email to an inbox (probably yours but you can decide who it gets sent to). You control the content by editing either the `section` (Top Stories) or a filter string used by Article Search. Most Popular is useful for "most-viewed" picks.
 
 ## Customization & setup guide

This README is focused on helping you run the script and, importantly, change what content you receive. The goal is that you can edit one or two (or more) values and get a daily email tailored to your interests (local NYC news, dining, climate, opinion, reviews, and more).

This script uses three key NYT APIs: `top_stories` api, `article_search` api, and `most_popular` api. Reference the helpful links below for further documentation.

I should note you need an NYT subscription for this to work. You are emailed the _link_, not the article itself.

## Installation

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your values (see next sections).

Run once to test:

```powershell
python nyt_newsletter.py
```
You should get an NYT article sent to your email. The email will depend on the day of the week.

## Get API keys and SMTP credentials

In order to run this script, you need two things: to be able to access NYT articles (through the NYT API) and to be able to send emails (through Google Apps). See setup for both below.

Getting your NYT API key (required)
- Create a free account at the NYT developer site and create an app to get an API key:
    1. Visit https://developer.nytimes.com/
    2. Sign in or create an account
    3. Click "Get Started" → "Create App" → choose the APIs you will use (Top Stories, Article Search, Most Popular)
    4. Copy the provided API key and put it in your `.env` as `NYT_API_KEY`

Google App Passwords (recommended for Gmail SMTP)
- If using Gmail for sending, enable 2-Step Verification and create an App Password for "Mail":
    1. Sign in to the Google Account used to send email
    2. Go to https://myaccount.google.com/security
    3. Turn on 2-Step Verification (if not already)
    4. Under "Signing in to Google" choose "App passwords" and create one for "Mail" on your platform
    5. Use that 16-character password as `EMAIL_PASSWORD` in `.env` (remove the spaces)

Alternative SMTP or transactional email providers
- If you prefer not to use Gmail: use a transactional email provider like SendGrid, Mailgun, or Amazon SES. Each provides SMTP credentials or an API key; typically you either set `SMTP_HOST`/`SMTP_PORT`/`EMAIL_PASSWORD` in `.env` or add a provider-specific send helper.

## `.env` (what to set)

Minimal required fields (copy to `.env`):

```
NYT_API_KEY=YOUR_NYT_API_KEY
EMAIL_FROM=your.sender@example.com
EMAIL_PASSWORD=YOUR_SMTP_PASSWORD_OR_APP_PASSWORD
EMAIL_TO=your.recipient@example.com
```

Optional (you can add these if your setup needs them):

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
MOST_POPULAR_DAYS=7
DRY_RUN=false
```

Note: `DRY_RUN=true` is a helpful flag you can add if you modify the code to skip sending email while you test (see "Testing" section).

## Where to change what you get (WEEKLY_SCHEDULE)

Open `nyt_newsletter.py` and find the `WEEKLY_SCHEDULE` mapping. Each day points to an object with fields that tell the script which API to call and what parameters to use.

Minimal `WEEKLY_SCHEDULE` entry fields
- `api`: one of `top_stories`, `article_search`, `most_popular`
- `section`: (Top Stories) section name, e.g. `business`, `technology`, `opinion`
- `filter`: (Article Search) a Lucene-style `fq` string
- `description`: optional, used for logging/emails

Example schedule entry (mix of APIs):

```python
WEEKLY_SCHEDULE = {
        0: {"name":"Business News","api":"top_stories","section":"business"},
        2: {"name":"NYC Dining","api":"article_search","filter": 'desk:"Dining" AND timesTag.location:"New York City"'},
        6: {"name":"Most Viewed","api":"most_popular","description":"most viewed last 7 days"}
}
```

This is an example from my current script. It is essentially saying...
- On Monday (day 0) use the `top_stories` api to send to my email the top business story at that time
- On Wednesday (day 2) use the `article_search` api to send to me email the most recent article written by the Dining desk focused on the location of New York of the past 7 days 
- On Sunday (day 6) use the `most_popular` api to send to my email the most viewed article of the past 7 days (7 days is default)

Adjust `WEEKLY_SCHEDULE` in `nyt_newsletter.py` to adjust what type of content you receive on each day. 

Change the `section` for `top_stories` or `filter` for `article_search` and re-run the script.

### Top Stories — sections you can try

Common Top Stories section values (not exhaustive):
- `home`, `world`, `national`, `nyregion`, `business`, `opinion`, `technology`, `science`, `health`, `sports`, `arts`, `books`, `style`, `food`, `travel`, `magazine`, `realestate`

Example: to get top technology headlines on a day:

```python
WEEKLY_SCHEDULE[1] = {"api":"top_stories","section":"technology","name":"Tech"}
```

### Article Search — detailed filter examples

Article Search accepts an `fq` (filter query) using Lucene-style syntax. Example fields you can filter on include `desk`, `section_name`, `type_of_material`, `byline`, `timesTag` fields, and more.

Ready-to-use filter examples (paste into `filter`):

- NYC restaurant reviews (Dining desk, New York City):

```
desk:"Dining" AND timesTag.location:"New York City" AND type_of_material:Review
```

- Culture & Arts in NYC:

```
desk:"Culture" AND timesTag.location:"New York City"
```

- Climate / environment pieces (global):

```
news_desk:"Climate" OR keyword.type:"subject" AND keyword.value:"Climate Change"
```

- Movie reviews:

```
type_of_material:Review AND section_name:Movies
```

- Op-eds on a topic (e.g., immigration):

```
section_name:Opinion AND (keyword.value:"Immigration" OR keyword.value:"Border")
```

- Articles by a specific author or organization:

```
byline.original:"By Jane Doe"  
# or
byline.organization:"The New York Times"
```

### Most Popular — options and examples

- This API endpiont is the most limited. You can modify if you want to fetch most popular by shared or emailed or viewed and by timeframe, but that is about it. 
- Endpoint variants: `viewed`, `shared`, `emailed`. Each accepts a number of days (1, 7, 30 typically). 
- Example call for most viewed in last 7 days:

```
https://api.nytimes.com/svc/mostpopular/v2/viewed/7.json?api-key=YOUR_API_KEY
```

- Client-side filter example to pick first Op-Ed:

```python
for item in data.get('results', []):
        if item.get('type') == 'Op-Ed':
                # choose this article
```

## Testing & dry-run

- Add a `DRY_RUN=true` flag (or set `EMAIL_TO` to your own address) while you test.
- The code prints the chosen article headline and URL before sending — review that output to confirm your filters are doing what you expect.

## Security & best practices

- Never commit `.env` with real keys; keep `.env` in `.gitignore`.
- Rotate keys if you accidentally leak them.
- Respect NYT API terms and rate limits; if you need heavy use, consider caching responses or contacting NYT for appropriate access.

## Helpful links

- NYT Developer hub (create app and get key): https://developer.nytimes.com/apis
- Article Search docs: https://developer.nytimes.com/docs/articlesearch-product/2/overview
- Most Popular docs: https://developer.nytimes.com/docs/most-popular-product/2/overview
- Top Stories docs: https://developer.nytimes.com/docs/top-stories-product/1/overview

## Deployment (PythonAnywhere example)

Right now, you need to run this script to get an email sent to your (or someone else's inbox). That would require you to run this script every day. 

If you want this to run every day _without_ keeping your computer on and running this manually, PythonAnywhere is an easy option — you can schedule a daily task that runs the script automatically.

Steps:

1. Create a free account at https://www.pythonanywhere.com/
2. Open a new Bash console in PythonAnywhere and clone your repo (or upload files via the Files page):

```bash
cd ~
git clone https://github.com/yourname/your-repo.git
cd your-repo
```

3. Create and activate a virtualenv (choose the Python version available on your account):

```bash
python3.10 -m venv ~/.virtualenvs/nytnewsletter
source ~/.virtualenvs/nytnewsletter/bin/activate
pip install -r requirements.txt
```

4. Set environment variables:

- You can either add them to a `.env` file in your project and source it from the scheduled command, or set them in the PythonAnywhere web UI under **Account -> Environment Variables** (recommended).

If using a `.env` file, keep it outside version control and use a scheduled command that sources it:

```bash
source ~/.virtualenvs/nytnewsletter/bin/activate; export $(cat /home/yourusername/your-repo/.env | xargs); python /home/yourusername/your-repo/nyt_newsletter.py
```

5. Add a scheduled task in PythonAnywhere:

- Go to the **Tasks** tab and click **Add a new scheduled task**.
- Use a command similar to the line above (activate virtualenv, source `.env`, then run the script). Example to run daily at 07:00 UTC:

```
source ~/.virtualenvs/nytnewsletter/bin/activate; export $(cat /home/yourusername/your-repo/.env | xargs); python /home/yourusername/your-repo/nyt_newsletter.py
```

Tips and alternatives
- Logging: redirect output to a log file to debug scheduled runs, e.g.

```
...; python .../nyt_newsletter.py >> /home/yourusername/nyt_newsletter.log 2>&1
```
- If you prefer other deployment options: GitHub Actions (schedule a workflow), a small VPS with cron, or a serverless/task scheduler from your cloud provider (AWS Lambda + EventBridge, Google Cloud Scheduler). PythonAnywhere is the fastest to get started.

Security reminder
- Use PythonAnywhere's Environment Variables UI where possible instead of putting secrets into files. If you must use a `.env` file, ensure it's not committed to git and has restrictive permissions.
