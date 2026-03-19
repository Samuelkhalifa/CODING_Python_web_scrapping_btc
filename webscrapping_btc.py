import requests
from bs4 import BeautifulSoup
import time
import datetime
import csv
import os
from google.cloud import bigquery
from dotenv import load_dotenv



# --- CONFIG BIGQUERY --- #
load_dotenv()
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.getenv("KEY_SERVICE_ACCOUNT_BIGQUERY")
client = bigquery.Client()
dataset_id = "web_scraping"
table_id = "btc_prices"
table_ref = client.dataset(dataset_id).table(table_id)



# --- SCRAPPING --- #
def scrape_price():
    url = "https://coinmarketcap.com/fr/currencies/bitcoin/"
    response = requests.get(url)
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, "html.parser")
        price = soup.find("span", {"data-test":"text-cdp-price-display"})
        now = datetime.datetime.utcnow().isoformat()
        print(price.text.strip(), " : ", now)
        return now, price
    else:
        print("Erreur :", response.status_code)



# --- INSERTION CSV.--- #
def save_to_csv(now, price):
    with open("btc_prices.csv", mode="a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([now, price.text.strip(), "BTC"])



# --- INSERTION BIGQUERY--- #
def batch_insert_bigquery():   
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1, 
    )
    with open("btc_prices.csv", "rb") as file:
        load_job = client.load_table_from_file(file, table_ref, job_config=job_config)

    load_job.result()
    open("btc_prices.csv", "w").close()



# --- BOUCLE INFINIE --- #
counter = 0
batch_size = 20
while True:
    now, price = scrape_price()
    save_to_csv(now, price)
    counter += 1
    if counter >= batch_size:
        batch_insert_bigquery()
        counter = 0
    time.sleep(0.001)
