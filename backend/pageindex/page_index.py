"""
PageIndex — LLM-powered hierarchical document structure extractor.

Given a PDF document, this module:
1. Detects whether a Table of Contents (TOC) exists
2. Extracts/generates document structure with physical page indices
3. Verifies correctness via LLM cross-checking
4. Fixes incorrect entries with targeted retries
5. Recursively splits oversized nodes
"""

import os
import asyncio
import logging

from .utils import (
    BytesIO,
    ConfigLoader,
    JsonLogger,
    add_node_text,
    add_preface_if_needed,
    create_clean_structure_for_description,
    format_structure,
    generate_doc_description,
    generate_summaries_for_structure,
    get_page_tokens,
    get_pdf_name,
    post_processing,
    remove_structure_text,
    write_node_id,
)
from .verification import (
    check_title_appearance_in_start_concurrent,
    validate_and_truncate_physical_indices,
    verify_toc,
)
from .toc_detection import check_toc
from .processing import (
    process_no_toc,
    process_toc_no_page_numbers,
    process_toc_with_page_numbers,
)
from .fixing import fix_incorrect_toc_with_retries

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Main processing pipeline
# ---------------------------------------------------------------------------

async def meta_processor(page_list, mode=None, toc_content=None, toc_page_list=None, start_index=1, opt=None, log=None):
    """Route to the correct processing strategy based on *mode*, then verify."""
    if mode == "process_toc_with_page_numbers":
        toc = process_toc_with_page_numbers(
            toc_content, toc_page_list, page_list,
            toc_check_page_num=opt.toc_check_page_num, model=opt.model, log=log,
        )
    elif mode == "process_toc_no_page_numbers":
        toc = process_toc_no_page_numbers(
            toc_content, toc_page_list, page_list,
            model=opt.model, log=log,
        )
    else:
        toc = process_no_toc(page_list, start_index=start_index, model=opt.model, log=log)

    # Filter out None physical_index items
    toc = [item for item in toc if item.get("physical_index") is not None]

    toc = validate_and_truncate_physical_indices(toc, len(page_list), start_index=start_index, log=log)

    accuracy, incorrect = await verify_toc(page_list, toc, start_index=start_index, model=opt.model)

    if log:
        log.info({"mode": mode, "accuracy": accuracy, "incorrect_results": incorrect})

    if accuracy == 1.0 and not incorrect:
        return toc

    if accuracy > 0.6 and incorrect:
        toc, _remaining = await fix_incorrect_toc_with_retries(
            toc, page_list, incorrect,
            start_index=start_index, max_attempts=3, model=opt.model, log=log,
        )
        return toc

    # Fallback cascade
    if mode == "process_toc_with_page_numbers":
        return await meta_processor(
            page_list, mode="process_toc_no_page_numbers",
            toc_content=toc_content, toc_page_list=toc_page_list,
            start_index=start_index, opt=opt, log=log,
        )
    elif mode == "process_toc_no_page_numbers":
        return await meta_processor(
            page_list, mode="process_no_toc",
            start_index=start_index, opt=opt, log=log,
        )
    else:
        raise RuntimeError("Processing failed: all strategies exhausted")


async def process_large_node_recursively(node, page_list, opt=None, log=None):
    """Recursively split nodes that exceed size thresholds."""
    start = node.get("start_index", 1)
    end = node.get("end_index", start)
    node_page_list = page_list[start - 1 : end]
    token_num = sum(page[1] for page in node_page_list)

    if (end - start > opt.max_page_num_each_node and token_num >= opt.max_token_num_each_node):
        sub_toc = await meta_processor(
            node_page_list, mode="process_no_toc",
            start_index=start, opt=opt, log=log,
        )
        sub_toc = await check_title_appearance_in_start_concurrent(
            sub_toc, page_list, model=opt.model, log=log
        )

        valid_items = [item for item in sub_toc if item.get("physical_index") is not None]

        if valid_items and node.get("title", "").strip() == valid_items[0].get("title", "").strip():
            node["nodes"] = post_processing(valid_items[1:], end)
            node["end_index"] = valid_items[1]["start_index"] if len(valid_items) > 1 else end
        elif valid_items:
            node["nodes"] = post_processing(valid_items, end)
            node["end_index"] = valid_items[0]["start_index"]

    if node.get("nodes"):
        tasks = [
            process_large_node_recursively(child, page_list, opt, log=log)
            for child in node["nodes"]
        ]
        await asyncio.gather(*tasks)

    return node


async def tree_parser(page_list, opt, doc=None, log=None):
    """Top-level orchestrator: detect TOC → extract structure → build tree."""
    if getattr(opt, 'progress_callback', None): opt.progress_callback(20.0, "Analyzing Table of Contents...")
    check_result = check_toc(page_list, opt)
    if log:
        log.info(check_result)

    toc_content = check_result.get("toc_content")
    has_toc_with_pages = (
        toc_content
        and toc_content.strip()
        and check_result["page_index_given_in_toc"] == "yes"
    )

    if has_toc_with_pages:
        if getattr(opt, 'progress_callback', None): opt.progress_callback(30.0, "Extracting document structure...")
        toc = await meta_processor(
            page_list,
            mode="process_toc_with_page_numbers",
            start_index=1,
            toc_content=toc_content,
            toc_page_list=check_result["toc_page_list"],
            opt=opt, log=log,
        )
    else:
        toc = await meta_processor(
            page_list, mode="process_no_toc",
            start_index=1, opt=opt, log=log,
        )

    if getattr(opt, 'progress_callback', None): opt.progress_callback(40.0, "Verifying section boundaries...")
    toc = add_preface_if_needed(toc)
    toc = await check_title_appearance_in_start_concurrent(toc, page_list, model=opt.model, log=log)

    valid_items = [item for item in toc if item.get("physical_index") is not None]
    toc_tree = post_processing(valid_items, len(page_list))

    if getattr(opt, 'progress_callback', None): opt.progress_callback(50.0, "Processing large sections recursively...")
    tasks = [
        process_large_node_recursively(node, page_list, opt, log=log)
        for node in toc_tree
    ]
    await asyncio.gather(*tasks)

    return toc_tree


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def page_index_main(doc, opt=None):
    """Core entry point — parse PDF, build tree, add optional enrichments."""
    log = JsonLogger(doc)

    is_valid_pdf = (
        (isinstance(doc, str) and os.path.isfile(doc) and doc.lower().endswith(".pdf"))
        or isinstance(doc, BytesIO)
    )
    if not is_valid_pdf:
        raise ValueError("Unsupported input type. Expected a PDF file path or BytesIO object.")

    if getattr(opt, 'progress_callback', None): opt.progress_callback(5.0, "Parsing PDF pages...")
    page_list = get_page_tokens(doc)
    log.info({"total_page_number": len(page_list)})
    log.info({"total_token": sum(page[1] for page in page_list)})

    async def _build():
        structure = await tree_parser(page_list, opt, doc=doc, log=log)

        if opt.if_add_node_id == "yes":
            write_node_id(structure)
        if opt.if_add_node_text == "yes":
            add_node_text(structure, page_list)
        if opt.if_add_node_summary == "yes":
            if opt.if_add_node_text == "no":
                add_node_text(structure, page_list)
            await generate_summaries_for_structure(
                structure, 
                model=opt.model,
                progress_callback=getattr(opt, 'progress_callback', None)
            )
            if opt.if_add_node_text == "no":
                remove_structure_text(structure)
            if opt.if_add_doc_description == "yes":
                if getattr(opt, 'progress_callback', None): opt.progress_callback(90.0, "Generating overall document description...")
                clean = create_clean_structure_for_description(structure)
                description = generate_doc_description(clean, model=opt.model)
                return {
                    "doc_name": get_pdf_name(doc),
                    "doc_description": description,
                    "structure": structure,
                }

        if getattr(opt, 'progress_callback', None): opt.progress_callback(100.0, "Finalizing document index...")
        return {
            "doc_name": get_pdf_name(doc),
            "structure": structure,
        }

    return asyncio.run(_build())


def page_index(
    doc,
    model=None,
    toc_check_page_num=None,
    max_page_num_each_node=None,
    max_token_num_each_node=None,
    if_add_node_id=None,
    if_add_node_summary=None,
    if_add_doc_description=None,
    if_add_node_text=None,
    progress_callback=None,
):
    """Public API: index a PDF document and return a hierarchical tree structure."""
    user_opt = {
        arg: value
        for arg, value in locals().items()
        if arg not in ["doc", "progress_callback"] and value is not None
    }
    opt = ConfigLoader().load(user_opt)
    opt.progress_callback = progress_callback
    return page_index_main(doc, opt)