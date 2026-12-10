
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

# Website URL
website_url = "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx"

# Folder to save documents
download_folder = "downloaded_documents"
os.makedirs(download_folder, exist_ok=True)

# Supported document extensions
extensions = (".pdf", ".doc", ".docx", ".xls", ".xlsx",
              ".ppt", ".pptx", ".zip", ".txt", ".csv")

# Download webpage
response = requests.get(website_url, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Find document links
for link in soup.find_all("a", href=True):
    file_url = urljoin(website_url, link["href"])

    if urlparse(file_url).path.lower().endswith(extensions):
        filename = os.path.basename(urlparse(file_url).path)

        try:
            file_response = requests.get(file_url, timeout=60)
            file_response.raise_for_status()

            filepath = os.path.join(download_folder, filename)

            with open(filepath, "wb") as file:
                file.write(file_response.content)

            print(f"Downloaded: {filename}")

        except requests.RequestException as error:
            print(f"Failed: {file_url} - {error}")

print("Download process completed!")
