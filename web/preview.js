import { openViewer } from './viewer.js'

const SUPPORTED_NODES = new Set(['PreviewImage', 'SaveImage'])
const IMAGE_TYPES = new Set(['input', 'output', 'temp'])

const settingIds = {
  enabled: 'PreviewEnhancer.Inspector.Enabled',
  initialView: 'PreviewEnhancer.Inspector.InitialView',
  pixelated: 'PreviewEnhancer.Inspector.Pixelated',
}

function nodeLocator(node) {
  const id = String(node.id)
  const graphId = node.graph?.isRootGraph === false ? node.graph.id : null

  // Match ComfyUI's node locator, which uses the containing graph's UUID.
  if (!id || id.includes(':')) {
    const encoded = encodeURIComponent(id)
    return graphId ? `~subgraph:${graphId}:${encoded}` : `~root:${encoded}`
  }
  return graphId ? `${graphId}:${id}` : id
}

function toImageFile(result) {
  if (typeof result?.filename !== 'string' || !result.filename) return null
  const type = result.type ?? 'output'
  if (!IMAGE_TYPES.has(type)) return null

  return {
    filename: result.filename,
    subfolder: typeof result.subfolder === 'string' ? result.subfolder : '',
    type,
  }
}

function imageFromPreview(img, endpoint, base) {
  const source = img?.currentSrc || img?.src
  if (!source) return null
  let url
  try {
    url = new URL(source, base)
  } catch {
    return null
  }
  if (url.origin !== endpoint.origin) return null
  const legacyPath = endpoint.pathname.replace(/\/api\/view$/, '/view')
  if (url.pathname !== endpoint.pathname && url.pathname !== legacyPath) return null

  return toImageFile({
    filename: url.searchParams.get('filename'),
    subfolder: url.searchParams.get('subfolder'),
    type: url.searchParams.get('type'),
  })
}

export function getOriginalImages(node, outputs, api, base, locator) {
  const results = outputs?.[locator ?? nodeLocator(node)]?.images
  let images = Array.isArray(results) ? results.map(toImageFile) : []
  if (!images.some(Boolean) && node.imgs?.length) {
    const endpoint = new URL(api.apiURL('/view'), base)
    if (endpoint.origin === new URL(base).origin) {
      images = node.imgs.map((img) => imageFromPreview(img, endpoint, base))
    }
  }

  const files = images.filter(Boolean)
  const selected = node.imageIndex ?? 0
  const startIndex = images[selected] ? images.slice(0, selected).filter(Boolean).length : 0
  return { files, startIndex }
}

export function originalImageUrl(api, image) {
  const params = new URLSearchParams({
    filename: image.filename,
    subfolder: image.subfolder,
    type: image.type,
  })
  return api.apiURL(`/view?${params}`)
}

export function createPreviewExtension(app, api) {
  let activeDialog
  const getSetting = (id) => app.extensionManager?.setting?.get?.(id) ?? app.ui?.settings?.getSettingValue?.(id)

  return {
    name: 'PreviewEnhancer.OriginalImage',
    settings: [
      {
        id: settingIds.enabled,
        name: 'Enable image inspector',
        category: ['Preview Enhancer', 'Inspector', 'Enable image inspector'],
        type: 'boolean',
        defaultValue: true,
      },
      {
        id: settingIds.initialView,
        name: 'Initial view',
        category: ['Preview Enhancer', 'Inspector', 'Initial view'],
        type: 'combo',
        options: ['Fit', '1:1'],
        defaultValue: 'Fit',
      },
      {
        id: settingIds.pixelated,
        name: 'Pixelated rendering',
        category: ['Preview Enhancer', 'Inspector', 'Pixelated rendering'],
        type: 'boolean',
        defaultValue: false,
      },
    ],
    getNodeMenuItems(node) {
      const nodeType = node.comfyClass ?? node.constructor.comfyClass ?? node.type
      if (!SUPPORTED_NODES.has(nodeType) || getSetting(settingIds.enabled) === false) return []

      const locator = app.extensionManager?.workflow?.nodeToNodeLocatorId?.(node)
      const { files, startIndex } = getOriginalImages(node, app.nodeOutputs, api, document.baseURI, locator)
      if (!files.length) return []
      return [{
        content: 'Inspect original image',
        callback: () => {
          if (activeDialog?.open) return
          const dialog = openViewer({
            files,
            startIndex,
            urlFor: (file) => originalImageUrl(api, file),
            initialView: getSetting(settingIds.initialView),
            pixelated: getSetting(settingIds.pixelated) === true,
            fallbackFocus: app.canvas?.canvas,
          })
          activeDialog = dialog
          dialog.addEventListener('close', () => {
            if (activeDialog === dialog) activeDialog = undefined
          }, { once: true })
        },
      }]
    },
  }
}
