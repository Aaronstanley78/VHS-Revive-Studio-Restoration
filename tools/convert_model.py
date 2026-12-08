"""Convert an OpenModelDB model (.pth / .safetensors, any architecture spandrel supports) to ONNX.

Usage: python convert_model.py <model.pth> <out.onnx> [--fp16]
Writes a JSON line with scale, channels and architecture on success.
"""
import json
import sys

import torch
from spandrel import ModelLoader

src, dst = sys.argv[1], sys.argv[2]
desc = ModelLoader().load_from_file(src)
model = desc.model.eval().float()
ch = desc.input_channels
x = torch.rand(1, ch, 64, 64)
with torch.no_grad():
    torch.onnx.export(model, x, dst, opset_version=17, input_names=["input"], output_names=["output"],
                      dynamic_axes={"input": {0: "b", 2: "h", 3: "w"}, "output": {0: "b", 2: "h2", 3: "w2"}},
                      dynamo=False)
print(json.dumps({"scale": desc.scale, "channels": ch, "architecture": desc.architecture.name,
                  "size_requirements": {"multiple_of": getattr(desc.size_requirements, "multiple_of", 1),
                                        "minimum": getattr(desc.size_requirements, "minimum", 0)}}))
