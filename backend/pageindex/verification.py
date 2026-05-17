"""
Verification helpers — title appearance checks, TOC accuracy, index validation.
"""

import copy
import random
import asyncio
import logging

from .utils import (
    ChatGPT_API_async,
    extract_json,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Title appearance checks
# ---------------------------------------------------------------------------

async def check_title_appearance(item, page_list, start_index=1, model=None):
    """Ask the LLM whether *title* appears on the page at *physical_index*."""
    title = item.get("title", "")
    physical_index = item.get("physical_index")

    if physical_index is None:
        return {
            "list_index": item.get("list_index"),
            "answer": "no",
            "title": title,
            "page_number": None,
        }

    list_idx = physical_index - start_index
    if list_idx < 0 or list_idx >= len(page_list):
        return {
            "list_index": item.get("list_index"),
            "answer": "no",
            "title": title,
            "page_number": physical_index,
        }

    page_text = page_list[list_idx][0]

    prompt = f"""
    Your job is to check if the given section appears or starts in the given page_text.

    Note: do fuzzy matching, ignore any space inconsistency in the page_text.

    The given section title is {title}.
    The given page_text is {page_text}.

    Reply format:
    {{
        "thinking": <why do you think the section appears or starts in the page_text>
        "answer": "yes or no" (yes if the section appears or starts in the page_text, no otherwise)
    }}
    Directly return the final JSON structure. Do not output anything else."""

    response = await ChatGPT_API_async(model=model, prompt=prompt)
    parsed = extract_json(response)
    answer = parsed.get("answer", "no")

    return {
        "list_index": item.get("list_index"),
        "answer": answer,
        "title": title,
        "page_number": physical_index,
    }


async def check_title_appearance_in_start(title, page_text, model=None, log=None):
    """Check whether *title* is at the very beginning of *page_text*."""
    prompt = f"""
    You will be given the current section title and the current page_text.
    Your job is to check if the current section starts in the beginning of the given page_text.
    If there are other contents before the current section title, then the current section does not start in the beginning of the given page_text.
    If the current section title is the first content in the given page_text, then the current section starts in the beginning of the given page_text.

    Note: do fuzzy matching, ignore any space inconsistency in the page_text.

    The given section title is {title}.
    The given page_text is {page_text}.

    reply format:
    {{
        "thinking": <why do you think the section appears or starts in the page_text>
        "start_begin": "yes or no" (yes if the section starts in the beginning of the page_text, no otherwise)
    }}
    Directly return the final JSON structure. Do not output anything else."""

    response = await ChatGPT_API_async(model=model, prompt=prompt)
    parsed = extract_json(response)
    if log:
        log.info(f"Response: {parsed}")
    return parsed.get("start_begin", "no")


async def check_title_appearance_in_start_concurrent(
    structure, page_list, model=None, log=None
):
    """Concurrently check every item in *structure* for start-of-page alignment."""
    if log:
        log.info("Checking title appearance in start concurrently")

    for item in structure:
        if item.get("physical_index") is None:
            item["appear_start"] = "no"

    tasks = []
    valid_items = []
    for item in structure:
        phys = item.get("physical_index")
        if phys is not None and 0 <= (phys - 1) < len(page_list):
            page_text = page_list[phys - 1][0]
            tasks.append(
                check_title_appearance_in_start(
                    item["title"], page_text, model=model, log=log
                )
            )
            valid_items.append(item)

    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for item, result in zip(valid_items, results):
            if isinstance(result, Exception):
                if log:
                    log.error(f"Error checking start for {item['title']}: {result}")
                item["appear_start"] = "no"
            else:
                item["appear_start"] = result

    return structure


# ---------------------------------------------------------------------------
# TOC verification
# ---------------------------------------------------------------------------

async def verify_toc(page_list, list_result, start_index=1, N=None, model=None):
    """Verify TOC accuracy by spot-checking items against page content."""
    # Find the last valid physical_index
    last_physical_index = None
    for item in reversed(list_result):
        if item.get("physical_index") is not None:
            last_physical_index = item["physical_index"]
            break

    if last_physical_index is None or last_physical_index < len(page_list) / 2:
        return 0, []

    # Determine sample set
    if N is None:
        sample_indices = list(range(len(list_result)))
    else:
        N = min(N, len(list_result))
        sample_indices = random.sample(range(len(list_result)), N)

    # Build check items
    indexed_items = []
    for idx in sample_indices:
        item = list_result[idx]
        if item.get("physical_index") is not None:
            item_copy = item.copy()
            item_copy["list_index"] = idx
            indexed_items.append(item_copy)

    if not indexed_items:
        return 0, []

    tasks = [
        check_title_appearance(item, page_list, start_index, model)
        for item in indexed_items
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    correct = 0
    incorrect = []
    for result in results:
        if isinstance(result, Exception):
            continue
        if result.get("answer") == "yes":
            correct += 1
        else:
            incorrect.append(result)

    total = correct + len(incorrect)
    accuracy = correct / total if total > 0 else 0
    return accuracy, incorrect


# ---------------------------------------------------------------------------
# Physical index validation
# ---------------------------------------------------------------------------

def validate_and_truncate_physical_indices(toc, page_list_length, start_index=1, log=None):
    """Remove physical_index values that exceed the actual document length."""
    if not toc:
        return toc

    max_allowed = page_list_length + start_index - 1
    truncated = []

    for item in toc:
        pi = item.get("physical_index")
        if pi is not None and pi > max_allowed:
            item["physical_index"] = None
            truncated.append({"title": item.get("title", "Unknown"), "original_index": pi})
            if log:
                log.info(f"Removed physical_index for '{item.get('title', 'Unknown')}' (was {pi})")

    if truncated and log:
        log.info(f"Total removed items: {len(truncated)}")

    return toc
