import os
import requests
from bs4 import BeautifulSoup
import boto3
from datetime import datetime

SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]


def fetch_capitol_trades(url="https://www.capitoltrades.com/trades?txType=buy&country=us"):
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    return response.text


def extract_today_trades(html):
    soup = BeautifulSoup(html, "html.parser")

    date_elements = soup.find_all(string=lambda text: text and 'Today' in text)

    today_rows = []
    for element in date_elements:
        parent_row = element.find_parent('tr')
        if parent_row:
            today_rows.append(parent_row.get_text(" ", strip=True))
    
    return today_rows


def format_sms_message(trade_rows):
    if not trade_rows:
        return None
    message = "Trade Alert!\n"
    cleaned_rows = []
    for row in trade_rows:
        cleaned = row.replace(" Goto trade detail page.", "")
        today_str = datetime.now().strftime("%d %b %Y").replace(" Sep ", " Sept ")
        cleaned = cleaned.replace(today_str, "", 1)
        cleaned = cleaned.replace(" buy", "")
        cleaned_rows.append(cleaned.strip())
    message += "\n".join(cleaned_rows)
    return message


def publish_to_sns(message):
    sns = boto3.client("sns")
    sns.publish(
        TopicArn=SNS_TOPIC_ARN,
        Message=message,
        Subject="Congress Member Trade Alert"
    )


def lambda_handler(event, context):
    html = fetch_capitol_trades()
    today_trades = extract_today_trades(html)
    sms_message = format_sms_message(today_trades)

    if sms_message:
        publish_to_sns(sms_message)
        return {"status": "sent", "count": len(today_trades)}
    else:
        return {"status": "no new trades"}

if __name__ == "__main__":
    lambda_handler(None, None)
