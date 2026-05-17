import os
import json
from typing import Optional
import litellm

from ..models.schemas import QARequest, QAResponse, Citation, ReasoningStep
from ..services.filesystem_service import FilesystemService
import fitz  # PyMuPDF

# Model is resolved via LLM_MODEL env variable (see utils.py for full provider list)
DEFAULT_MODEL = os.getenv("LLM_MODEL", "blackboxai/moonshotai/kimi-k2.6")

class OpenAIQAService:
    def __init__(self, fs: FilesystemService):
        self.fs = fs
        self.model = DEFAULT_MODEL

    async def answer(self, request: QARequest) -> QAResponse:
        """
        Multi-hop Q&A over a PageIndex tree.

        Strategy:
        1. Load the tree JSON and extract all node summaries (light-weight pass)
        2. Use Gemini to identify which nodes are relevant to the question (tree navigation)
        3. Load the actual PDF page text for those nodes
        4. Use Gemini with full page content to generate a cited, reasoned answer
        """
        meta = self.fs.load_meta(request.doc_id)
        raw_tree = self.fs.load_tree(request.doc_id)

        if not meta or not raw_tree:
            raise ValueError(
                f"Document {request.doc_id} not found or not indexed"
            )

        # Step 1: Flatten tree into a navigable summary for the first LLM call
        flattened_nodes = self._flatten_tree(raw_tree)
        tree_summary_text = self._format_tree_for_navigation(flattened_nodes)

        # Step 2: Ask Gemini to navigate the tree and identify relevant nodes
        navigation_prompt = f"""You are a regulatory document expert. Given the document tree structure below and a question, identify the most relevant sections to answer the question. This requires multi-hop reasoning — you may need to navigate to multiple sections that cross-reference each other.

DOCUMENT TREE:
{tree_summary_text}

QUESTION: {request.question}

Respond with a JSON object in this exact format:
{{
  "relevant_node_ids": ["node_id_1", "node_id_2"],
  "reasoning_steps": [
    {{"step": 1, "action": "Navigated to section X because Y", "node_id": "..."}},
    {{"step": 2, "action": "Cross-referenced with section Z because W", "node_id": "..."}}
  ],
  "navigation_rationale": "Brief explanation of retrieval strategy"
}}

Return ONLY valid JSON. No markdown, no explanation outside the JSON."""

        def _call_llm(messages):
            kwargs = {"model": self.model, "messages": messages}
            if os.getenv("LLM_API_BASE"):
                kwargs["api_base"] = os.getenv("LLM_API_BASE")
            if os.getenv("LLM_API_KEY"):
                kwargs["api_key"] = os.getenv("LLM_API_KEY")
            return litellm.completion(**kwargs)

        # Step 2: Ask the LLM to navigate the tree and identify relevant nodes
        nav_response = _call_llm([{"role": "user", "content": navigation_prompt}])
        nav_content = nav_response.choices[0].message.content
        
        # Robustly extract JSON block
        def extract_json_content(content: str) -> str:
            import re
            match = re.search(r"```[jJ][sS][oO][nN]\s*(.*?)\s*```", content, re.DOTALL)
            if match:
                return match.group(1).strip()
            match = re.search(r"```\s*(.*?)\s*```", content, re.DOTALL)
            if match:
                return match.group(1).strip()
            # Fallback to finding first { and last }
            start = content.find('{')
            end = content.rfind('}')
            if start != -1 and end != -1:
                return content[start:end+1].strip()
            return content.strip()

        nav_data = json.loads(extract_json_content(nav_content))
        relevant_node_ids = nav_data.get("relevant_node_ids", [])
        raw_steps = nav_data.get("reasoning_steps", [])

        # Step 3: Load page text for relevant nodes
        pdf_path = self.fs.get_pdf_path(request.doc_id, meta.filename)
        node_contents = self._load_node_contents(
            str(pdf_path), flattened_nodes, relevant_node_ids
        )

        # Step 4: Generate final answer with citations
        context_text = self._format_node_contents(node_contents)
        conversation = []
        for msg in request.conversation_history[-6:]:  # Last 3 turns
            conversation.append(
                {"role": msg["role"], "content": msg["content"]}
            )

        answer_prompt = f"""You are a senior regulatory affairs expert analyzing pharmaceutical documents. Answer the following question using ONLY the provided document sections. You must cite specific sections in your answer.

DOCUMENT: {meta.filename}

RETRIEVED SECTIONS:
{context_text}

QUESTION: {request.question}

Instructions:
- Answer thoroughly and precisely
- Reference specific sections by their title and page numbers
- If the answer requires connecting information from multiple sections, explicitly explain the connection
- If you cannot answer from the provided sections, say so clearly
- End with a confidence level: HIGH (answer fully supported), MEDIUM (partially supported), or LOW (insufficient information)

Format your response as JSON:
{{
  "answer": "Your detailed answer here...",
  "citations": [
    {{
      "node_id": "...",
      "section_title": "...",
      "start_page": 0,
      "end_page": 0,
      "relevance_snippet": "One sentence explaining why this section was critical to the answer"
    }}
  ],
  "confidence": "HIGH|MEDIUM|LOW"
}}"""

        messages = conversation + [{"role": "user", "content": answer_prompt}]
        answer_response = _call_llm(messages)
        answer_content = answer_response.choices[0].message.content

        answer_data = json.loads(extract_json_content(answer_content))

        citations = [Citation(**c) for c in answer_data.get("citations", [])]
        reasoning_steps = [
            ReasoningStep(
                step_number=s.get("step", i + 1),
                action=s.get("action", ""),
                node_visited=s.get("node_id", ""),
            )
            for i, s in enumerate(raw_steps)
        ]

        total_tokens = answer_response.usage.total_tokens if answer_response.usage else 0

        return QAResponse(
            answer=answer_data.get("answer", ""),
            citations=citations,
            reasoning_steps=reasoning_steps,
            confidence=answer_data.get("confidence", "LOW"),
            tokens_used=total_tokens,
        )

    def _flatten_tree(self, raw_tree: dict | list) -> list[dict]:
        """Flatten the nested tree into a list for easy lookup by node_id."""
        flat = []

        def walk(nodes):
            if isinstance(nodes, list):
                for n in nodes:
                    flat.append(n)
                    walk(n.get("nodes", []))
            elif isinstance(nodes, dict):
                # PageIndex root has 'structure', children have 'nodes'
                nodes_list = nodes.get("structure", nodes.get("nodes", []))
                if nodes_list:
                    for n in nodes_list:
                        flat.append(n)
                        walk(n.get("nodes", []))

        walk(raw_tree)
        return flat

    def _format_tree_for_navigation(self, flat_nodes: list[dict]) -> str:
        lines = []
        for n in flat_nodes:
            nid = n.get("node_id", "?")
            title = n.get("title", "Untitled")
            start = n.get("start_index", "?")
            end = n.get("end_index", "?")
            summary = (
                n.get("summary", "")[:200] if n.get("summary") else ""
            )
            lines.append(f"[{nid}] {title} (pages {start}-{end}): {summary}")
        return "\n".join(lines)

    def _load_node_contents(
        self,
        pdf_path: str,
        flat_nodes: list[dict],
        node_ids: list[str],
    ) -> list[dict]:
        """Load actual page text from the PDF for the specified nodes."""
        node_map = {n.get("node_id"): n for n in flat_nodes}
        doc = fitz.open(pdf_path)
        contents = []
        for nid in node_ids:
            node = node_map.get(nid)
            if not node:
                continue
            start = max(0, node.get("start_index", 0) - 1)  # 0-indexed
            end = min(
                len(doc) - 1, node.get("end_index", start) - 1
            )
            pages_text = []
            for page_num in range(start, end + 1):
                if page_num < len(doc):
                    pages_text.append(doc[page_num].get_text())
            contents.append(
                {
                    "node_id": nid,
                    "title": node.get("title", ""),
                    "start_page": node.get("start_index", 0),
                    "end_page": node.get("end_index", 0),
                    "text": "\n".join(pages_text)[:8000],
                }
            )
        doc.close()
        return contents

    def _format_node_contents(self, node_contents: list[dict]) -> str:
        parts = []
        for nc in node_contents:
            parts.append(
                f"--- SECTION: {nc['title']} (pages {nc['start_page']}-{nc['end_page']}) "
                f"[node_id: {nc['node_id']}] ---\n{nc['text']}\n"
            )
        return "\n".join(parts)
