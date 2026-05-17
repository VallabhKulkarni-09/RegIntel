"""
Page grouping — page offset calculation, tagged pages, and LLM context windowing.
"""

import math
import logging

from .utils import count_tokens

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Page offset computation
# ---------------------------------------------------------------------------

def remove_page_number(data):
    """Recursively strip 'page_number' keys from a nested dict/list."""
    if isinstance(data, dict):
        data.pop("page_number", None)
        for key in list(data.keys()):
            if "nodes" in key:
                remove_page_number(data[key])
    elif isinstance(data, list):
        for item in data:
            remove_page_number(item)
    return data


def extract_matching_page_pairs(toc_page, toc_physical_index, start_page_index):
    """Match TOC items by title and build (page, physical_index) pairs."""
    pairs = []
    for phy_item in toc_physical_index:
        for page_item in toc_page:
            if phy_item.get("title") == page_item.get("title"):
                physical_index = phy_item.get("physical_index")
                if physical_index is not None:
                    try:
                        if int(physical_index) >= start_page_index:
                            pairs.append({
                                "title": phy_item.get("title"),
                                "page": page_item.get("page"),
                                "physical_index": physical_index,
                            })
                    except (ValueError, TypeError):
                        continue
    return pairs


def calculate_page_offset(pairs):
    """Find the most common (physical_index - page_number) difference."""
    differences = []
    for pair in pairs:
        try:
            differences.append(pair["physical_index"] - pair["page"])
        except (KeyError, TypeError):
            continue

    if not differences:
        return 0

    counts = {}
    for d in differences:
        counts[d] = counts.get(d, 0) + 1
    return max(counts.items(), key=lambda x: x[1])[0]


def add_page_offset_to_toc_json(data, offset):
    """Convert 'page' to 'physical_index' by adding *offset*."""
    for item in data:
        page = item.get("page")
        if page is not None and isinstance(page, int):
            item["physical_index"] = page + offset
            item.pop("page", None)
    return data


# ---------------------------------------------------------------------------
# Text grouping for LLM context windows
# ---------------------------------------------------------------------------

def _build_tagged_pages(page_list, start_index):
    """Build a list of (tagged_text, token_count) tuples."""
    page_contents = []
    token_lengths = []
    for i, (text, _tokens) in enumerate(page_list):
        page_idx = start_index + i
        tagged = f"<physical_index_{page_idx}>\n{text}\n<physical_index_{page_idx}>\n\n"
        page_contents.append(tagged)
        token_lengths.append(count_tokens(tagged, model=None))
    return page_contents, token_lengths


def page_list_to_group_text(page_contents, token_lengths, max_tokens=20000, overlap_page=1):
    """Split tagged page texts into groups that fit within *max_tokens*."""
    num_tokens = sum(token_lengths)

    if num_tokens <= max_tokens:
        return ["".join(page_contents)]

    subsets = []
    current_subset = []
    current_token_count = 0

    expected_parts = math.ceil(num_tokens / max_tokens)
    avg_tokens = math.ceil(((num_tokens / expected_parts) + max_tokens) / 2)

    for i, (page_content, page_tokens) in enumerate(zip(page_contents, token_lengths)):
        if current_token_count + page_tokens > avg_tokens:
            subsets.append("".join(current_subset))
            overlap_start = max(i - overlap_page, 0)
            current_subset = list(page_contents[overlap_start:i])
            current_token_count = sum(token_lengths[overlap_start:i])

        current_subset.append(page_content)
        current_token_count += page_tokens

    if current_subset:
        subsets.append("".join(current_subset))

    return subsets
