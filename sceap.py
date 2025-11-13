import os
import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


def get_logo(domain):
    """
    Scrapes the logo from a website given a domain name.

    Args:
        domain (str): The domain name of the website.

    Returns:
        str: The absolute URL of the logo, or None if not found.
    """
    # Construct the URL
    url = f"https://{domain}"

    try:
        # Send a GET request to the website
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # Raise an exception for bad status codes

        # Parse the HTML content
        soup = BeautifulSoup(response.text, 'html.parser')

        # --- Find the logo ---
        logo_url = None

        # 1. Look for <meta property="og:image">
        og_image = soup.find('meta', property='og:image')
        if og_image and og_image.get('content'):
            logo_url = og_image['content']

        # 2. Look for <link rel="icon" ...> or <link rel="shortcut icon" ...>
        if not logo_url:
            icon_link = soup.find('link', rel=lambda r: r and 'icon' in r.lower())
            if icon_link and icon_link.get('href'):
                logo_url = icon_link['href']

        # 3. Look for <img> tags with "logo" in src, class, or id
        if not logo_url:
            logo_img = soup.find('img', {'src': lambda s: 'logo' in s.lower()})
            if not logo_img:
                logo_img = soup.find('img', {'class': lambda c: c and 'logo' in c.lower()})
            if not logo_img:
                logo_img = soup.find('img', {'id': lambda i: i and 'logo' in i.lower()})

            if logo_img and logo_img.get('src'):
                logo_url = logo_img['src']

        # --- Clean and validate the logo URL ---
        if logo_url:
            # Make the URL absolute
            logo_url = urljoin(url, logo_url)
            return logo_url
        else:
            return None

    except requests.exceptions.RequestException as e:
        print(f"Error fetching website: {e}")
        return None


def download_image(url, folder="."):
    """
    Downloads an image from a URL and saves it to a folder.
    """
    if not url:
        return

    try:
        response = requests.get(url, stream=True, timeout=10)
        response.raise_for_status()

        # Get the filename from the URL
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        if not filename:
            filename = "logo.png"  # Default filename

        filepath = os.path.join(folder, filename)

        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        print(f"Logo downloaded and saved to: {filepath}")

    except requests.exceptions.RequestException as e:
        print(f"Error downloading image: {e}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scrap_logo.py <domain>")
        sys.exit(1)

    domain_name = sys.argv[1]

    # Remove "www." if present
    if domain_name.startswith("www."):
        domain_name = domain_name[4:]

    logo_url = get_logo(domain_name)

    if logo_url:
        print(f"Found logo URL: {logo_url}")
        download_image(logo_url)
    else:
        print("Logo not found.")
