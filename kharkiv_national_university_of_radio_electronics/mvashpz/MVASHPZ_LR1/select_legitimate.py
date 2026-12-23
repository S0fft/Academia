import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor

domains = """
google.com youtube.com facebook.com yahoo.com
amazon.com wikipedia.org netflix.com reddit.com
live.com instagram.com zoom.us bing.com twitch.tv
microsoft.com ebay.com office.com aliexpress.com
adobe.com whatsapp.com linkedin.com wordpress.com
github.com apple.com paypal.com stackoverflow.com
bbc.com mozilla.org nytimes.com dropbox.com w3schools.com
""".split()

source = Path("top500/top500.csv").read_text(encoding="utf-8-sig").splitlines()

assert len(domains) == 30
assert all(domain in source for domain in domains)


def check_domain(domain):
    for scheme in ("http", "https"):
        try:
            request = Request(
                f"{scheme}://{domain}",
                method="HEAD",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            with urlopen(request, timeout=10) as response:
                return {
                    "domain": domain,
                    "url": response.geturl(),
                    "status": response.status,
                }
        except HTTPError as error:
            if urlsplit(error.geturl()).scheme == "https":
                return {"domain": domain, "url": error.geturl(), "status": error.code}
        except (URLError, TimeoutError, OSError):
            continue

    return {"domain": domain, "url": None, "status": None}


with ThreadPoolExecutor(max_workers=6) as pool:
    records = list(pool.map(check_domain, domains))

Path("data/legitimate_30.json").write_text(
    json.dumps(records, indent=4), encoding="utf-8"
)

print("=== LEGITIMATE URL DATASET ===")

for index, item in enumerate(records, 1):
    protocol = urlsplit(item["url"]).scheme.upper() if item["url"] else "UNKNOWN"
    print(f"{index:02}. {item['domain']:25} {protocol:8} {item['status']}")

confirmed = sum(bool(item["url"]) for item in records)

print(f"\nSelected domains: {len(records)}")
print(f"URLs resolved: {confirmed}")
print("Saved: data/legitimate_30.json")
