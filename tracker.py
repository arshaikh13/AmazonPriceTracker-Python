# Import packages
import requests
from bs4 import BeautifulSoup
import smtplib
import time
from email.mime.text import MIMEText
import logging
import re

# Set up logging for debugging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Function to check the price of a product from amazon url
def check_product_price(url):

    # Use correct header for personal machine & add addition parameters such as DNT (Do Not Track)
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1", 
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1"
    }
    
    try:
        # Make HTTP request
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        # Save response for debugging
        with open("response.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        
        logging.info(f"Response status code: {response.status_code}")

        # Parse HTML content from the responding website
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Extract product title if it exists
        title_selectors = [
            (soup.find(id="productTitle"), "get_text"),
            (soup.find("span", class_="product-title"), "get_text"),
            (soup.select_one("h1.a-size-large.a-spacing-none"), "get_text")
        ]
        
        title = "Title not found"
        for selector, method in title_selectors:
            if selector:
                title = getattr(selector, method)(strip=True)
                logging.info(f"Found title: {title}")
                break
        
        # Extract price components
        price_whole = soup.find(class_="a-price-whole")
        price_fraction = soup.find(class_="a-price-fraction")
        
        # Format price if the components exist while handing value errors
        if price_whole and price_fraction:
            whole = price_whole.get_text(strip=True).rstrip('.')
            fraction = price_fraction.get_text(strip=True)
            price_str = f"{whole}.{fraction}"
            try:
                price = float(price_str)
                logging.info(f"Found price: ${price:.2f}")
            except ValueError as e:
                price = None
                logging.error(f"Failed to parse price: {price_str}, Error: {str(e)}")
        else:
            # Fallback: Try alternative price selector
            price_span = soup.select_one("span.a-price > span.a-offscreen")
            price_str = price_span.get_text(strip=True) if price_span else None
            if price_str:
                try:
                    # Remove non-numeric characters except decimal point
                    cleaned_price = re.sub(r'[^\d.]', '', price_str)
                    price = float(cleaned_price)
                    logging.info(f"Found price (fallback): ${price:.2f}")
                except ValueError as e:
                    price = None
                    logging.error(f"Failed to parse price (fallback): {price_str}, Error: {str(e)}")
                    price_str = "Price not found"
            else:
                price = None
                price_str = "Price not found"
        
        # Return object containing the necessary product info
        return {
            "title": title,
            "price": price,
            "price_str": price_str
        }
    
    # Handle exceptions relating to page errors
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to fetch page: {str(e)}")
        return {"error": f"Failed to fetch page: {str(e)}"}
    except Exception as e:
        logging.error(f"An error occurred: {str(e)}")
        return {"error": f"An error occurred: {str(e)}"}

# Function to send email alert if price changes
def send_mail(url, title, price):
    try:
        # Establish a server connection and verification 
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.ehlo()
        server.starttls()
        server.ehlo()
        
        # Login to gmail account using google test application password (not actual gmail password!)
        server.login('shaikha1426@gmail.com', 'lpiainduudtgnnar')
        
        # Craft email structure while initializing sender and recipient emails 
        subject = 'Price Drop Alert!'
        body = f'The price for {title} has dropped to ${price:.2f}!\nCheck it out: {url}'
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = 'shaikha1426@gmail.com'
        msg['To'] = 'shaikha1426@gmail.com'
        
        # Send msg via mail server
        server.send_message(msg)
        logging.info('Email has been sent!')
        
        # Quit the server
        server.quit()
        return True
    
    # Handle email sending error
    except Exception as e:
        logging.error(f'Failed to send email: {str(e)}')
        return False

def main():
    # Amazon Product URL
    URL = 'https://www.amazon.com/Sony-WH-1000XM4-Canceling-Headphones-phone-call/dp/B0863FR3S9/ref=sr_1_3?crid=2YVCA6XMCQ1UI&dib=eyJ2IjoiMSJ9.HRKhfWrSq5PKRavdkgm2LjK_4Gl2riPrDFKXUq_OEQAswK3V1G3Y9BF1MPmBfU7EwK_Gg4tXtFrl2ngerVhNUBm1YnnycrWrW2qArpwKPJ-lEOObSdpLeQnM-Wx4ec-PkDxF2SUFJgm1wLHG67fCmoqY__LUX8vLR4LpvgpD4kt-eyS2_QEV_4UrQuMRI3IU8l1Ul_fHoi0w0oGQ6dkw11PuCde2ofSh-3Ig4J9vDM8.6crnN8epo2DqngMW4aFjwHo6-TwCCBYD8LzSXsLDiOg&dib_tag=se&keywords=sony%2Bheadphones&qid=1755043761&sprefix=sony%2Bhea%2Caps%2C143&sr=8-3&th=1'
    
    # Set a price threshold
    PRICE_THRESHOLD = 180.0
    
    # Loop to check price indefinetly
    while True:
        result = check_product_price(URL)
        
        # If no error, print the product information
        if "error" in result:
            logging.error(result["error"])
        else:
            logging.info(f"\nProduct: {result['title']}")
            logging.info(f"Price: {result['price_str']}")
            
            # Also, if the price meets the users requirements, send the email (exp. price drops)
            if result['price'] is not None and result['price'] >= PRICE_THRESHOLD:
                if send_mail(URL, result['title'], result['price']):
                    logging.info("Price drop detected! Email sent, stopping monitoring.")
                else:
                    logging.error("Price drop detected but email sending failed.")
            else:
                logging.info(f"Price check: {result['price_str']} is above threshold (${PRICE_THRESHOLD:.2f}) or invalid")
        
        # Inform user of delay between checks
        logging.info("Waiting for next check...")

        # Wait 2 hours before next check
        time.sleep(7200)  

if __name__ == "__main__":
    main()