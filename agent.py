"""Minimal bounded agent loop with duplicate-tool-call detection."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from schemas import IntentClassification
from tools import lookup_inventory, lookup_order


@dataclass(frozen=True)
class ToolCall:
    """A request to run one registered read-only tool."""

    name: str
    arguments: dict[str, Any]


@dataclass
class AgentRun:
    """Final answer and stopping details for one agent run."""

    answer: str
    steps: int
    stop_reason: Literal[
        "final_answer",
        "repeated_tool_call",
        "step_budget_exhausted",
        "unknown_tool",
    ]
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


Planner = Callable[
    [str, IntentClassification | None, list[dict[str, Any]]], ToolCall | str
]

TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "lookup_order": lookup_order,
    "lookup_inventory": lookup_inventory,
}


def classify_question(question: str) -> IntentClassification | None:
    """Classify supported requests with simple local rules."""
    text = question.casefold()
    order_match = re.search(r"\bMM-\d{4}\b", question, flags=re.IGNORECASE)
    phone_match = re.search(
        r"(?<!\w)(?:\+?84|0)(?:[\s().-]*\d){8,10}(?!\w)", question
    )

    if any(term in text for term in ("đổi trả", "hoàn tiền", "trả hàng")):
        intent = "return_or_refund"
    elif any(term in text for term in ("hủy đơn", "hủy", "thay đổi đơn", "sửa đơn")):
        intent = "order_change_or_cancel"
    elif any(
        term in text
        for term in ("giao trễ", "giao chậm", "giao thiếu", "chưa nhận", "giao nhầm")
    ):
        intent = "delivery_support"
    elif any(
        term in text
        for term in ("tồn kho", "còn hàng", "hàng không", "sku", "sản phẩm")
    ):
        intent = "product_or_inventory"
    elif order_match or any(
        term in text for term in ("trạng thái đơn", "đơn hàng", "đang ở đâu")
    ):
        intent = "order_status"
    else:
        return None

    return IntentClassification(
        intent=intent,
        order_id=order_match.group(0) if order_match else None,
        phone=phone_match.group(0).strip() if phone_match else None,
    )


def _inventory_query(question: str) -> str:
    """Remove common stock-question wording, leaving the product or SKU."""
    query = question.strip()
    removable_phrases = (
        "còn hàng không",
        "còn hàng chứ",
        "còn không",
        "tồn kho",
        "kiểm tra",
        "cho tôi hỏi",
        "cho mình hỏi",
        "giúp tôi",
        "giúp mình",
        "sản phẩm",
    )
    for phrase in removable_phrases:
        query = re.sub(re.escape(phrase), " ", query, flags=re.IGNORECASE)
    return query.strip(" \t\r\n.,!?;:")


def _format_tool_result(tool_name: str, result: Any) -> str:
    if tool_name == "lookup_order":
        if result is None:
            return "Mình không tìm thấy đơn hàng đó trong dữ liệu mẫu."
        delivery = result.get("estimated_delivery")
        delivery_text = f" Dự kiến giao: {delivery}." if delivery else ""
        return (
            f"Đơn hàng {result['order_id']} hiện {result['status']}."
            f"{delivery_text}"
        )

    if result is None:
        return "Mình không tìm thấy sản phẩm đó trong dữ liệu mẫu."
    return (
        f"{result['name']}: hiện còn {result['stock']} {result['unit']} trong kho."
    )


def _local_planner(
    question: str,
    classification: IntentClassification | None,
    history: list[dict[str, Any]],
) -> ToolCall | str:
    """Plan a local demo response or one lookup from the available tools."""
    if history:
        last_call = history[-1]
        return _format_tool_result(last_call["tool"], last_call["result"])

    if classification is None:
        return "Bạn cho mình biết thêm đây là yêu cầu về đơn hàng, sản phẩm hay giao hàng nhé."

    if classification.intent == "order_status":
        if classification.order_id is None:
            return "Bạn gửi giúp mình mã đơn hàng để tra cứu trạng thái nhé."
        return ToolCall(
            name="lookup_order",
            arguments={"order_id": classification.order_id},
        )

    if classification.intent == "product_or_inventory":
        query = _inventory_query(question)
        if not query:
            return "Bạn gửi giúp mình tên sản phẩm hoặc SKU cần kiểm tra nhé."
        return ToolCall(
            name="lookup_inventory",
            arguments={"product_or_sku": query},
        )

    if classification.intent == "order_change_or_cancel":
        return (
            "Mình đã nhận diện yêu cầu thay đổi hoặc hủy đơn. "
            "Bản demo chưa có công cụ cập nhật đơn; vui lòng liên hệ nhân viên hỗ trợ."
        )

    if classification.intent == "return_or_refund":
        return (
            "Mình đã nhận diện yêu cầu đổi trả hoặc hoàn tiền. "
            "Bản demo chưa có công cụ xử lý yêu cầu này; vui lòng liên hệ nhân viên hỗ trợ."
        )

    return (
        "Mình đã nhận diện sự cố giao hàng. "
        "Bản demo chưa có công cụ xử lý giao hàng; vui lòng liên hệ nhân viên hỗ trợ."
    )


def _call_signature(call: ToolCall) -> str:
    """Create a stable signature regardless of argument key order."""
    arguments = json.dumps(
        call.arguments,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return f"{call.name}:{arguments}"


def run_agent(
    question: str,
    *,
    max_steps: int = 5,
    planner: Planner | None = None,
) -> AgentRun:
    """Run the planner/tool loop within a fixed step budget.

    The same tool call with identical arguments is run at most once per turn.
    A custom planner can be supplied to connect a model or to exercise the loop.
    """
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")

    classification = classify_question(question)
    choose_action = planner or _local_planner
    history: list[dict[str, Any]] = []
    seen_calls: set[str] = set()

    for step in range(1, max_steps + 1):
        action = choose_action(question, classification, history)
        if isinstance(action, str):
            return AgentRun(
                answer=action,
                steps=step,
                stop_reason="final_answer",
                tool_calls=history,
            )

        signature = _call_signature(action)
        if signature in seen_calls:
            return AgentRun(
                answer="Đã dừng vì phát hiện lời gọi công cụ bị lặp.",
                steps=step,
                stop_reason="repeated_tool_call",
                tool_calls=history,
            )
        seen_calls.add(signature)

        tool = TOOL_REGISTRY.get(action.name)
        if tool is None:
            return AgentRun(
                answer=f"Công cụ '{action.name}' không được đăng ký.",
                steps=step,
                stop_reason="unknown_tool",
                tool_calls=history,
            )

        result = tool(**action.arguments)
        history.append(
            {
                "tool": action.name,
                "arguments": action.arguments,
                "result": result,
            }
        )

    return AgentRun(
        answer="Đã dừng vì agent hết ngân sách bước.",
        steps=max_steps,
        stop_reason="step_budget_exhausted",
        tool_calls=history,
    )
