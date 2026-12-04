"""CPU-only ONNX INT8 multilingual embedder (EN / Bangla / Banglish) with zero PyTorch dependency."""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

_BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_WS_RE = re.compile(r"\s+")


def normalize_report_text(text: str | None) -> str:
    if text is None:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = s.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
    s = s.translate(_BANGLA_DIGITS)
    return _WS_RE.sub(" ", s).strip()


class BanglishOnnxEmbedder:
    def __init__(self, bundle_dir: str | Path = "models/onnx_embed_bundle_v4", num_threads: int | None = None):
        root = Path(bundle_dir)
        self.meta = json.loads((root / "bundle_meta.json").read_text(encoding="utf-8"))
        self.embedding_dim = int(self.meta["embedding_dim"])
        self.prefix_passage = str(self.meta.get("prefix_passage", ""))
        self.prefix_query = str(self.meta.get("prefix_query", ""))
        self.accepts_token_type_ids = bool(self.meta.get("accepts_token_type_ids", False))
        self.recommended_dup_threshold = float(self.meta.get("recommended_dup_threshold", 0.80))

        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = num_threads or min(4, os.cpu_count() or 2)
        opts.inter_op_num_threads = 1

        self.session = ort.InferenceSession(
            str(root / self.meta["onnx_file"]),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=int(self.meta.get("max_length", 128)))
        self.tokenizer.enable_padding(
            pad_id=int(self.meta.get("pad_token_id", 1)),
            pad_token=str(self.meta.get("pad_token", "<pad>")),
        )

    def encode(self, texts: list[str], mode: str = "passage", batch_size: int = 32) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.embedding_dim), dtype=np.float32)
        prefix = self.prefix_query if mode == "query" else self.prefix_passage
        cleaned = [normalize_report_text(t) for t in texts]
        prefixed = [f"{prefix}{t if t else ' '}" for t in cleaned]

        chunks = []
        for i in range(0, len(prefixed), batch_size):
            encs = self.tokenizer.encode_batch(prefixed[i : i + batch_size])
            feed = {
                "input_ids": np.array([e.ids for e in encs], dtype=np.int64),
                "attention_mask": np.array([e.attention_mask for e in encs], dtype=np.int64),
            }
            if self.accepts_token_type_ids:
                feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)
            chunks.append(self.session.run(["sentence_embedding"], feed)[0])
        return np.vstack(chunks).astype(np.float32)
