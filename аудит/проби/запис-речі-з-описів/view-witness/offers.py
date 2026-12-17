"""Bind an explicit offer gallery to a feed entry. Offline experiment only."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qsl, urlsplit
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def address(url):
    # Only sc_content is a known tracking parameter on the feed side.
    u = urlsplit(url)
    return u.scheme, u.netloc, u.path, tuple((k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
                                            if k != "sc_content")


def gallery(feed_url, sku, products):
    """Several offers for this SKU and path, even in one Product, need disambiguation."""
    if not sku or not feed_url or urlsplit(feed_url).fragment:
        return ()
    matches = []
    for product in products:
        if product.get("@type") != "Product" or product.get("sku") != sku:
            continue
        offers = product.get("offers", [])
        for offer in offers if isinstance(offers, list) else [offers]:
            if (isinstance(offer, dict) and offer.get("@type") == "Offer" and offer.get("sku") == sku
                    and isinstance(offer.get("url"), str) and address(offer["url"]) == address(feed_url)):
                matches.append(offer)
    if len(matches) != 1:
        return ()
    urls = matches[0].get("image")
    urls = [urls] if isinstance(urls, str) else urls
    if not isinstance(urls, list):
        return ()
    return tuple(dict.fromkeys(url for url in urls if isinstance(url, str) and
                               urlsplit(url).scheme == "https" and urlsplit(url).netloc == urlsplit(feed_url).netloc))


def feed(keys):
    by_id = {v[0].split("@")[0]: k for k, v in json.loads((HERE / "items.json").read_text()).items() if k in keys}
    with gzip.open(ROOT / "каталог_повний.xml.gz") as data:
        for _, row in ET.iterparse(data):
            if row.tag != "offer":
                continue
            if key := by_id.pop(row.attrib["id"], None):
                yield key, row.findtext("url"), row.findtext("vendorCode"), [p.text for p in row.findall("picture")]
            row.clear()
    assert not by_id


def snapshot(directory):
    """Keep only the image and identity fields of four saved public pages."""
    output = {}
    for key in ("dress02", "dress12", "top04", "top12"):
        page = (directory / (key + ".html")).read_bytes()
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page.decode(), re.S)
        products = []
        for block in blocks:
            data = json.loads(block, strict=False)
            if data.get("@type") == "Product":
                product = {k: data[k] for k in ("@type", "sku", "image")}
                product["offers"] = {k: data["offers"][k] for k in ("@type", "sku", "image", "url")}
                products.append(product)
        output[key] = {"page_sha256": hashlib.sha256(page).hexdigest(), "products": products}
    return output


def shop_image(url):
    # TWICE resize URLs use the same numeric asset id across sizes and file extensions.
    parsed = urlsplit(url)
    match = re.fullmatch(r"/([0-9]+)-[a-z]+_default/[^/]+", parsed.path)
    if parsed.netloc == "twice.com.ua" and match:
        return match[1]
    return url


def replay():
    saved = json.loads((HERE / "offers.json").read_text())
    for key, url, sku, pictures in feed(saved):
        urls = gallery(url, sku, saved[key]["products"])
        offered = {shop_image(u) for u in urls}
        print(key, "offer", len(urls), "feed", len(pictures), "feed positions with matching image ids",
              [i for i, u in enumerate(pictures, 1) if shop_image(u) in offered])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(snapshot(Path(sys.argv[1])), indent=2))
    else:
        replay()
