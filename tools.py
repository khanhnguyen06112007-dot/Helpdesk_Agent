"""Read-only lookup tools backed by the sample JSON data."""

import json
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parent / "data"


def _read_records(filename: str, collection: str) -> list[dict[str, Any]]:
    """Load one collection from a UTF-8 JSON file in the data directory."""
    path = DATA_DIR / filename
    with path.open("r", encoding="utf-8") as data_file:
        data = json.load(data_file)
    return data[collection]


def lookup_order(order_id: str) -> dict[str, Any] | None:
    """Find an order by exact order ID, ignoring surrounding spaces and case."""
    query = order_id.strip().casefold()
    if not query:
        return None

    for order in _read_records("orders.json", "orders"):
        if order["order_id"].casefold() == query:
            return order
    return None


def lookup_inventory(product_or_sku: str) -> dict[str, Any] | None:
    """Find inventory by exact SKU or product name, ignoring case and spaces."""
    query = product_or_sku.strip().casefold()
    if not query:
        return None

    for item in _read_records("inventory.json", "items"):
        if item["sku"].casefold() == query or item["name"].casefold() == query:
            return item
    return None
