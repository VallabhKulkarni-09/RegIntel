"""
Index fixing — correct incorrect TOC entries with targeted LLM retries.
"""

import copy
import asyncio
import logging

from .utils import (
    ChatGPT_API,
    extract_json,
    convert_physical_index_to_int,
)
from .verification import check_title_appearance
from .toc_generation import add_page_number_to_toc

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Single-item fixer
# ---------------------------------------------------------------------------

def single_toc_item_index_fixer(section_title, content, model=None):
    """Ask the LLM to find the correct physical_index for a single title."""
    prompt = """
    You are given a section title and several pages of a document, your job is to find the physical index of the start page of the section in the partial document.

    The provided pages contains tags like <physical_index_X> and <physical_index_X> to indicate the physical location of the page X.

    Reply in a JSON format:
    {
        "thinking": <explain which page, started and closed by <physical_index_X>, contains the start of this section>,
        "physical_index": "<physical_index_X>" (keep the format)
    }
    Directly return the final JSON structure. Do not output anything else."""

    prompt = prompt + "\nSection Title:\n" + str(section_title) + "\nDocument pages:\n" + content
    response = ChatGPT_API(model=model, prompt=prompt)
    parsed = extract_json(response)
    phys = parsed.get("physical_index")
    if phys is None:
        return None
    return convert_physical_index_to_int(phys)


# ---------------------------------------------------------------------------
# Batch fixing with verification
# ---------------------------------------------------------------------------

async def fix_incorrect_toc(toc_with_page_number, page_list, incorrect_results, start_index=1, model=None, log=None):
    """Attempt to fix each incorrect TOC entry by re-asking the LLM with a narrowed page range."""
    incorrect_indices = {r["list_index"] for r in incorrect_results}
    end_index = len(page_list) + start_index - 1
    debug_logs = []

    async def _process_item(incorrect_item):
        list_index = incorrect_item["list_index"]

        if list_index < 0 or list_index >= len(toc_with_page_number):
            return {
                "list_index": list_index,
                "title": incorrect_item.get("title", ""),
                "physical_index": incorrect_item.get("physical_index"),
                "is_valid": False,
            }

        # Find bounding correct items
        prev_correct = start_index - 1
        for i in range(list_index - 1, -1, -1):
            if i not in incorrect_indices and 0 <= i < len(toc_with_page_number):
                pi = toc_with_page_number[i].get("physical_index")
                if pi is not None:
                    prev_correct = pi
                    break

        next_correct = end_index
        for i in range(list_index + 1, len(toc_with_page_number)):
            if i not in incorrect_indices and 0 <= i < len(toc_with_page_number):
                pi = toc_with_page_number[i].get("physical_index")
                if pi is not None:
                    next_correct = pi
                    break

        debug_logs.append({
            "list_index": list_index,
            "title": incorrect_item.get("title", ""),
            "prev_correct": prev_correct,
            "next_correct": next_correct,
        })

        # Build page range text
        page_texts = []
        for page_index in range(prev_correct, next_correct + 1):
            li = page_index - start_index
            if 0 <= li < len(page_list):
                page_texts.append(
                    f"<physical_index_{page_index}>\n"
                    f"{page_list[li][0]}\n"
                    f"<physical_index_{page_index}>\n\n"
                )

        content_range = "".join(page_texts)
        new_physical = single_toc_item_index_fixer(incorrect_item.get("title", ""), content_range, model)

        # Verify the fix
        check_item = incorrect_item.copy()
        check_item["physical_index"] = new_physical
        check_result = await check_title_appearance(check_item, page_list, start_index, model)

        return {
            "list_index": list_index,
            "title": incorrect_item.get("title", ""),
            "physical_index": new_physical,
            "is_valid": check_result.get("answer") == "yes",
        }

    tasks = [_process_item(item) for item in incorrect_results]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Filter out exceptions
    valid_results = []
    for item, result in zip(incorrect_results, results):
        if isinstance(result, Exception):
            if log:
                log.error(f"Processing item {item} generated an exception: {result}")
        else:
            valid_results.append(result)

    # Apply fixes
    invalid_results = []
    for result in valid_results:
        idx = result["list_index"]
        if result["is_valid"] and 0 <= idx < len(toc_with_page_number):
            toc_with_page_number[idx]["physical_index"] = result["physical_index"]
        else:
            invalid_results.append({
                "list_index": result["list_index"],
                "title": result["title"],
                "physical_index": result["physical_index"],
            })

    if log:
        log.info(f"incorrect_results_and_range_logs: {debug_logs}")
        log.info(f"invalid_results: {invalid_results}")

    return toc_with_page_number, invalid_results


async def fix_incorrect_toc_with_retries(
    toc_with_page_number, page_list, incorrect_results,
    start_index=1, max_attempts=3, model=None, log=None,
):
    """Repeatedly attempt to fix incorrect TOC entries up to *max_attempts* times."""
    current_toc = toc_with_page_number
    current_incorrect = incorrect_results

    for attempt in range(max_attempts):
        if not current_incorrect:
            break
        current_toc, current_incorrect = await fix_incorrect_toc(
            current_toc, page_list, current_incorrect, start_index, model, log
        )
        if log:
            log.info(f"Fix attempt {attempt + 1}: {len(current_incorrect)} remaining")

    if current_incorrect and log:
        log.info("Maximum fix attempts reached")

    return current_toc, current_incorrect
