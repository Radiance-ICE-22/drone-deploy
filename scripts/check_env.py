import sys

import torch
import yaml
from pymavlink import mavutil

print("Python:", sys.version)
print("PyTorch:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())

if torch.cuda.is_available():
    x = torch.ones((1, 3, 224, 224), dtype=torch.float32, device="cuda")
    result = x.sum().item()
    print("CUDA tensor sum:", result)
else:
    print("Skipping CUDA tensor test: CUDA is not available.")
assert torch.cuda.is_available()
print(torch.cuda.get_device_name(0))
