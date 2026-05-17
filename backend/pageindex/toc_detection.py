"""
TOC detection — discover TOC pages, check completeness, detect page numbers.
"""

import logging

from .utils import (
    ChatGPT_API,
    extract_json,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Single-page TOC detection
# ---------------------------------------------------------------------------

def toc_detector_single_page(content, model=None):
    """Ask the LLM if a single page contains a TOC."""
    prompt = f"""
    Your job is to detect if there is a table of content provided in the given text.

    Given text: {content}

    return the following JSON format:
    {{
        "thinking": <why do you think there is a table of content in the given text>
        "toc_detected": "<yes or no>",
    }}

    Directly return the final JSON structure. Do not output anything else.
    Please note: abstract,summary, notation list, figure list, table list, etc. are not table of contents."""

    response = ChatGPT_API(model=model, prompt=prompt)
    parsed = extract_json(response)
    return parsed.get("toc_detected", "no")


def find_toc_pages(start_page_index, page_list, opt, log=None):
    """Scan pages starting at *start_page_index* to find contiguous TOC pages."""
    last_page_is_yes = False
    toc_page_list = []
    i = start_page_index

    while i < len(page_list):
        if i >= opt.toc_check_page_num and not last_page_is_yes:
            break
        detected = toc_detector_single_page(page_list[i][0], model=opt.model)
        if detected == "yes":
            if log:
                log.info(f"Page {i} has toc")
            toc_page_list.append(i)
            last_page_is_yes = True
        elif detected == "no" and last_page_is_yes:
            if log:
                log.info(f"Found the last page with toc: {i - 1}")
            break
        i += 1

    if not toc_page_list and log:
        log.info("No toc found")

    return toc_page_list


# ---------------------------------------------------------------------------
# TOC completeness checks
# ---------------------------------------------------------------------------

def check_if_toc_transformation_is_complete(content, toc, model=None):
    prompt = f"""
    You are given a raw table of contents and a  table of contents.
    Your job is to check if the  table of contents is complete.

    Reply format:
    {{
        "thinking": <why do you think the cleaned table of contents is complete or not>
        "completed": "yes" or "no"
    }}
    Directly return the final JSON structure. Do not output anything else."""

    prompt = prompt + "\n Raw Table of contents:\n" + content + "\n Cleaned Table of contents:\n" + toc
    response = ChatGPT_API(model=model, prompt=prompt)
    parsed = extract_json(response)
    return parsed.get("completed", "no")


def check_if_toc_extraction_is_complete(content, toc, model=None):
    prompt = f"""
    You are given a partial document  and a  table of contents.
    Your job is to check if the  table of contents is complete, which it contains all the main sections in the partial document.

    Reply format:
    {{
        "thinking": <why do you think the table of contents is complete or not>
        "completed": "yes" or "no"
    }}
    Directly return the final JSON structure. Do not output anything else."""

    prompt = prompt + "\n Document:\n" + content + "\n Table of contents:\n" + toc
    response = ChatGPT_API(model=model, prompt=prompt)
    parsed = extract_json(response)
    return parsed.get("completed", "no")


# ---------------------------------------------------------------------------
# Page number detection in TOC
# ---------------------------------------------------------------------------

def detect_page_index(toc_content, model=None):
    """Check if the TOC text contains embedded page numbers."""
    prompt = f"""
    You will be given a table of contents.

    Your job is to detect if there are page numbers/indices given within the table of contents.

    Given text: {toc_content}

    Reply format:
    {{
        "thinking": <why do you think there are page numbers/indices given within the table of contents>
        "page_index_given_in_toc": "<yes or no>"
    }}
    Directly return the final JSON structure. Do not output anything else."""

    response = ChatGPT_API(model=model, prompt=prompt)
    parsed = extract_json(response)
    return parsed.get("page_index_given_in_toc", "no")


# ---------------------------------------------------------------------------
# TOC check orchestrator
# ---------------------------------------------------------------------------

def check_toc(page_list, opt=None):
    """Detect whether the document has a TOC and whether it includes page numbers."""
    from .toc_extraction import toc_extractor

    toc_page_list = find_toc_pages(start_page_index=0, page_list=page_list, opt=opt)

    if not toc_page_list:
        return {"toc_content": None, "toc_page_list": [], "page_index_given_in_toc": "no"}

    toc_json = toc_extractor(page_list, toc_page_list, opt.model)

    if toc_json["page_index_given_in_toc"] == "yes":
        return {
            "toc_content": toc_json["toc_content"],
            "toc_page_list": toc_page_list,
            "page_index_given_in_toc": "yes",
        }

    # Search for additional TOC sections with page numbers
    current_start = toc_page_list[-1] + 1
    while current_start < len(page_list) and current_start < opt.toc_check_page_num:
        additional_pages = find_toc_pages(
            start_page_index=current_start, page_list=page_list, opt=opt
        )
        if not additional_pages:
            break

        additional_json = toc_extractor(page_list, additional_pages, opt.model)
        if additional_json["page_index_given_in_toc"] == "yes":
            return {
                "toc_content": additional_json["toc_content"],
                "toc_page_list": additional_pages,
                "page_index_given_in_toc": "yes",
            }
        current_start = additional_pages[-1] + 1

    return {
        "toc_content": toc_json["toc_content"],
        "toc_page_list": toc_page_list,
        "page_index_given_in_toc": "no",
    }
