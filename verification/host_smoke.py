"""Verify the installed extension on a disposable local CPU ComfyUI instance."""
import argparse
import io
from tempfile import NamedTemporaryFile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:18188")
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args = parser.parse_args()
    with NamedTemporaryFile(dir=args.input_dir, prefix="preview-enhancer-", suffix=".png", delete=False) as tmp:
        fixture = Path(tmp.name)
    expected = Image.effect_mandelbrot((2048, 1536), (-2, -1, 1, 1), 128).convert("RGB")
    expected.save(fixture)
    prompt = {
        "1": {"class_type": "LoadImage", "inputs": {"image": fixture.name}},
        "2": {"class_type": "PreviewImage", "inputs": {"images": ["1", 0]}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["1", 0], "filename_prefix": "qa/verified"}},
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        page = browser.new_page(device_scale_factor=2)
        page.goto(args.url, wait_until="domcontentloaded")
        page.wait_for_function("window.app?.graph && !!window.LiteGraph?.registered_node_types?.SaveImage")
        page.evaluate("""async()=>{await app.extensionManager.setting.set("Comfy.VueNodes.Enabled",true); await app.extensionManager.setting.set("Comfy.Node.DownscaleImagePreviews",true)}""")
        page.evaluate("prompt => app.loadApiJson(prompt, 'Integration')", prompt)
        # Exercise the ordinary saved-workflow load and execution paths.
        page.evaluate("""async () => {
            const workflow = app.graph.serialize()
            await app.loadGraphData(workflow, true, true, 'Smoke.json')
        }""")
        assert page.evaluate("app.queuePrompt(0, 1)")
        page.wait_for_function("app.nodeOutputs['2']?.images?.length && app.nodeOutputs['3']?.images?.length")
        page.wait_for_function("""() => Array.from(document.querySelectorAll('[data-testid="main-image"]'))
            .filter(img => img.currentSrc.startsWith('blob:') && img.naturalWidth === 1024 && img.naturalHeight === 768)
            .length >= 2""")
        print("Nodes 2.0 generated 1024 × 768 display copies")
        for node_id, file_type in [(2, "temp"), (3, "output")]:
            page.evaluate("""id => {
                const node = app.graph.getNodeById(id)
                const menu = app.collectNodeMenuItems(node)
                menu.find(item => item?.content === 'Inspect original image').callback()
            }""", node_id)
            page.wait_for_function("document.querySelector('dialog[open] img')?.naturalWidth === 2048")
            image = page.locator("dialog[open] img")
            assert image.evaluate("(img) => img.naturalHeight") == 1536
            assert image.evaluate("(img) => new URL(img.src).searchParams.get('type')") == file_type
            assert image.evaluate("(img) => !new URL(img.src).searchParams.has('preview')")
            response = page.request.get(image.evaluate("(img) => img.src"))
            assert response.ok
            with Image.open(io.BytesIO(response.body())) as original:
                assert original.convert("RGB").tobytes() == expected.tobytes()
            page.get_by_role("button", name="1:1", exact=True).click()
            assert image.evaluate("(img) => img.getBoundingClientRect().width * devicePixelRatio") == 2048
            page.keyboard.press("Escape")
            page.locator("dialog[open]").wait_for(state="hidden")
            print(f"{file_type}: original 2048 × 1536, menu open and Esc passed")
        browser.close()
    fixture.unlink()


if __name__ == "__main__":
    main()
