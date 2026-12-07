# ComfyUI-Preview-Enhancer

[日本語](README.md)

Inspect the original PNG from a completed **Preview Image** or **Save Image** node. Open the node menu and choose **Inspect original image**. Existing workflows need no edits.

## Install

**[GitHub Releases](https://github.com/umisetokikaze/ComfyUI-Preview-Enhancer/releases)** — Download the versioned extension ZIP from the release assets. Extract it into `ComfyUI/custom_nodes/`. Check that `ComfyUI/custom_nodes/ComfyUI-Preview-Enhancer/__init__.py` exists, restart ComfyUI, and reload the browser. No build or extra Python packages are required.

**Git checkout** — From `ComfyUI/custom_nodes/`, clone this repository using the URL shown under GitHub’s **Code** button. Restart ComfyUI and reload the page. To update a clean checkout, run `git pull --ff-only` inside it.

**ComfyUI-Manager** — Once the pack is published to Comfy Registry, search for **preview-enhancer** under Custom Nodes and install the pack. Use one installation method per ComfyUI instance. To uninstall, remove it through Manager or remove the manually installed folder, then restart and reload.

## Inspect an output

1. Run a workflow containing Preview Image or Save Image.
2. Open the node’s context menu and select **Inspect original image**. Select **Fit** to view the whole frame or **1:1** to match one image pixel to one device pixel. Scroll to inspect an area outside the viewport.
3. Use **Pixelated** to switch interpolation, **Previous / Next** to move through a batch, and **Esc** to close.

Search Settings for **Preview Enhancer** to change the initial view, the default interpolation, or whether the menu item is enabled. The menu appears after a supported node has an image. A Preview Image file can expire when ComfyUI cleans its temporary directory. Run the workflow again to recreate it.

## What changes on screen

In a ComfyUI 0.47.0 / Frontend 1.61.13 test, Nodes 2.0 created a 1,024 × 768 display copy of a 2,048 × 1,536 PNG. The inspector opened all 2,048 × 1,536 pixels, with an exact RGB match. With the default transfer format ComfyUI already serves the PNG. If the normal preview uses lossy JPEG or WebP, inspecting the original may transfer more data. Opening the menu added zero image requests in the benchmark, and opening the inspector requested the selected image once.

For full resolution inside the node itself, ComfyUI also provides **Downscale large image previews** in Settings. Sampling previews use a separate latent-image and WebSocket path. [Measurements (Japanese)](MEASUREMENTS.md) · [Source investigation (Japanese)](RESEARCH.md)

Bug reports and pull requests are welcome in English or Japanese. [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT License](LICENSE)
