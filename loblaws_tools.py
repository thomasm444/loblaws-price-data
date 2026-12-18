import requests, datetime, io, csv, time, os
from concurrent.futures import ThreadPoolExecutor
# from dotenv import load_dotenv
# load_dotenv(".env")

API_UPLOAD=os.getenv("NEKREE_API_UPLOAD")
API_FILES=os.getenv("NEKREE_API_FILES")

LISTINGS_NUM = 250
LISTINGS_V2_NUM = 50
MAX_RETRIES = 4
MAX_PAGES = 500
PASSES_PER_STORE = 2
MAX_WORKERS = int(os.getenv("LOBLAWS_WORKERS", "5"))
REQUEST_TIMEOUT = 15

SESSION = requests.Session()
_adapter = requests.adapters.HTTPAdapter(pool_connections=MAX_WORKERS, pool_maxsize=MAX_WORKERS)
SESSION.mount("https://", _adapter)
SESSION.mount("http://", _adapter)

STORE_BANNERS = [
    "extrafoods",
    "fortinos",
    "independent",
    "independentcitymarket",
    "loblaw",
    "nofrills",
    "provigo",
    "rapid",
    "superstore",
    "valumart",
    "wholesaleclub",
    "zehrs",
    "maxi",
    "dominion",
    "rass",
]

def get_product_grid(pages, mode):
    """validates product grid of either listings, listings_v2, or search

    Args:
        pages (dict): json data of the call
        mode (str): search, listings, or listings_v2

    Returns:
        True if product grid is present, None otherwise
    """
    if mode == 'listings_v2':
        if not pages:
            return None

        if type(pages) != dict:
            print(pages)
            return None

        results = pages.get('results')
        if not results:
            return None

        return True
    elif mode == 'listings':
        if not pages:
            return None
        
        if type(pages) != dict:
            print(pages)
            return None

        layout = pages.get('layout')
        if not layout:
            return None

        sections = layout.get('sections')
        if not sections:
            return None

        product_listing_section = sections.get('productListingSection')
        if not product_listing_section:
            return None

        components = product_listing_section.get('components')
        if not components:
            return None

        data = components[0].get('data')
        if not data:
            return None

        product_grid = data.get('productGrid')
        if not product_grid:
            return None

        product_tiles = product_grid.get('productTiles')
        if not product_tiles:
            return None

        if product_tiles:
            return True
    elif mode == 'search':
        if not pages:
            return None
        
        if type(pages) != dict:
            print(pages)
            return None

        layout = pages.get('layout')
        if not layout:
            return None

        sections = layout.get('sections')
        if not sections:
            return None

        product_listing_section = sections.get('mainContentCollection')
        if not product_listing_section:
            return None

        components = product_listing_section.get('components')
        if not components:
            return None

        data = components[0].get('data')
        if not data:
            return None

        product_tiles = data.get('productTiles')
        if not product_tiles:
            return None

        if product_tiles:
            return True

def get_listings_data(num_listings, page_num, store_id, store_banner, mode, session=None):
    """get the json data of listings/listings_v2/search for all food

    Args:
        num_listings (int): number of listings per page
        page_num (int): page number offset
        store_id (str/int): store id
        store_banner (str): store banner
        mode (str): search, listings, or listings_v2
        session (requests.Session, optional): reusable HTTP session

    Returns:
        dict: json data of listings/listings_v2/search for all food
    """
    client = session or SESSION
    if mode == 'listings_v2':
        API_URL = 'https://api.pcexpress.ca/pcx-bff/api/v1/products/category/listing'
        HEADERS = {
            'Host': 'api.pcexpress.ca',
            'X-Loblaw-Client-ID': 'iOS',
            'Accept': '*/*',
            'Accept-Language': 'en',
            'x-apikey': 'C1xujSegT5j3ap3yexJjqhOfELwGKYvz',
            'X-Ecomm-Platform-Instance-Id': 'FEPII-Helios-1',
            'User-Agent': 'PC%20Express/202611161243 CFNetwork/3860.600.12 Darwin/25.5.0',
            'x-client-id': 'cnc-mobile-ios',
            'isHeliosAccount': 'true',
            'Connection': 'keep-alive',
            'Content-Type': 'application/json',
        }
        json_data = {
            'features': [],
            'categoryId': '27985',
            'pickupType': 'STORE',
            'storeId': str(store_id),
            'lang': 'en',
            'banner': store_banner,
            'offerType': 'ALL',
            'date': '01012027',
            'pagination': {
                'from': page_num,
                'size': num_listings,
            },
        }
        try:
            r = client.post(API_URL, headers=HEADERS, json=json_data, timeout=REQUEST_TIMEOUT)
            if r.status_code != 200:
                return {'errors': f'HTTP {r.status_code}', 'status_code': r.status_code}
            data = r.json()
            if not isinstance(data, dict) or 'results' not in data:
                return {'errors': 'missing results key', 'raw': str(data)[:200]}
            return data
        except Exception as e:
            return {'errors': str(e)}

    if mode == 'listings':
        API_URL = 'https://api.pcexpress.ca/pcx-bff/api/v2/listingPage/27985'
        json_data = {
                'cart': {
                    'cartId': '7e853d0b-15d4-4947-b3f7-204a91491f4e',
                },
                'fulfillmentInfo': {
                    'storeId': None,
                    'pickupType': 'STORE',
                    'offerType': 'OG',
                    'date': '01012025',
                    'timeSlot': None,
                },
                'listingInfo': {
                    'filters': {},
                    'sort': {},
                    'pagination': {
                        'from': None,
                        'size': None,
                    },
                    'includeFiltersInResponse': True,
                },
                'banner': None,
                'userData': {
                    'domainUserId': 'e716d4b1-1b04-4828-9ed8-f28fa19fc34b',
                    'sessionId': '266369e4-c959-4a5d-abd9-fd84707c1a32',
                },
            }
    
    elif mode == 'search':
        API_URL = 'https://api.pcexpress.ca/pcx-bff/api/v2/products/search'
        json_data = {
                'cart': {
                    'cartId': '7e853d0b-15d4-4947-b3f7-204a91491f4e',
                },
                'fulfillmentInfo': {
                    'storeId': None,
                    'pickupType': 'STORE',
                    'offerType': 'OG',
                    'date': '01012025',
                    'timeSlot': None,
                },
                'listingInfo': {
                    'filters': {
                        'category': [
                            '27985',
                        ],
                    },
                    'pagination': {
                        'from': None,
                        'size': None,
                    },
                    'includeFiltersInResponse': True,
                },
                'banner': None,
                'userData': {
                    'domainUserId': 'e716d4b1-1b04-4828-9ed8-f28fa19fc34b',
                    'sessionId': '266369e4-c959-4a5d-abd9-fd84707c1a32',
                },
                'searchRelatedInfo': {
                    'term': 'food',
                },
            }
    
    # Constants
    HEADERS = {
        'User-Agent': 'PC%20Express/202408011329 CFNetwork/1474 Darwin/23.0.0',
        'Accept-Language': 'en',
        'x-apikey': 'C1xujSegT5j3ap3yexJjqhOfELwGKYvz',
        'x-loblaw-tenant-id': 'ONLINE_GROCERIES',
        'x-application-type': 'Web',
        # 'x-application-type': 'ios',
    }
    # script
    json_data['listingInfo']['pagination']['size'] = num_listings
    json_data['listingInfo']['pagination']['from'] = page_num
    json_data['fulfillmentInfo']['storeId'] = str(store_id)
    json_data['banner'] = store_banner
    try:
        r = client.post(API_URL, headers=HEADERS, json=json_data, timeout=REQUEST_TIMEOUT)
        return r.json()
    except:
        return ['errors']

def upload_to_bucket(filename, data, key):
    """uploads file to bucket

    Args:
        filename (str): name of the blob inc path
        data (str): csv data of file to be uploaded
        key (bucket): auth key
    """
    try:
        json_data = {
            "filename": filename,
            "data": data,
        }
        r = requests.post(API_UPLOAD, json=json_data, headers={"X-API-Key": key}, timeout=60)
        r.raise_for_status()
        result = r.json()
        return result["success"]
    except:
        print(f"Error uploading {filename}")
        return 0

def stores_dict(store_banners=None):
    """get all loblaws brand stores in Ontario that are shoppable

    Returns:
        dict: store_id: store_banner
    """
    if store_banners is None:
        store_banners = STORE_BANNERS
    holder = []
    for i in store_banners:
        headers = {
            'x-apikey': 'C1xujSegT5j3ap3yexJjqhOfELwGKYvz',
        }
        params = {
            'bannerIds': i,
        }
        temp = requests.get('https://api.pcexpress.ca/pcx-bff/api/v1/pickup-locations', headers=headers, params=params).json()
        # holder.extend([i for i in temp if i['address']['region'] == 'Ontario' and i['isShoppable'] == True])
        try:
            holder.extend([i for i in temp if i['isShoppable'] == True])
        except:
            print(temp)
            raise IndentationError
    unique_stores = {i['storeId']: i['storeBannerId'] for i in holder}
    return unique_stores # in format {store_id: store_banner}

def get_week():
    """gets the current week

    Returns:
        list: [year, month, day] of the current week ints
    """
    today = datetime.datetime.today()
    offset = (today.weekday() - 3) % 7
    last_thursday = today - datetime.timedelta(days=offset)
    return [last_thursday.year, last_thursday.month, last_thursday.day]

def get_all_files(current_week, key):
    """get all files in the bucket that are for the current week (used for checking if a store has already been scraped)

    Args:
        client (client): client object
        bucket_name (str): name of the bucket
        current_week (list): [year, month, day] of the current week ints (current_week fcn)

    Returns:
        list: list of store banners that have already been scraped
    """
    params = {
        "date": f"{current_week[0]}-{current_week[1]:02d}-{current_week[2]:02d}",
        "mode": "prices",
    }
    r = requests.get(API_FILES, params=params, headers={"X-API-Key": key}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if len(data) == 0:
        return []
    else:
        return [i.split("_")[1] for i in data]

def get_products_list(data, mode):
    """get the list of products from the json data (listings, listings_v2, or search)

    Args:
        data (dict): json data of the call
        mode (str): search, listings, or listings_v2

    Returns:
        list: list of products or None
    """
    if mode == 'listings_v2':
        return data.get('results')
    elif mode == 'listings':
        return data['layout']['sections']['productListingSection']['components'][0]['data']['productGrid']['productTiles']
    elif mode == 'search':
        components = data['layout']['sections']['mainContentCollection']['components']
        # print(len(components[0]['data']['productTiles']))
        # print(len(components[1]['data']['productTiles']))
        if len(components) == 4:  # Two sections of products
            if 'productTiles' in components[0]['data'] and 'productTiles' in components[2]['data']:
                products = components[0]['data']['productTiles']
                products.extend(components[2]['data']['productTiles'])
                return products
            else:
                return None
        elif len(components) == 3:  # Two sections of products
            if 'productTiles' in components[0]['data'] and 'productTiles' in components[2]['data']:
                products = components[0]['data']['productTiles']
                products.extend(components[2]['data']['productTiles'])
                return products
            else:
                return None
        elif len(components) == 2:  # One section of products since 2025-09-11
            if 'productTiles' in components[0]['data']:
                products = components[0]['data']['productTiles']
                return products
            else:
                return None
        else:
            return None
        
def process_product_data(product, holder, store_banner, store_id, current_week, mode='listings'):
    """processes one product and returns a row for the csv

    Args:
        product (dict): json data of the product
        holder (list): list of product ids that have already been scraped
        store_banner (str): store banner
        store_id (str): store id
        current_week (list): [year, month, day] of the current week ints (current_week fcn)
        mode (str): search, listings, or listings_v2

    Returns:
        list: row for the csv or None if the product has already been scraped
    """
    if mode == 'listings_v2':
        product_id = product['code']
        if product_id in holder:
            return None

        package_size = product.get('packageSize') or None
        prices = product.get('prices') or {}
        price_obj = prices.get('price') or {}
        was_price_obj = prices.get('wasPrice')
        if was_price_obj is None:
            price = price_obj.get('value')
            deal_price = None
        else:
            price = was_price_obj.get('value')
            deal_price = price_obj.get('value')

        price_unit = price_obj.get('unit')
        comp_prices = prices.get('comparisonPrices') or []
        comp_kg = next((c for c in comp_prices if isinstance(c, dict) and c.get('unit') == 'kg'), None)
        comp = comp_kg or (comp_prices[0] if comp_prices and isinstance(comp_prices[0], dict) else None)
        comparison_price = comp.get('value') if comp else None
        comparison_unit = comp.get('unit') if comp else None
        in_stock = 0 if str(product.get('stockStatus') or '').upper() == 'OUT' else 1

        if isinstance(holder, set):
            holder.add(product_id)
        else:
            holder.append(product_id)
        return [
            product_id, product.get('brand'), product['name'], price, deal_price,
            store_id, store_banner, f"{current_week[0]}-{current_week[1]:02d}-{current_week[2]:02d}",
            package_size, price_unit, comparison_price, comparison_unit, in_stock,
        ]

    if product['productId'] in holder:
        return None
        
    # Determine pricing (regular vs deal price)
    package_size = None
    if 'packageSizing' in product:
        package_size = product['packageSizing']
    if product['pricing']['wasPrice'] is None:
        price = product['pricing']['price']
        deal_price = None
    else:
        price = product['pricing']['wasPrice']
        deal_price = product['pricing']['price']
    
    if isinstance(holder, set):
        holder.add(product['productId'])
    else:
        holder.append(product['productId'])
    # print('skipped')
    return [product['productId'], product['brand'], product['title'], price, deal_price, store_id, store_banner, f"{current_week[0]}-{current_week[1]:02d}-{current_week[2]:02d}", package_size, None, None, None, 1]

def get_total_files(key):
    """get all files in the bucket

    Args:
        client (client): client object
        bucket_name (str): name of the bucket

    Returns:
        list: list of all files in the bucket
    """
    r = requests.get(API_FILES, params={"mode": "prices"}, headers={"X-API-Key": key}, timeout=30)
    r.raise_for_status()
    return r.json()

def get_product_details(product_id, store_id, store_banner):
    headers = {
        'x-apikey': 'C1xujSegT5j3ap3yexJjqhOfELwGKYvz',
    }
    params = {
        'lang': 'en',
        'date': '29122026',
        'pickupType': 'STORE',
        'storeId': store_id,
        'banner': store_banner,
    }
    r = requests.get(f"https://api.pcexpress.ca/pcx-bff/api/v1/products/{product_id}",params=params,headers=headers)
    try:
        assert r.json()['name'] != None
        return r.text
    except:
        return None

def store_to_csv_data(store_banner, store_id, current_week, mode):
    csv_data = io.StringIO()
    writer = csv.writer(csv_data)
    writer.writerow([
        'id', 'brand', 'name', 'price', 'deal_price', 'store_id', 'banner',
        'date', 'package_size', 'price_unit', 'comparison_price', 'comparison_unit', 'in_stock',
    ])
    
    holder = set()  # for duplicate product ids (O(1) lookup)
    if mode == 'listings_v2':
        def fetch_v2_page(page_num):
            for attempt in range(MAX_RETRIES + 1):
                data = get_listings_data(LISTINGS_V2_NUM, page_num, store_id, store_banner, mode='listings_v2')
                if isinstance(data, dict) and 'errors' not in data:
                    return data
                if attempt < MAX_RETRIES:
                    backoff = 2 ** attempt
                    print(f"Error on store {store_id} page {page_num} ({data}), retrying in {backoff}s...")
                    time.sleep(backoff)
            print(f"Max retries reached for store {store_id} page {page_num}!")
            return None

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            for pass_idx in range(PASSES_PER_STORE):
                before_count = len(holder)
                consecutive_empty = 0
                consecutive_failures = 0
                page = 0
                while page < MAX_PAGES:
                    batch = range(page, min(page + MAX_WORKERS, MAX_PAGES))
                    results = list(executor.map(fetch_v2_page, batch))
                    for data in results:
                        if data is None:
                            # Transient failure after retries; do not treat a single failure as end of catalog
                            consecutive_failures += 1
                            continue
                        consecutive_failures = 0
                        products = get_products_list(data, mode='listings_v2')
                        if not products:
                            consecutive_empty += 1
                            continue
                        consecutive_empty = 0
                        for product in products:
                            row = process_product_data(product, holder, store_banner, store_id, current_week, mode='listings_v2')
                            if row:
                                writer.writerow(row)
                    if consecutive_empty >= 5 or consecutive_failures >= 15:
                        break
                    page += MAX_WORKERS
                if pass_idx > 0 and len(holder) == before_count:
                    break
        return csv_data.getvalue()

    listings_count = 225 if store_banner == 'rapid' else LISTINGS_NUM
    
    for _ in range(PASSES_PER_STORE):
        empty_page_count = 0  # tracks how many times there's an error or empty page; the fifth time we break
        
        for i in range(1, MAX_PAGES):  # no store has more than 500 pages of products
            # print(i) # testing
            errors = 0  # tracks how many times there was an error; if it goes over 3, we break
            
            while True:  # this loop is for catching errors
                data = get_listings_data(listings_count, i, store_id, store_banner, mode=mode)
                
                if 'errors' in data:
                    print("Error occurred, retrying...")
                    time.sleep(1)
                    errors += 1
                    if errors > MAX_RETRIES:
                        print("Max retries reached!")
                        break
                else:
                    break
            
            if not get_product_grid(data, mode=mode):
                empty_page_count += 1
                if empty_page_count > 5:
                    break
                continue
            
            # Check if there are multiple product sections
            products = get_products_list(data, mode=mode)
            if products == None:
                break
            
            for product in products:
                row = process_product_data(product, holder, store_banner, store_id, current_week, mode=mode)
                if row:
                    # print(row[2]) # testing
                    writer.writerow(row)
    return csv_data.getvalue()

if __name__ == '__main__':
    # print(get_product_details('21199142_EA', "0906", "dominion"))
    from rich import print
    import json
    data = get_listings_data(50, 0, '7182', 'nofrills', mode='listings_v2')
    products = get_products_list(data, 'listings_v2')
    print(len([i['name'] for i in products]))
    # print(data)
    # with open('pg1.json', 'w', encoding='utf8') as f:
    #     f.write(json.dumps(data))