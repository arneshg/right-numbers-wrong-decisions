# Written after the extension's freeze

Files here were written after `docs/EXTENSION_PROTOCOL.md` was frozen (commit `ef36fde`) and are kept outside the
paths that are uploaded to the notebook sessions, so that the code archive of every held-out session stays the frozen
one. `after_extension.sh` runs the steps after the last held-out sessions; `ext_causal_by_position.py` is the
correction of one patch set's join in the causal experiments (paper section 8.11, supplement appendix E).
