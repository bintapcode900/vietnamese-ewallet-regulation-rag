# test_embed.py
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()
m = SentenceTransformer(os.getenv("EMBED_MODEL"))
m.max_seq_length = 512
v = m.encode(["Ví điện tử là gì?"], normalize_embeddings=True)
print(v.shape)   # kỳ vọng (1, 1024)