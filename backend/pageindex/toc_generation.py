"""
TOC generation — generate TOC from scratch and assign page numbers via LLM.
"""

import re
import json
import logging

from .utils import (
    ChatGPT_API,
    ChatGPT_API_with_finish_reason,
    extract_json,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# TOC page-number assignment via LLM
# ---------------------------------------------------------------------------

def add_page_number_to_toc(part, structure, model=None):
    """Ask the LLM to assign physical_index tags to TOC items given page text."""
    fill_prompt = """
    You are given an JSON structure of a document and a partial part of the document. Your task is to check if the title that is described in the structure is started in the partial given document.

    The provided text contains tags like <physical_index_X> and <physical_index_X> to indicate the physical location of the page X.

    If the full target section starts in the partial given document, insert the given JSON structure with the "start": "yes", and "start_index": "<physical_index_X>".

    If the full target section does not start in the partial given document, insert "start": "no",  "start_index": None.

    The response should be in the following format.
        [
            {
                "structure": <structure index, "x.x.x" or None> (string),
                "title": <title of the section>,
                "start": "<yes or no>",
                "physical_index": "<physical_index_X> (keep the format)" or None
            },
            ...
        ]
    The given structure contains the result of the previous part, you need to fill the result of the current part, do not change the previous result.
    Directly return the final JSON structure. Do not output anything else."""

    prompt = (
        fill_prompt
        + f"\n\nCurrent Partial Document:\n{part}\n\nGiven Structure\n{json.dumps(structure, indent=2)}\n"
    )
    raw = ChatGPT_API(model=model, prompt=prompt)
    result = extract_json(raw)

    if isinstance(result, list):
        for item in result:
            item.pop("start", None)
    elif isinstance(result, dict):
        result.pop("start", None)
        result = [result]

    return result


# ---------------------------------------------------------------------------
# TOC generation from scratch (no existing TOC)
# ---------------------------------------------------------------------------

def generate_toc_init(part, model=None):
    """Generate an initial hierarchical structure from document text."""
    prompt = """
    You are an expert in extracting hierarchical tree structure, your task is to generate the tree structure of the document.

    The structure variable is the numeric system which represents the index of the hierarchy section in the table of contents. For example, the first section has structure index 1, the first subsection has structure index 1.1, the second subsection has structure index 1.2, etc.

    For the title, you need to extract the original title from the text, only fix the space inconsistency.

    The provided text contains tags like <physical_index_X> and <physical_index_X> to indicate the start and end of page X.

    For the physical_index, you need to extract the physical index of the start of the section from the text. Keep the <physical_index_X> format.

    The response should be in the following format.
        [
            {{
                "structure": <structure index, "x.x.x"> (string),
                "title": <title of the section, keep the original title>,
                "physical_index": "<physical_index_X> (keep the format)"
            }},

        ],


    Directly return the final JSON structure. Do not output anything else."""

    prompt = prompt + "\nGiven text\n:" + part
    response, finish_reason = ChatGPT_API_with_finish_reason(model=model, prompt=prompt)

    if finish_reason == "finished":
        return extract_json(response)
    raise RuntimeError(f"generate_toc_init failed with finish_reason: {finish_reason}")


def generate_toc_continue(toc_content, part, model=None):
    """Continue building the hierarchical structure for the next text group."""
    prompt = """
    You are an expert in extracting hierarchical tree structure.
    You are given a tree structure of the previous part and the text of the current part.
    Your task is to continue the tree structure from the previous part to include the current part.

    The structure variable is the numeric system which represents the index of the hierarchy section in the table of contents. For example, the first section has structure index 1, the first subsection has structure index 1.1, the second subsection has structure index 1.2, etc.

    For the title, you need to extract the original title from the text, only fix the space inconsistency.

    The provided text contains tags like <physical_index_X> and <physical_index_X> to indicate the start and end of page X.

    For the physical_index, you need to extract the physical index of the start of the section from the text. Keep the <physical_index_X> format.

    The response should be in the following format.
        [
            {
                "structure": <structure index, "x.x.x"> (string),
                "title": <title of the section, keep the original title>,
                "physical_index": "<physical_index_X> (keep the format)"
            },
            ...
        ]

    Directly return the additional part of the final JSON structure. Do not output anything else."""

    prompt = (
        prompt
        + "\nGiven text\n:"
        + part
        + "\nPrevious tree structure\n:"
        + json.dumps(toc_content, indent=2)
    )
    response, finish_reason = ChatGPT_API_with_finish_reason(model=model, prompt=prompt)
    if finish_reason == "finished":
        return extract_json(response)
    raise RuntimeError(f"generate_toc_continue failed with finish_reason: {finish_reason}")


def remove_first_physical_index_section(text):
    """Remove the first <physical_index_X>...</physical_index_X> block."""
    pattern = r"<physical_index_\d+>.*?<physical_index_\d+>"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return text.replace(match.group(0), "", 1)
    return text
