#!/usr/bin/env python3
"""Measure the original-image inspector against ComfyUI's stock output preview."""

import argparse
import ast
import asyncio
import importlib.util
import io
import json
import math
import mimetypes
import os
from pathlib import Path
import shutil
import statistics
import sys
import subprocess
import tempfile
from types import SimpleNamespace

import aiohttp
from aiohttp import web
import numpy as np
from PIL import Image, __version__ as pillow_version, features
from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
FILENAME = 'bench-2048x1536.png'
VIEWPORT = {'width': 1280, 'height': 960}
FORMATS = {
    'stock-default': '',
    'stock-webp-90': '&preview=webp%3B90',
    'inspector': '',
}


def make_fixture(destination):
    """Create a deterministic RGB fixture with gradients, edges and fine detail."""
    width, height = 2048, 1536
    y, x = np.ogrid[:height, :width]
    rng = np.random.default_rng(21457)
    grain = rng.integers(-7, 8, size=(height, width), dtype=np.int16)
    fine = np.where((y > 860) & (x > 1170), ((x + y) % 4 < 2) * 64 - 32, 0)
    circle = (x - 740) ** 2 + (y - 620) ** 2 < 395 ** 2
    bands = ((x + 2 * y) // 63 % 2) * 17
    rgb = np.stack((
        21 + x * 159 // width + y * 42 // height + fine + grain + 50 * circle,
        49 + y * 125 // height + x * 29 // width + fine + grain + bands,
        18 + (width - x) * 120 // width + y * 71 // height - fine + grain + bands,
    ), axis=-1)
    image = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    # Match SaveImage's PNG compression level.
    image.save(destination, compress_level=4)
    return image


def load_view_handler(core, output_dir):
    """Execute the checkout's /view function without initializing model runtimes."""
    server_file = core / 'server.py'
    tree = ast.parse(server_file.read_text(), filename=str(server_file))
    view = next(node for node in ast.walk(tree)
                if isinstance(node, ast.AsyncFunctionDef) and node.name == 'view_image')
    view.decorator_list = []
    spec = importlib.util.spec_from_file_location('bench_folder_paths', core / 'folder_paths.py')
    folder_paths = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(core))
    try:
        spec.loader.exec_module(folder_paths)
    finally:
        sys.path.pop(0)
    folder_paths.set_output_directory(str(output_dir))
    namespace = {
        'web': web,
        'Image': Image,
        'BytesIO': io.BytesIO,
        'mimetypes': mimetypes,
        'folder_paths': folder_paths,
        'os': os,
        'self': SimpleNamespace(asset_manager=SimpleNamespace(enabled=False)),
    }
    module = ast.Module(body=[view], type_ignores=[])
    exec(compile(module, str(server_file), 'exec'), namespace)
    return namespace['view_image']


def compare_pixels(reference, body):
    with Image.open(io.BytesIO(body)) as image:
        actual = image.convert('RGB')
        if actual.size != reference.size:
            actual = actual.resize(reference.size, Image.Resampling.BICUBIC)
        difference = np.asarray(reference, dtype=np.float32) - np.asarray(actual, dtype=np.float32)
        mse = float(np.mean(difference ** 2))
        return {
            'format': image.format,
            'body_bytes': len(body),
            'width': image.width,
            'height': image.height,
            'exact_rgb_pixels_percent': round(100 * float(np.mean(np.all(difference == 0, axis=2))), 2),
            'psnr_db': round(10 * math.log10(255 ** 2 / mse), 2) if mse else None,
        }


async def run(args):
    with tempfile.TemporaryDirectory(prefix='comfy-preview-bench-') as folder:
        output_dir = Path(folder)
        reference = make_fixture(output_dir / FILENAME)
        server = web.Application()
        server.add_routes([web.get('/view', load_view_handler(args.core, output_dir))])
        server.router.add_static('/web/', ROOT / 'web')

        async def page(_request):
            return web.FileResponse(ROOT / 'benchmark' / 'page.html')

        server.router.add_get('/', page)
        runner = web.AppRunner(server)
        await runner.setup()
        try:
            site = web.TCPSite(runner, '127.0.0.1', 0)
            await site.start()
            host, port = runner.addresses[0]
            origin = f'http://{host}:{port}'
            result = await measure(args, origin, reference)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        finally:
            await runner.cleanup()


async def blink_metrics(session):
    response = await session.send('Performance.getMetrics')
    metrics = {sample['name']: sample['value'] for sample in response['metrics']}
    return {
        'layout_style_ms': metrics['LayoutDuration'] + metrics['RecalcStyleDuration'],
        'main_thread_ms': metrics['TaskDuration'],
    }


async def measure(args, origin, reference):
    results = {}
    async with aiohttp.ClientSession() as client:
        for name, query in FORMATS.items():
            async with client.get(f'{origin}/view?filename={FILENAME}&type=output{query}') as response:
                response.raise_for_status()
                body = await response.read()
                results[name] = compare_pixels(reference, body)

    runs = {name: [] for name in FORMATS}
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(executable_path=args.chromium)
        try:
            for index in range(args.runs + args.warmup):
                order = list(FORMATS)
                # Each mode occupies each measurement position equally over three rounds.
                offset = index % len(order)
                for name in order[offset:] + order[:offset]:
                    context = await browser.new_context(viewport=VIEWPORT, device_scale_factor=1)
                    try:
                        page = await context.new_page()
                        requests = []
                        page.on('request', lambda req: requests.append(req.url)
                                if req.url.startswith(origin + '/view?') else None)
                        await page.goto(origin, wait_until='load')
                        await page.wait_for_function('typeof window.prepareCase === "function"')
                        data = {'name': name, 'filename': FILENAME, 'query': FORMATS[name]}
                        await page.evaluate('data => window.prepareCase(data)', data)
                        idle_requests = len(requests)
                        cdp = await context.new_cdp_session(page)
                        await cdp.send('Performance.enable')
                        before = await blink_metrics(cdp)
                        sample = await page.evaluate('() => window.runCase()')
                        after = await blink_metrics(cdp)
                        for key in before:
                            sample[key] = (after[key] - before[key]) * 1000
                        sample['idle_view_requests'] = idle_requests
                        sample['active_view_requests'] = len(requests) - idle_requests
                        if sample['natural_size'] != [results[name]['width'], results[name]['height']]:
                            raise ValueError(f'{name} browser dimensions do not match HTTP image: {sample}')
                        if sample['idle_view_requests'] != 0 or sample['active_view_requests'] != 1:
                            raise ValueError(f'{name} unexpected /view request counts: {requests}')
                        has_preview = 'preview=' in requests[0]
                        if has_preview != (name == 'stock-webp-90'):
                            raise ValueError(f'{name} requested the wrong format: {requests[0]}')
                        if name == 'inspector':
                            await page.get_by_role('button', name='1:1', exact=True).click()
                            sample['one_to_one_css_box'] = await page.locator('dialog img').evaluate(
                                'img => [img.getBoundingClientRect().width, img.getBoundingClientRect().height]'
                            )
                            if sample['one_to_one_css_box'] != sample['natural_size'] or len(requests) != 1:
                                raise ValueError(f'1:1 should show native size without a new request: {sample}')
                        if index >= args.warmup:
                            runs[name].append(sample)
                    finally:
                        await context.close()
        finally:
            await browser.close()
        browser_version = browser.version

    for name, samples in runs.items():
        # Two animation frames bound layout/raster opportunity, not CPU use.
        for metric in ('to_decode_ms', 'to_two_raf_ms', 'canvas_draw_read_ms', 'layout_style_ms', 'main_thread_ms'):
            values = sorted(sample[metric] for sample in samples)
            results[name][metric] = {
                'median': round(statistics.median(values), 2),
                'p90': round(values[math.ceil(0.90 * len(values)) - 1], 2),
            }
        metrics = ['css_box', 'idle_view_requests', 'active_view_requests']
        if name == 'inspector':
            metrics.append('one_to_one_css_box')
        for metric in metrics:
            values = {tuple(sample[metric]) if isinstance(sample[metric], list)
                      else sample[metric] for sample in samples}
            if len(values) != 1:
                raise ValueError(f'{name} inconsistent {metric}: {values}')
            results[name][metric] = values.pop()
    return {
        'core_commit': subprocess.check_output(
            ['git', '-C', str(args.core), 'rev-parse', 'HEAD'], text=True).strip(),
        'chromium': browser_version,
        'pillow': pillow_version,
        'libwebp': features.version_module('webp'),
        'numpy': np.__version__,
        'viewport': VIEWPORT,
        'runs_per_case': args.runs,
        'warmup_per_case': args.warmup,
        'cases': results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', required=True, type=Path, help='ComfyUI core checkout')
    parser.add_argument('--chromium', default=shutil.which('chromium'),
                        help='Use a specific Chromium executable, or the Playwright Chromium fallback')
    parser.add_argument('--runs', default=15, type=int)
    parser.add_argument('--warmup', default=3, type=int)
    args = parser.parse_args()
    if args.runs < 1 or args.warmup < 0:
        parser.error('use at least one measured run and zero or more warmups')
    asyncio.run(run(args))


if __name__ == '__main__':
    main()
