# -*- coding: utf-8 -*-

from __future__ import unicode_literals

import os
import json
import re
import time
import requests
import xml.etree.ElementTree as ET

from multiprocessing.dummy import Pool as ThreadPool
from utils import check_product

from core.logging_config import (
    get_logger,
    generate_run_id,
    set_run_id,
    clear_run_id,
)

BASE_URL = "https://pakhshabdi.com/sitemap_index.xml"

HEADERS = {"User-Agent": "Mozilla/5.0"}

NAMESPACE = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

session = requests.Session()
session.headers.update(HEADERS)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

logger = get_logger(__name__)


def get_product_sitemaps():

    logger.info("Starting product sitemap discovery.")

    r = session.get(BASE_URL, timeout=20)
    r.raise_for_status()

    root = ET.fromstring(r.content)

    sitemaps = []

    for item in root.findall("sm:sitemap", NAMESPACE):

        loc = item.find("sm:loc", NAMESPACE)

        if loc is not None and loc.text:
            if "product-sitemap" in loc.text.lower():
                sitemaps.append(loc.text.strip())

    logger.info(
        "Product sitemaps discovered: %d",
        len(sitemaps),
    )

    return sitemaps


def get_all_urls():

    urls = []

    try:
        sitemaps = get_product_sitemaps()

    except Exception:
        logger.exception("Failed to retrieve product sitemap index.")
        raise

    for sitemap in sitemaps:

        try:
            r = session.get(sitemap, timeout=20)
            r.raise_for_status()

            root = ET.fromstring(r.content)

            sitemap_urls = 0

            for item in root.findall("sm:url", NAMESPACE):

                loc = item.find("sm:loc", NAMESPACE)

                if loc is not None and loc.text:
                    urls.append(loc.text.strip())
                    sitemap_urls += 1

            logger.info(
                "Sitemap processed successfully: %s | URLs: %d",
                sitemap,
                sitemap_urls,
            )

        except Exception:
            logger.exception(
                "Failed to process sitemap: %s",
                sitemap,
            )

    logger.info(
        "Total product URLs extracted: %d",
        len(urls),
    )

    return urls


def main():

    start_time = time.time()

    run_id = generate_run_id("abdi-fetch")
    set_run_id(run_id)

    logger.info("========== Abdi product fetch started ==========")

    try:

        urls = get_all_urls()

        if not urls:
            logger.warning(
                "No product URLs extracted. Output file will not be replaced."
            )
            return

        results = []
        checked_count = 0
        failed_count = 0

        logger.info(
            "Starting product availability checks. Total URLs: %d",
            len(urls),
        )

        pool = ThreadPool(20)

        try:

            for product in pool.imap_unordered(check_product, urls):

                checked_count += 1

                if product:
                    results.append(product)
                else:
                    failed_count += 1

                if checked_count % 100 == 0:
                    logger.info(
                        "Product check progress: %d/%d | Available: %d | Not returned: %d",
                        checked_count,
                        len(urls),
                        len(results),
                        failed_count,
                    )

        except Exception:
            logger.exception("Product checking process failed.")
            pool.terminate()
            raise

        finally:
            pool.close()
            pool.join()

        results.sort(key=lambda x: x["name"])

        DATA_DIR = os.path.join(BASE_DIR, "data")

        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)

        output_file = os.path.join(
            DATA_DIR,
            "available_products.json",
        )

        with open(output_file, "wb") as f:
            f.write(
                json.dumps(
                    results,
                    ensure_ascii=False,
                    indent=2,
                ).encode("utf-8")
            )

        elapsed_time = round(time.time() - start_time, 2)

        logger.info(
            "Product fetch completed | "
            "Checked: %d | Available: %d | Not returned: %d | "
            "Duration: %s seconds",
            checked_count,
            len(results),
            failed_count,
            elapsed_time,
        )

        logger.info("Saved product data: %s", output_file)

    except Exception:
        logger.exception("Abdi product fetch failed.")

        raise

    finally:

        elapsed_time = round(time.time() - start_time, 2)

        logger.info(
            "========== Abdi product fetch finished | Duration: %s seconds ==========",
            elapsed_time,
        )

        clear_run_id()


if __name__ == "__main__":
    main()
