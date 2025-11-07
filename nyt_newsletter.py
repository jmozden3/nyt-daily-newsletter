import os
import requests
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Your configuration
NYT_API_KEY = os.getenv('NYT_API_KEY')
EMAIL_FROM = os.getenv('EMAIL_FROM')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
EMAIL_TO = os.getenv('EMAIL_TO')

# 7-Day Rotation Schedule
WEEKLY_SCHEDULE = {
    0: {  # Monday
        "name": "Business News",
        "api": "top_stories",
        "section": "business",
        "description": "Latest breaking business news"
    },
    1: {  # Tuesday
        "name": "Technology",
        "api": "top_stories",
        "section": "technology",
        "description": "Latest tech industry news"
    },
    2: {  # Wednesday
        "name": "NYC Food & Dining",
        "api": "article_search",
        "filter": 'desk:"Dining" AND timesTag.location:"New York City"',
        "description": "NYC restaurant reviews and food scene"
    },
    3: {  # Thursday
        "name": "NYC Arts & Culture",
        "api": "article_search",
        "filter": 'desk:"Culture" AND timesTag.location:"New York City"',
        "description": "Theater, museums, and cultural events"
    },
    4: {  # Friday
        "name": "NYC Metro News",
        "api": "article_search",
        "filter": 'desk:"Metro"',
        "description": "Local NYC news and community stories"
    },
    5: {  # Saturday
        "name": "Opinion",
        "api": "top_stories",
        "section": "opinion",
        "description": "Top opinion and editorial pieces"
    },
    6: {  # Sunday
        "name": "Most Viewed Article of the Week",
        "api": "most_popular",
        "description": "The most viewed NYT article from the past 7 days"
    }
}


def get_todays_category():
    """Get today's category based on day of week"""
    day_of_week = datetime.now().weekday()  # 0=Monday, 6=Sunday
    return WEEKLY_SCHEDULE[day_of_week]


def get_article_from_top_stories(section):
    """Fetch the most recent article from Top Stories API"""
    url = f"https://api.nytimes.com/svc/topstories/v2/{section}.json"
    params = {'api-key': NYT_API_KEY}
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        articles = data.get('results', [])
        
        if not articles:
            return None
        
        # Get the first (most recent) article
        article = articles[0]
        
        return {
            'headline': article.get('title', 'No title'),
            'abstract': article.get('abstract', 'No summary available.'),
            'url': article.get('url', ''),
            'pub_date': article.get('published_date', ''),
            'section': article.get('section', section),
            'byline': article.get('byline', '')
        }
        
    except Exception as e:
        print(f"Error fetching from Top Stories: {e}")
        return None


def get_article_from_article_search(filter_query):
    """Fetch the most recent article from Article Search API"""
    
    # Search past 7 days for most recent content
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    begin_date = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    url = "https://api.nytimes.com/svc/search/v2/articlesearch.json"
    params = {
        'api-key': NYT_API_KEY,
        'fq': filter_query,
        'begin_date': begin_date,
        'end_date': end_date_str,
        'sort': 'newest',
        'fl': 'web_url,headline,abstract,pub_date,section_name,byline'
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        articles = data['response']['docs']
        
        if not articles:
            print("No articles found in past 7 days, searching past 30 days...")
            # Fallback to past 30 days
            start_date = end_date - timedelta(days=30)
            params['begin_date'] = start_date.strftime('%Y%m%d')
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            articles = data['response']['docs']
            
            if not articles:
                return None
        
        # Get the first (most recent) article
        article = articles[0]
        
        return {
            'headline': article['headline']['main'],
            'abstract': article.get('abstract', 'No summary available.'),
            'url': article['web_url'],
            'pub_date': article['pub_date'],
            'section': article.get('section_name', 'N/A'),
            'byline': article.get('byline', {}).get('original', '') if isinstance(article.get('byline'), dict) else ''
        }
        
    except Exception as e:
        print(f"Error fetching from Article Search: {e}")
        return None


def get_article_from_most_popular():
    """Fetch the most viewed article from past 7 days"""
    
    url = "https://api.nytimes.com/svc/mostpopular/v2/viewed/7.json"
    params = {'api-key': NYT_API_KEY}
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        results = data.get('results', [])
        
        if not results:
            return None
        
        # Get the #1 most viewed article
        article = results[0]
        
        return {
            'headline': article.get('title', 'No title'),
            'abstract': article.get('abstract', 'No summary available.'),
            'url': article.get('url', ''),
            'pub_date': article.get('published_date', ''),
            'section': article.get('section', 'N/A'),
            'byline': article.get('byline', '')
        }
        
    except Exception as e:
        print(f"Error fetching from Most Popular: {e}")
        return None


def get_todays_article():
    """Get today's article based on the weekly schedule"""
    
    category = get_todays_category()
    print(f"Today's category: {category['name']}")
    print(f"Using API: {category['api']}")
    
    if category['api'] == 'top_stories':
        article = get_article_from_top_stories(category['section'])
    elif category['api'] == 'article_search':
        article = get_article_from_article_search(category['filter'])
    elif category['api'] == 'most_popular':
        article = get_article_from_most_popular()
    else:
        return None
    
    if article:
        article['category_name'] = category['name']
        article['category_description'] = category['description']
    
    return article


def send_email(article):
    """Send the article via email"""
    
    if not article:
        print("No article to send!")
        return False
    
    # Format the publication date
    try:
        if 'T' in article['pub_date']:
            pub_date = datetime.strptime(article['pub_date'][:10], '%Y-%m-%d')
        else:
            pub_date = datetime.strptime(article['pub_date'][:10], '%Y-%m-%d')
        formatted_date = pub_date.strftime('%B %d, %Y')
    except:
        formatted_date = "Recent"
    
    # Get day of week for email subject
    day_name = datetime.now().strftime('%A')
    
    # Create email
    msg = MIMEMultipart('alternative')
    msg['Subject'] = f"📰 Your {day_name} NYC Article: {article['category_name']}"
    msg['From'] = EMAIL_FROM
    msg['To'] = EMAIL_TO
    
    # Create HTML email body
    html = f"""
    <html>
      <body style="font-family: Georgia, serif; line-height: 1.6; color: #333; background-color: #f9f9f9;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #fff; padding: 0;">
          
          <!-- Header -->
          <div style="background-color: #000; padding: 20px; text-align: center;">
            <h1 style="color: #fff; margin: 0; font-size: 24px; font-weight: 300; letter-spacing: 2px;">
              YOUR DAILY NYC ARTICLE
            </h1>
          </div>
          
          <!-- Category Badge -->
          <div style="background-color: #f5f5f5; padding: 15px 20px; border-bottom: 3px solid #000;">
            <p style="margin: 0; font-size: 11px; text-transform: uppercase; color: #666; letter-spacing: 1px;">
              {day_name.upper()} • {article['category_name'].upper()}
            </p>
            <p style="margin: 5px 0 0 0; font-size: 12px; color: #999; font-style: italic;">
              {article['category_description']}
            </p>
          </div>
          
          <!-- Article Content -->
          <div style="padding: 30px 20px;">
            
            <!-- Headline -->
            <h2 style="color: #000; margin: 0 0 15px 0; font-size: 28px; line-height: 1.3; font-weight: 700;">
              {article['headline']}
            </h2>
            
            <!-- Metadata -->
            <div style="margin-bottom: 20px; padding-bottom: 15px; border-bottom: 1px solid #e0e0e0;">
              <p style="margin: 0; font-size: 13px; color: #666;">
                {article['byline']} • {formatted_date}
              </p>
            </div>
            
            <!-- Abstract -->
            <p style="font-size: 17px; color: #333; line-height: 1.7; margin: 0 0 25px 0;">
              {article['abstract']}
            </p>
            
            <!-- Read Button -->
            <div style="text-align: center; margin: 30px 0;">
              <a href="{article['url']}" 
                 style="display: inline-block; padding: 14px 40px; 
                        background-color: #000; color: #fff; text-decoration: none; 
                        font-weight: 600; font-size: 14px; letter-spacing: 1px;
                        text-transform: uppercase; border-radius: 2px;">
                Read Full Article →
              </a>
            </div>
          </div>
          
          <!-- Footer -->
          <div style="background-color: #f5f5f5; padding: 20px; border-top: 1px solid #e0e0e0;">
            <p style="margin: 0 0 5px 0; font-size: 12px; color: #999; text-align: center;">
              Your Daily NYC Newsletter • Powered by The New York Times
            </p>
            <p style="margin: 0; font-size: 11px; color: #bbb; text-align: center;">
              Section: {article['section']}
            </p>
          </div>
          
        </div>
      </body>
    </html>
    """
    
    # Attach HTML content
    msg.attach(MIMEText(html, 'html'))
    
    try:
        # Send email via Gmail SMTP
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(EMAIL_FROM, EMAIL_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Email sent successfully!")
        print(f"Article: {article['headline']}")
        return True
        
    except Exception as e:
        print(f"❌ Error sending email: {e}")
        return False


def main():
    """Main function to run the newsletter"""
    print("=" * 70)
    print("NYT DAILY NYC NEWSLETTER")
    print("=" * 70)
    print(f"Date: {datetime.now().strftime('%A, %B %d, %Y')}")
    print()
    
    article = get_todays_article()
    
    if article:
        print(f"\nHeadline: {article['headline']}")
        print(f"Published: {article['pub_date'][:10]}")
        print()
        send_email(article)
    else:
        print("❌ Failed to fetch article. Please try again later.")
        return False
    
    print("=" * 70)
    return True


if __name__ == "__main__":
    main()