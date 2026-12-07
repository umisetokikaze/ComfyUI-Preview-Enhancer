# ComfyUI Preview Enhancer

Open the original PNG from a **Preview Image** or **Save Image** node. Inspect fine detail at **1:1** without changing your workflow.

[Install](#install) · [日本語](README.ja.md)

<a href=".github/assets/preview-node.png"><img src=".github/assets/preview-node.png" width="350" alt="Before: the whole spiral fits inside a Save Image node."></a> <a href=".github/assets/original-inspector.png"><img src=".github/assets/original-inspector.png" width="350" alt="After: the small spiral at the center fills the inspector at 1:1."></a>

The same 2,048 × 1,536 PNG in both views. At **1:1**, one image pixel occupies one display pixel.

## Install

1. [Download the v0.1.0 extension ZIP](https://github.com/umisetokikaze/ComfyUI-Preview-Enhancer/releases/download/v0.1.0/ComfyUI-Preview-Enhancer-v0.1.0.zip) and extract it into `ComfyUI/custom_nodes/`.
2. Check that `ComfyUI/custom_nodes/ComfyUI-Preview-Enhancer/__init__.py` exists, then restart ComfyUI and reload the browser.

## Inspect an image

Run your workflow, then right-click the output node and choose **Inspect original image**.

- **Fit** shows the whole frame. **1:1** shows the original pixels. Scroll to inspect another area.
- **Pixelated** switches interpolation. For batch outputs, use **Previous** and **Next** to move between images.
- Press **Esc** to return to the graph. In Settings, search for **Preview Enhancer** to set the initial view.

The inspector loads the selected output on demand. For previews during sampling, use ComfyUI’s built-in preview settings.

Tested with ComfyUI 0.47.0 and Frontend 1.61.13 in Chromium.

[Measurements (日本語)](MEASUREMENTS.md) · [Preview pipeline (日本語)](RESEARCH.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
