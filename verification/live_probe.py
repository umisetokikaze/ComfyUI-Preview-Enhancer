"""Run using the ComfyUI Python environment, with its checkout on PYTHONPATH."""
import asyncio
import io
import json
import struct
from unittest.mock import AsyncMock

import comfy.options

comfy.options.enable_args_parsing()
import torch
from PIL import Image, ImageChops, ImageStat
from comfy.latent_formats import SD15
from latent_preview import Latent2RGBPreviewer
from server import PromptServer


async def main():
    generator = torch.Generator().manual_seed(1024)
    latent = torch.randn((1, 4, 64, 96), generator=generator)
    previewer = Latent2RGBPreviewer(SD15().latent_rgb_factors)
    image_data = previewer.decode_latent_to_preview_image("JPEG", latent)
    capture = AsyncMock()
    await PromptServer.send_image_with_metadata(capture, image_data, {"node_id": "2"})
    event, data = capture.send_bytes.await_args.args
    offset = 4 + struct.unpack(">I", data[:4])[0]
    decoded = Image.open(io.BytesIO(data[offset:])).convert("RGB")
    reference = image_data[1].resize(decoded.size, Image.Resampling.BILINEAR)
    print(json.dumps({
        "latent_shape": list(latent.shape),
        "decoded_preview_px": image_data[1].size,
        "wire_image_px": decoded.size,
        "jpeg_bytes": len(data) - offset,
        "application_message_bytes": len(PromptServer.encode_bytes(None, event, data)),
        "mean_absolute_rgb_error": sum(ImageStat.Stat(ImageChops.difference(reference, decoded)).mean) / 3,
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
