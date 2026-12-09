"""The script that repeats the probes on the official weights cannot be run on the machine this project was made
on. What can be checked here is the part that does not need the weights: that the conversation and the beginning of
the answer it builds, written in the chat format the llama.cpp server produced, are exactly the stored renderings.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("replicate_full_precision", ROOT / "scripts" / "replicate_full_precision.py")
rep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rep)


class TemplateOnly:
    """A stand-in for the tokenizer that knows only the chat format seen in the server's renderings."""

    bos_token = "<bos>"
    bos_token_id = 2

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True, **kwargs):
        assert tokenize is False and add_generation_prompt and kwargs.get("enable_thinking") is False
        role = {"assistant": "model"}
        return "<bos>" + "".join(f"<|turn>{role.get(m['role'], m['role'])}\n{m['content']}<turn|>\n" for m in messages) + "<|turn>model\n"


def test_messages_and_prefix_reproduce_the_stored_renderings():
    rep.check_rendering(TemplateOnly())  # raises SystemExit on any difference


def test_reference_file_holds_three_distinct_prompts_without_a_bos_token():
    ref = json.loads((ROOT / "verification" / "rendered_reference.json").read_text(encoding="utf-8"))["records"]
    assert len(ref) == 3 and len({r["rendered_with_prefill"] for r in ref}) == 3
    assert all(r["rendered_with_prefill"].startswith("<|turn>system\n") and r["rendered_with_prefill"].endswith('"lower_meets_required":') for r in ref)
