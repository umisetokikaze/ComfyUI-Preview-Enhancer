# Changelog

## 0.1.0

- Open the original PNG from the context menu of a completed Preview Image or Save Image node.
- Fit the image to the dialog or inspect it at one source pixel per device pixel. Scroll to inspect larger images, switch interpolation, and step through batch outputs.
- Choose the initial view, pixelated rendering, and whether the inspector is enabled in ComfyUI settings.
- Fetch the selected output on demand. Existing workflows and the sampler preview stream keep using their normal execution paths.

Verified with ComfyUI 0.47.0, Frontend 1.61.13 and Chromium. Tests and benchmark methods are included in the source repository.
