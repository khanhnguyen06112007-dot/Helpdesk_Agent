"""Pydantic schema for helpdesk intent classification."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Intent = Literal[
    "order_status",
    "order_change_or_cancel",
    "return_or_refund",
    "product_or_inventory",
    "delivery_support",
]


class IntentClassification(BaseModel):
    """Structured classification result for one customer request."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent = Field(
        description="Request category: order status, order change/cancel, return/refund, product/inventory, or delivery support."
    )
    order_id: str | None = Field(
        default=None,
        description="Order identifier, if the customer provided one. Keep it as a string to preserve leading zeros and letters.",
    )
    phone: str | None = Field(
        default=None,
        description="Customer phone number, if provided. Keep it as a string to preserve country codes and formatting.",
    )
