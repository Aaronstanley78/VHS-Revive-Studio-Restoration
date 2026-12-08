"""Export a trained VRNE checkpoint to ONNX + model card, after validation on the test set.

    python tools/vrne/export_onnx.py --ckpt runs/denoise/best.pt --data data/vrne/index.json \
        --name "VRNE Denoise 1.0" --out models/vrne/vrne_denoise_1_0

The card's "validated" flag is set to true only when the model beats the classical filter on the held-out test
set (PSNR and SSIM, see compare_classic.py) AND you confirm the visual check on real captures with
--visual-ok. Without that flag the app does not show the model.
"""
import argparse
import json
import os
import sys
import time

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model import build                   # noqa: E402
from compare_classic import compare      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", required=True, help="path without extension")
    ap.add_argument("--version", default="1.0")
    ap.add_argument("--licence", default="MIT")
    ap.add_argument("--trained-on", default="")
    ap.add_argument("--visual-ok", action="store_true", help="you checked the results on real VHS captures")
    ap.add_argument("--max-test", type=int, default=200)
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    args, prof = ck["args"], ck["profile"]
    model = build(args["task"], args["frames"], prof["base"]).eval()
    scale = int(args["task"][2]) if args["task"] in ("sr2", "sr4") else 1
    model.load_state_dict(ck["model"])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    dummy = torch.rand(1, 3 * args["frames"], 128, 128)
    torch.onnx.export(model, dummy, a.out + ".onnx", opset_version=17, input_names=["input"], output_names=["output"],
                      dynamic_axes={"input": {0: "b", 2: "h", 3: "w"}, "output": {0: "b", 2: "h", 3: "w"}},
                      dynamo=False)
    res = compare(model, a.data, args["task"], args["frames"], max_items=a.max_test)
    better = res["model"]["psnr"] > res["classic"]["psnr"] and res["model"]["ssim"] > res["classic"]["ssim"]
    card = {"name": a.name, "task": args["task"], "version": a.version, "frames": args["frames"],
            "validated": bool(better and a.visual_ok), "scale": scale, "metrics": res, "licence": a.licence,
            "trained_on": a.trained_on, "exported": time.strftime("%Y-%m-%d"), "epochs": ck["epoch"] + 1,
            "architecture": "VRNE residual U-Net, base %d" % prof["base"]}
    with open(a.out + ".json", "w") as fh:
        json.dump(card, fh, indent=2)
    print(json.dumps(res, indent=1))
    print("validated:", card["validated"], "(beats classical filter: %s, visual check confirmed: %s)" % (better, a.visual_ok))


if __name__ == "__main__":
    main()
