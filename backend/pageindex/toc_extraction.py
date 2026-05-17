"""
TOC extraction — raw TOC text extraction, JSON transformation, continuation support.
"""

import re
import json
import logging

from .utils import (
    ChatGPT_API,
    ChatGPT_API_with_finish_reason,
    extract_json,
    get_json_content,
    convert_page_to_int,
)
from .toc_detection import (
    check_if_toc_transformation_is_complete,
    detect_page_index,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

def _transform_dots_to_colon(text):
    """Replace dot leaders (.........) with colons."""
    text = re.sub(r"\.{5,}", ": ", text)
    text = re.sub(r"(?:\. ){5,}\.?", ": ", text)
    return text


# ---------------------------------------------------------------------------
# TOC extraction & transformation
# ---------------------------------------------------------------------------

def toc_extractor(page_list, toc_page_list, model):
    """Join TOC pages, clean dot-leaders, and detect if page numbers exist."""
    toc_content = ""
    for page_index in toc_page_list:
        toc_content += page_list[page_index][0]
    toc_content = _transform_dots_to_colon(toc_content)
    has_page_index = detect_page_index(toc_content, model=model)

    return {
        "toc_content": toc_content,
        "page_index_given_in_toc": has_page_index,
    }


def toc_transformer(toc_content, model=None):
    """Transform raw TOC text into a JSON list of {structure, title, page}."""
    init_prompt = """
    You are given a table of contents, You job is to transform the whole table of content into a JSON format included table_of_contents.

    structure is the numeric system which represents the index of the hierarchy section in the table of contents. For example, the first section has structure index 1, the first subsection has structure index 1.1, the second subsection has structure index 1.2, etc.

    The response should be in the following JSON format:
    {
    table_of_contents: [
        {
            "structure": <structure index, "x.x.x" or None> (string),
            "title": <title of the section>,
            "page": <page number or None>,
        },
        ...
        ],
    }
    You should transform the full table of contents in one go.
    Directly return the final JSON structure, do not output anything else. """

    prompt = init_prompt + "\n Given table of contents\n:" + toc_content
    last_complete, finish_reason = ChatGPT_API_with_finish_reason(model=model, prompt=prompt)
    is_complete = check_if_toc_transformation_is_complete(toc_content, last_complete, model)

    if is_complete == "yes" and finish_reason == "finished":
        parsed = extract_json(last_complete)
        return convert_page_to_int(parsed.get("table_of_contents", parsed if isinstance(parsed, list) else []))

    last_complete = get_json_content(last_complete)
    max_continuation_attempts = 10
    for _ in range(max_continuation_attempts):
        if is_complete == "yes" and finish_reason == "finished":
            break

        position = last_complete.rfind("}")
        if position != -1:
            last_complete = last_complete[: position + 2]

        cont_prompt = f"""
        Your task is to continue the table of contents json structure, directly output the remaining part of the json structure.
        The response should be in the following JSON format:

        The raw table of contents json structure is:
        {toc_content}

        The incomplete transformed table of contents json structure is:
        {last_complete}

        Please continue the json structure, directly output the remaining part of the json structure."""

        new_complete, finish_reason = ChatGPT_API_with_finish_reason(model=model, prompt=cont_prompt)
        if new_complete.startswith("```json"):
            new_complete = get_json_content(new_complete)
            last_complete = last_complete + new_complete

        is_complete = check_if_toc_transformation_is_complete(toc_content, last_complete, model)

    parsed = json.loads(last_complete) if isinstance(last_complete, str) else last_complete
    toc_list = parsed.get("table_of_contents", parsed) if isinstance(parsed, dict) else parsed
    return convert_page_to_int(toc_list)


def toc_index_extractor(toc, content, model=None):
    """Given a JSON TOC and page text with physical_index tags, match titles to pages."""
    toc_extractor_prompt = """
    You are given a table of contents in a json format and several pages of a document, your job is to add the physical_index to the table of contents in the json format.

    The provided pages contains tags like <physical_index_X> and <physical_index_X> to indicate the physical location of the page X.

    The structure variable is the numeric system which represents the index of the hierarchy section in the table of contents. For example, the first section has structure index 1, the first subsection has structure index 1.1, the second subsection has structure index 1.2, etc.

    The response should be in the following JSON format:
    [
        {
            "structure": <structure index, "x.x.x" or None> (string),
            "title": <title of the section>,
            "physical_index": "<physical_index_X>" (keep the format)
        },
        ...
    ]

    Only add the physical_index to the sections that are in the provided pages.
    If the section is not in the provided pages, do not add the physical_index to it.
    Directly return the final JSON structure. Do not output anything else."""

    prompt = (
        toc_extractor_prompt
        + "\nTable of contents:\n"
        + str(toc)
        + "\nDocument pages:\n"
        + content
    )
    response = ChatGPT_API(model=model, prompt=prompt)
    return extract_json(response)


def extract_toc_content(content, model=None):
    """Extract and clean a raw TOC from page text, with continuation support."""
    prompt = f"""
    Your job is to extract the full table of contents from the given text, replace ... with :

    Given text: {content}

    Directly return the full table of contents content. Do not output anything else."""

    response, finish_reason = ChatGPT_API_with_finish_reason(model=model, prompt=prompt)
    is_complete = check_if_toc_transformation_is_complete(content, response, model)

    if is_complete == "yes" and finish_reason == "finished":
        return response

    max_attempts = 5
    for _ in range(max_attempts):
        if is_complete == "yes" and finish_reason == "finished":
            break
        chat_history = [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": response},
        ]
        cont = "please continue the generation of table of contents , directly output the remaining part of the structure"
        new_response, finish_reason = ChatGPT_API_with_finish_reason(
            model=model, prompt=cont, chat_history=chat_history
        )
        response = response + new_response
        is_complete = check_if_toc_transformation_is_complete(content, response, model)

    if is_complete != "yes":
        raise RuntimeError("Failed to complete table of contents after maximum retries")

    return response
