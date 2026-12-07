import assert from 'node:assert/strict'
import test from 'node:test'
import { createPreviewExtension, getOriginalImages, originalImageUrl } from '../web/preview.js'
import { imageCssSize } from '../web/viewer.js'

const base = 'https://comfy.example/proxy/'
const api = { apiURL: (route) => `/proxy/api${route}` }
const temp = { filename: 'image 01.png', subfolder: '', type: 'temp' }
const output = { filename: '出力 #2 &!.png', subfolder: 'my shots/01', type: 'output' }

function outputFor(id, images) {
  return { [id]: { images } }
}

test('builds a base-aware original-file URL with encoded parameters only', () => {
  const result = new URL(originalImageUrl(api, { ...output, preview: 'webp;80' }), base)
  assert.equal(result.pathname, '/proxy/api/view')
  assert.deepEqual(Object.fromEntries(result.searchParams), output)
})

test('starts on the selected batch image even if earlier metadata was malformed', () => {
  const node = { id: 7, imageIndex: 2 }
  const state = outputFor(7, [null, temp, output])
  assert.deepEqual(getOriginalImages(node, state, api, base), {
    files: [temp, output],
    startIndex: 1,
  })
})

test('uses the containing subgraph output, even when the root has the same local node ID', () => {
  const id = '48407631-baae-4b89-ae3d-58cdc11ee667'
  const graph = { id, isRootGraph: false }
  const state = { ...outputFor('7', [output]), ...outputFor(`${id}:7`, [temp]) }
  assert.deepEqual(getOriginalImages({ id: 7, graph }, state, api, base).files, [temp])
  assert.deepEqual(getOriginalImages({ id: 7, graph }, outputFor(7, [output]), api, base).files, [])
})

test('uses the locator supplied by the host when available', () => {
  const state = { ...outputFor('7', [output]), ...outputFor('host-locator', [temp]) }
  const images = getOriginalImages({ id: 7 }, state, api, base, 'host-locator')
  assert.deepEqual(images.files, [temp])
})

test('recovers file metadata from a rendered same-origin preview URL', () => {
  const node = { id: 7, imgs: [{ src: '/proxy/view?filename=image+01.png&type=temp&preview=webp%3B80&channel=rgb&rand=2' }] }
  assert.deepEqual(getOriginalImages(node, {}, api, base).files, [temp])
})

test('ignores external, live and unrelated rendered sources', () => {
  const node = { id: 7, imgs: [
    { src: 'https://elsewhere.example/proxy/api/view?filename=example.png' },
    { src: 'blob:https://comfy.example/abc' },
    { src: 'https://comfy.example/unrelated/view?filename=example.png' },
    { src: '/proxy/api/view?filename=example.png&type=unknown' },
    { src: 'http://[' },
  ] }
  assert.deepEqual(getOriginalImages(node, {}, api, base).files, [])
})

test('honors opt-out and limits the menu to supported built-in nodes', () => {
  const disabled = createPreviewExtension({ extensionManager: { setting: { get: () => false } } }, api)
  assert.deepEqual(disabled.getNodeMenuItems({ id: 7, type: 'SaveImage' }), [])
  const enabled = createPreviewExtension({}, api)
  assert.deepEqual(enabled.getNodeMenuItems({ id: 7, type: 'CustomSaveImage' }), [])
})

test('fit respects both viewport dimensions and skips enlargement', () => {
  assert.deepEqual(imageCssSize(2000, 1000, 1200, 500, 'Fit', 2), { width: 1000, height: 500 })
  assert.deepEqual(imageCssSize(400, 800, 150, 500, 'Fit', 2), { width: 150, height: 300 })
  assert.deepEqual(imageCssSize(200, 100, 1200, 500, 'Fit', 2), { width: 200, height: 100 })
})

test('1:1 assigns one physical pixel to each source pixel at fractional DPR', () => {
  assert.deepEqual(imageCssSize(2000, 1000, 1200, 500, '1:1', 1.25), { width: 1600, height: 800 })
  assert.deepEqual(imageCssSize(2000, 1000, 1200, 500, '1:1', 2), { width: 1000, height: 500 })
})
