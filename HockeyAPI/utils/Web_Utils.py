import requests
from bs4 import BeautifulSoup, ResultSet, Tag

PARSER = 'html.parser'

"""
A utility module for fetching and parsing web content.
Provides functions to fetch HTML content from URLs and parse it using BeautifulSoup.
Args:
    html_body (str): The HTML content of the web page.
    element_id (str): The ID of the HTML element to retrieve.
Returns:
    BeautifulSoup | None: The HTML element with the specified ID, or None if not found.
"""
def get_element_by_id(html_body: str, element_id: str) -> BeautifulSoup | None:
    soup = BeautifulSoup(html_body, PARSER)
    element = soup.find(id=element_id)
    return element

"""
Get all elements by class name
Args:
    html_body (str): The HTML content of the web page.
    class_name (str): The class name of the HTML elements to retrieve.
Returns:
    ResultSet[Tag] | None: A list of HTML elements with the specified class name, or None if not found.
"""
def get_elements_by_class(html_body: str, class_name: str) -> ResultSet[Tag] | None:
    soup = BeautifulSoup(html_body, PARSER)
    elements = soup.find_all(class_=class_name)
    return elements

"""
Get all elements by tag name
Args:
    html_body (str): The HTML content of the web page.
    tag_name (str): The tag name of the HTML elements to retrieve.
Returns:
    ResultSet[Tag] | None: A list of HTML elements with the specified tag name, or None if not found.
"""
def get_elements_by_tag_name(html_body: str, tag_name: str) -> ResultSet[Tag] | None:
    soup = BeautifulSoup(html_body, PARSER)
    elements = soup.find_all(tag_name)
    return elements

"""
Get all elements by CSS selector
Args:
    html_body (str): The HTML content of the web page.
    selector (str): The CSS selector of the HTML elements to retrieve.
Returns:
    ResultSet[Tag] | None: A list of HTML elements matching the CSS selector, or None if not found.
"""
def get_query_selector(html_body: str, selector: str) -> ResultSet[Tag] | None:
    soup = BeautifulSoup(html_body, PARSER)
    elements = soup.select(selector)
    return elements

# Bound connect and read waits. Propagate request errors to the provider
# so logs show the original failure and the cache can retain valid data.
TIMEOUT = (3, 10)


def _fetch(url: str) -> requests.Response:
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    response = requests.get(url, headers=headers, timeout=TIMEOUT)
    response.raise_for_status()
    return response


def fetch_body(url: str) -> str:
    return _fetch(url).text


def fetch_content(url: str) -> bytes:
    return _fetch(url).content


def post_body(url: str, body: str) -> str:
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'Content-Type': 'application/json;charset=utf-8'
    }
    response = requests.post(url, headers=headers, data=body, timeout=TIMEOUT)
    response.raise_for_status()
    return response.text
