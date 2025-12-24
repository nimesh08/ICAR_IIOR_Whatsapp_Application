# llm.py
# --------------------------------------------------------------------
# CropBot core (UI-free). Call generate_reply(history=[...], last_message="...")
# and get back a structured response grounded in ./crop/<crop>/*.txt files.
#
# Requirements:
#   pip install openai
#
# Endpoint: any OpenAI-compatible base_url (OpenAI, OpenRouter, Google OAI shim, etc.)
# --------------------------------------------------------------------

import os
import json
import glob
import io
import traceback
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from difflib import SequenceMatcher
from contextlib import redirect_stdout
# from dotenv import load_dotenv
# load_dotenv()
from openai import OpenAI


# ============================
# Public API
# ============================
def generate_reply(
    history: List[Dict[str, Any]],
    last_message: str,
    *,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model_name: Optional[str] = None,
    crop_dir: str | Path = "./crop",
    debug: bool = False,
    max_iters: int = 6,
) -> Dict[str, Any]:
    """
    Generate a single short paragraph reply grounded ONLY in local crop files.

    Parameters
    ----------
    history : List[Dict[str, Any]]
        Your DB records, each like:
          {
            'id': 39, 'chat_id': 4, 'direction': 0|1, 'message_type': 0,
            'text': 'Hello', 'translated_text': None, ...
            ... (other keys ignored)
          }
        - direction 0 => user message
        - direction 1 => llm/assistant message
        The list is assumed to be in chronological order (oldest -> newest).
        If empty, this is the user's first message.

    last_message : str
        The latest raw user message (e.g., from WhatsApp). This will be appended
        as the final "user" turn, after the converted `history`.

    api_key : str | None
        API key for the OpenAI-compatible endpoint. If None, uses:
        - OPENAI_API_KEY or OPENROUTER_API_KEY (first found)

    base_url : str | None
        OpenAI-compatible base URL. If None, uses env BASE_URL or defaults to:
        "https://api.openai.com/v1"

        Examples:
          - OpenAI:        https://api.openai.com/v1
          - OpenRouter:    https://openrouter.ai/api/v1
          - Google (shim): https://generativelanguage.googleapis.com/v1beta/openai/

    model_name : str | None
        Model identifier. Defaults to env MODEL_NAME or "gpt-4o-mini".
        Examples:
          - "gpt-4o-mini"
          - "google/gemma-3-27b-it"
          - "gemini-2.5-flash"

    crop_dir : str | Path
        Path to ./crop base directory. Must contain subfolders with .txt files
        (e.g., ./crop/Sunflower/*.txt).

    debug : bool
        If True, returns logs, tool traces, and final message list.

    max_iters : int
        Max tool-call iterations.

    Returns
    -------
    Dict[str, Any] with keys:
      - "answer": str
      - "resolved_crop": Optional[str]
      - "used_files": List[str]
      - "logs": str
      - "tool_traces": List[Dict[str, Any]]   # only if debug=True
      - "messages": List[Dict[str, Any]]      # only if debug=True
    """
    # ---------- config ----------
    crop_base_dir = Path(crop_dir)

    if model_name is None:
        model_name = os.getenv("MODEL_NAME", "gpt-4o-mini")

    if base_url is None:
        base_url = os.getenv("BASE_URL", "https://api.openai.com/v1")

    if api_key is None:
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "Missing API key. Pass api_key=... or set OPENAI_API_KEY / OPENROUTER_API_KEY."
        )

    client = OpenAI(
        api_key=api_key, 
    base_url=base_url
    )

    # ---------- logging ----------
    buf = io.StringIO()
    debug_enabled = bool(debug)
    tool_traces: List[Dict[str, Any]] = []
    resolved_crop: Optional[str] = None
    used_files: List[str] = []

    def _log(*a):
        if debug_enabled:
            print(*a, file=buf, flush=True)

    # ---------- helper fns (FS + normalize) ----------
    def list_available_crops(base_dir: Path) -> List[str]:
        if not base_dir.exists():
            return []
        return sorted([p.name for p in base_dir.iterdir() if p.is_dir()])

    def normalize_name(s: str) -> str:
        return "".join(ch for ch in s.lower() if ch.isalnum())

    def resolve_crop_name(candidate: str, crops: List[str]) -> Optional[str]:
        if not candidate:
            return None
        n_cand = normalize_name(candidate)
        if not crops:
            return None
        norm_map = {normalize_name(c): c for c in crops}
        if n_cand in norm_map:
            return norm_map[n_cand]
        best, best_ratio = None, 0.0
        for c in crops:
            ratio = SequenceMatcher(None, n_cand, normalize_name(c)).ratio()
            if ratio > best_ratio:
                best_ratio, best = ratio, c
        return best if best_ratio >= 0.75 else None

    def read_crop_files(crop: str, max_files: int = 50, max_chars_total: int = 0) -> Dict[str, Any]:
        folder = crop_base_dir / crop
        if not folder.exists() or not folder.is_dir():
            return {"ok": False, "error": f"Folder not found: {folder}", "files": []}
        paths = sorted(glob.glob(str(folder / "*.txt")))
        if not paths:
            return {"ok": False, "error": f"No .txt files in {folder}", "files": []}
        files = []
        remaining = None if max_chars_total <= 0 else max_chars_total
        for p in paths[:max_files]:
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception as e:
                files.append({"path": p, "error": str(e)})
                continue
            if remaining is None:
                files.append({"path": p, "content": content})
            else:
                if len(content) > remaining:
                    content = content[:remaining]
                remaining -= len(content)
                files.append({"path": p, "content": content})
                if remaining <= 0:
                    break
        return {"ok": True, "crop": crop, "files": files}

    # ---------- tools schema ----------
    def build_tools_schema() -> List[Dict[str, Any]]:
        available = list_available_crops(crop_base_dir)
        return [
            {
                "type": "function",
                "function": {
                    "name": "infer_crop",
                    "description": (
                        "Return the target crop name for this conversation. "
                        "Use prior chat + the latest user message to infer the crop. "
                        "Provide a single concise crop string (e.g., 'Sunflower', 'Niger','Safflower','Linseed','Groundnut'). "
                        f"Known crops on disk: {', '.join(available) if available else '(none found)'}."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "candidate": {
                                "type": "string",
                                "description": "Crop to use (e.g., 'Sunflower', 'Niger','Safflower','Linseed','Groundnut')."
                            }
                        },
                        "required": ["candidate"],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_crop_files",
                    "description": "Read .txt files from ./crop/<crop>/ and return their contents.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "crop": {
                                "type": "string",
                                "description": "Canonical crop folder name."
                            },
                            "max_files": {
                                "type": "integer",
                                "default": 50, "minimum": 1, "maximum": 1000,
                                "description": "Limit how many .txt files to read.",
                            },
                            "max_chars_total": {
                                "type": "integer",
                                "default": 0, "minimum": 0, "maximum": 0,
                                "description": "Max total characters across files (0 = unlimited).",
                            },
                        },
                        "required": ["crop"],
                        "additionalProperties": False,
                    },
                },
            },
        ]

    def route_function(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name == "infer_crop":
            crops = list_available_crops(crop_base_dir)
            canonical = resolve_crop_name(args.get("candidate", ""), crops)
            return {
                "candidate": args.get("candidate"),
                "resolved": canonical,
                "available_crops": crops,
                "ok": canonical is not None,
                "message": (None if canonical else "Unknown crop; try one of available_crops."),
            }
        if name == "read_crop_files":
            crop = args.get("crop", "")
            max_files = int(args.get("max_files", 50))
            max_chars_total = int(args.get("max_chars_total", 0))
            return read_crop_files(crop, max_files=max_files, max_chars_total=max_chars_total)
        return {"error": f"Unknown function '{name}'"}

    SYSTEM_MSG = """
You are CropBot.   
Goal: produce ONE short, crisp paragraph (3–5 sentences) that answers the user's latest query about the specified crop, grounded ONLY in the provided local text files.

Plan:
1) Decide the crop from conversation (use previous chat + current user query). Call infer_crop with a single-word candidate.
2) After infer_crop returns a canonical crop (ok=true), call read_crop_files to load all .txt files for that crop.
3) Read the tool output and write ONE concise paragraph summarizing the most relevant guidance from the files for the user's ask.
4) Do NOT invent facts. If files are missing or crop unresolved, briefly ask for clarification in one sentence.

Language Rule:
- Automatically detect the language of the user's message.  
- Respond entirely in that same language until the user explicitly says "switch to [language]" or "reply in English", etc.  
- Maintain the same tone and style (clear, informative, and concise) across all supported languages.

Style:
- 1 paragraph, no bullets, no headings, no links.
- Keep it factual, focused, and grounded in the text files only.
""" 

    # ---------- convert your DB history + last user message ----------
    # If history is empty: first message scenario -> just use last_message as a single user turn.
    conversation = _build_conversation_from_db_history(history)
    conversation.append({"role": "user", "content": (last_message or "").strip()})

    # Compose final message list for the model (prepend our system prompt)
    tools = build_tools_schema()
    messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_MSG}]
    messages.extend(conversation)

    # ---------- run agent loop ----------
    logs_init = f"[OK] Client ready. Model={model_name}, Base URL={base_url}\nCrop folder={Path(crop_base_dir).resolve()}\n"
    if Path(crop_base_dir).exists():
        crops_on_disk = ", ".join(sorted([p.name for p in Path(crop_base_dir).iterdir() if p.is_dir()])) or "(none found)"
    else:
        crops_on_disk = "(none found)"
    logs_init += f"Crops on disk: {crops_on_disk}\n"

    answer_text: str = ""
    error_text: Optional[str] = None

    try:
        with redirect_stdout(buf):
            for _ in range(max_iters):
                resp = client.chat.completions.create(
                    model="gemini-2.5-flash",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                    #api_key=os.getenv("LLM_API_KEY"),
                    #base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                )
                msg = resp.choices[0].message
                messages.append(_to_chat_message_dict(msg))

                if getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        fn = tc.function.name
                        args = json.loads(tc.function.arguments or "{}")
                        _log(f"[MODEL->TOOL] {fn} args={args}")
                        result = route_function(fn, args)

                        if fn == "infer_crop":
                            resolved_crop = result.get("resolved") or resolved_crop
                        if fn == "read_crop_files" and result.get("ok"):
                            used_files = [f.get("path") for f in result.get("files", []) if "path" in f]

                        tool_traces.append({
                            "name": fn,
                            "args": args,
                            "result_summary": _summarize_tool_result(result),
                        })

                        messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})
                    continue

                # Final answer
                answer_text = msg.content or ""
                break

            if not answer_text:
                final = client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                )
                answer_text = final.choices[0].message.content or ""

    except Exception as e:
        error_text = f"[Error] {e}"
        traceback.print_exc()

    logs = logs_init + buf.getvalue()
    if error_text:
        logs += (("\n" if logs else "") + error_text)

    out: Dict[str, Any] = {
        "answer": answer_text or (error_text or "Sorry—something went wrong."),
        "resolved_crop": resolved_crop,
        "used_files": used_files,
        "logs": logs if debug_enabled or error_text else "",
        "tool_traces": tool_traces if debug_enabled else [],
    }
    if debug_enabled:
        out["messages"] = messages
    return out


# ============================
# Internals
# ============================

def _build_conversation_from_db_history(db_history: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """
    Convert your DB message rows into OpenAI-style chat messages.

    Rules:
    - direction 0 => 'user'
    - direction 1 => 'assistant' (llm)
    - prefer 'translated_text' if present, else use 'text'
    - skip empty/None texts
    - ignore message_type & other fields
    - if db_history is empty, returns [] (the caller will add last_message)
    """
    conv: List[Dict[str, str]] = []
    if not db_history:
        return conv

    for row in db_history:
        try:
            direction = row.get("direction", 0)
            # in case it's stored as string "0"/"1"
            if isinstance(direction, str) and direction.isdigit():
                direction = int(direction)

            role = "assistant" if direction == 1 else "user"
            text = (row.get("translated_text") or row.get("text") or "").strip()
            if not text:
                continue

            conv.append({"role": role, "content": text})
        except Exception:
            # skip any bad rows silently
            continue

    return conv


def _to_chat_message_dict(m) -> Dict[str, Any]:
    d: Dict[str, Any] = {"role": m.role, "content": m.content if isinstance(m.content, str) else (m.content or "")}
    if getattr(m, "tool_calls", None):
        d["tool_calls"] = [{
            "id": tc.id,
            "type": "function",
            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
        } for tc in m.tool_calls]
    return d


def _summarize_tool_result(result: Dict[str, Any]) -> Dict[str, Any]:
    if "error" in result and result.get("error"):
        return {"ok": False, "error": result.get("error")}
    s: Dict[str, Any] = {"ok": result.get("ok", False)}
    if "resolved" in result:
        s["resolved"] = result.get("resolved")
    if "files" in result:
        s["files_count"] = len(result.get("files", []))
    if "crop" in result:
        s["crop"] = result.get("crop")
    return s
