import sys, platform
import torch, faiss, numpy as np
from sentence_transformers import SentenceTransformer

print("Python:", sys.version.split()[0], "|", platform.machine())
print("torch:", torch.__version__)
print("MPS (GPU của chip M1) khả dụng:", torch.backends.mps.is_available())
print("faiss OK:", faiss.IndexFlatIP(4).is_trained)
print("numpy:", np.__version__)
