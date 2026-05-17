"""
Processing strategies — route documents through TOC-based or from-scratch pipelines.
"""

import copy
import logging

from .utils import convert_physical_index_to_int
from .page_grouping import (
    remove_page_number,
    extract_matching_page_pairs,
    calculate_page_offset,
    add_page_offset_to_toc_json,
    _build_tagged_pages,
    page_list_to_group_text,
)
from .toc_extraction import (
    toc_transformer,
    toc_index_extractor,
)
from .toc_generation import (
    add_page_number_to_toc,
    generate_toc_init,
    generate_toc_continue,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Processing strategies
# ---------------------------------------------------------------------------

def process_no_toc(page_list, start_index=1, model=None, log=None):
    """Generate structure from scratch when no TOC is found."""
    page_contents, token_lengths = _build_tagged_pages(page_list, start_index)
    group_texts = page_list_to_group_text(page_contents, token_lengths)
    if log:
        log.info(f"len(group_texts): {len(group_texts)}")

    toc = generate_toc_init(group_texts[0], model)
    for group_text in group_texts[1:]:
        additional = generate_toc_continue(toc, group_text, model)
        if isinstance(additional, list):
            toc.extend(additional)
    if log:
        log.info(f"generate_toc: {toc}")

    toc = convert_physical_index_to_int(toc)
    if log:
        log.info(f"convert_physical_index_to_int: {toc}")
    return toc


def process_toc_no_page_numbers(toc_content, toc_page_list, page_list, start_index=1, model=None, log=None):
    """Process a TOC that has no embedded page numbers."""
    toc_json = toc_transformer(toc_content, model)
    if log:
        log.info(f"toc_transformer: {toc_json}")

    page_contents, token_lengths = _build_tagged_pages(page_list, start_index)
    group_texts = page_list_to_group_text(page_contents, token_lengths)
    if log:
        log.info(f"len(group_texts): {len(group_texts)}")

    toc_with_pages = copy.deepcopy(toc_json)
    for group_text in group_texts:
        toc_with_pages = add_page_number_to_toc(group_text, toc_with_pages, model)
    if log:
        log.info(f"add_page_number_to_toc: {toc_with_pages}")

    toc_with_pages = convert_physical_index_to_int(toc_with_pages)
    if log:
        log.info(f"convert_physical_index_to_int: {toc_with_pages}")
    return toc_with_pages


def process_toc_with_page_numbers(toc_content, toc_page_list, page_list, toc_check_page_num=None, model=None, log=None):
    """Process a TOC that includes page numbers — cross-reference to find offset."""
    toc_with_page = toc_transformer(toc_content, model)
    if log:
        log.info(f"toc_with_page_number: {toc_with_page}")

    toc_no_page = remove_page_number(copy.deepcopy(toc_with_page))

    start_page_index = toc_page_list[-1] + 1
    main_content = ""
    end_page = min(start_page_index + (toc_check_page_num or 20), len(page_list))
    for page_index in range(start_page_index, end_page):
        main_content += (
            f"<physical_index_{page_index + 1}>\n"
            f"{page_list[page_index][0]}\n"
            f"<physical_index_{page_index + 1}>\n\n"
        )

    toc_with_physical = toc_index_extractor(toc_no_page, main_content, model)
    if log:
        log.info(f"toc_with_physical_index: {toc_with_physical}")

    toc_with_physical = convert_physical_index_to_int(toc_with_physical)
    if log:
        log.info(f"toc_with_physical_index (int): {toc_with_physical}")

    matching_pairs = extract_matching_page_pairs(toc_with_page, toc_with_physical, start_page_index)
    if log:
        log.info(f"matching_pairs: {matching_pairs}")

    offset = calculate_page_offset(matching_pairs)
    if log:
        log.info(f"offset: {offset}")

    toc_with_page = add_page_offset_to_toc_json(toc_with_page, offset)
    if log:
        log.info(f"toc_with_page_number: {toc_with_page}")

    toc_with_page = process_none_page_numbers(toc_with_page, page_list, model=model)
    if log:
        log.info(f"toc_with_page_number (fixed nones): {toc_with_page}")

    return toc_with_page


def process_none_page_numbers(toc_items, page_list, start_index=1, model=None):
    """Fill in missing physical_index values by searching neighboring page ranges."""
    for i, item in enumerate(toc_items):
        if "physical_index" in item and item["physical_index"] is not None:
            continue

        # Find bounding physical indices
        prev_idx = start_index
        for j in range(i - 1, -1, -1):
            if toc_items[j].get("physical_index") is not None:
                prev_idx = toc_items[j]["physical_index"]
                break

        next_idx = len(page_list) + start_index - 1
        for j in range(i + 1, len(toc_items)):
            if toc_items[j].get("physical_index") is not None:
                next_idx = toc_items[j]["physical_index"]
                break

        # Build page text for the range
        page_texts = []
        for page_index in range(prev_idx, next_idx + 1):
            list_idx = page_index - start_index
            if 0 <= list_idx < len(page_list):
                page_texts.append(
                    f"<physical_index_{page_index}>\n"
                    f"{page_list[list_idx][0]}\n"
                    f"<physical_index_{page_index}>\n\n"
                )

        if not page_texts:
            continue

        item_copy = copy.deepcopy(item)
        item_copy.pop("page", None)

        result = add_page_number_to_toc("".join(page_texts), [item_copy], model)

        if not result or not isinstance(result, list) or not result[0]:
            continue

        phys = result[0].get("physical_index")
        if isinstance(phys, str) and phys.startswith("<physical_index"):
            try:
                item["physical_index"] = int(phys.split("_")[-1].rstrip(">").strip())
                item.pop("page", None)
            except (ValueError, IndexError):
                pass

    return toc_items
