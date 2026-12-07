const VIEWER_STYLES = `
.preview-enhancer-dialog {
  width: min(80rem, 94vw);
  height: min(58rem, 94dvh);
  max-width: none;
  max-height: none;
  box-sizing: border-box;
  padding: 0;
  overflow: hidden;
  color: var(--fg-color, CanvasText);
  background: var(--comfy-menu-bg, Canvas);
  border: 1px solid var(--border-color, GrayText);
  border-radius: 0.65rem;
  font: inherit;
}
.preview-enhancer-dialog[open] {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
}
.preview-enhancer-dialog::backdrop { background: rgb(0 0 0 / 70%); }
.preview-enhancer-header, .preview-enhancer-status {
  padding: 0.65rem 0.9rem;
}
.preview-enhancer-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem 0.75rem;
}
.preview-enhancer-header h2 {
  margin: 0 auto 0 0;
  font-size: 1rem;
  font-weight: 650;
}
.preview-enhancer-controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.35rem;
}
.preview-enhancer-controls button {
  padding: 0.35rem 0.55rem;
  border: 1px solid var(--border-color, GrayText);
  border-radius: 0.3rem;
  color: var(--input-text, ButtonText);
  background: var(--comfy-input-bg, ButtonFace);
  font: inherit;
  cursor: pointer;
}
.preview-enhancer-controls button[aria-pressed="true"] {
  color: HighlightText;
  background: Highlight;
  border-color: Highlight;
}
.preview-enhancer-controls button[hidden] { display: none; }
.preview-enhancer-dialog :focus-visible {
  outline: 2px solid Highlight;
  outline-offset: -2px;
}
.preview-enhancer-viewport {
  overflow: auto;
  overscroll-behavior: contain;
  background: var(--bg-color, Canvas);
}
.preview-enhancer-viewport[data-view="Fit"] { overflow: hidden; }
.preview-enhancer-stage {
  display: grid;
  place-items: center;
  width: max-content;
  min-width: 100%;
  height: max-content;
  min-height: 100%;
}
.preview-enhancer-stage img {
  display: block;
  max-width: none;
  max-height: none;
}
.preview-enhancer-stage img[hidden] { display: none; }
.preview-enhancer-status {
  margin: 0;
  overflow-wrap: anywhere;
}
`

export function imageCssSize(width, height, viewportWidth, viewportHeight, view, dpr) {
  const scale = view === '1:1'
    ? 1 / dpr
    : Math.min(1, viewportWidth / width, viewportHeight / height)
  return { width: width * scale, height: height * scale }
}

export function openViewer({ files, startIndex, urlFor, initialView, pixelated, fallbackFocus }) {
  let index = startIndex
  let view = initialView === '1:1' ? '1:1' : 'Fit'
  let image
  let imageEvents
  const events = new AbortController()
  const { signal } = events
  const previouslyFocused = document.activeElement

  const style = document.createElement('style')
  style.textContent = VIEWER_STYLES
  const dialog = document.createElement('dialog')
  dialog.className = 'preview-enhancer-dialog'
  dialog.setAttribute('aria-labelledby', 'preview-enhancer-title')
  const header = document.createElement('header')
  header.className = 'preview-enhancer-header'
  const title = document.createElement('h2')
  title.id = 'preview-enhancer-title'
  title.textContent = 'Original image'
  const controls = document.createElement('div')
  controls.className = 'preview-enhancer-controls'
  header.append(title, controls)
  const viewport = document.createElement('div')
  viewport.className = 'preview-enhancer-viewport'
  viewport.tabIndex = 0
  viewport.setAttribute('role', 'region')
  viewport.setAttribute('aria-label', 'Image viewport')
  const stage = document.createElement('div')
  stage.className = 'preview-enhancer-stage'
  viewport.append(stage)
  const status = document.createElement('p')
  status.className = 'preview-enhancer-status'
  status.setAttribute('role', 'status')
  dialog.append(header, viewport, status)

  function addButton(label, action) {
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = label
    button.addEventListener('click', action, { signal })
    controls.append(button)
    return button
  }

  if (files.length > 1) {
    addButton('Previous', () => load((index + files.length - 1) % files.length))
    addButton('Next', () => load((index + 1) % files.length))
  }
  const fitButton = addButton('Fit', () => setView('Fit'))
  const actualButton = addButton('1:1', () => setView('1:1'))
  actualButton.title = 'One image pixel per device pixel'
  const pixelatedButton = addButton('Pixelated', () => {
    pixelated = !pixelated
    updateRendering()
  })
  const retryButton = addButton('Retry', () => {
    viewport.focus()
    load(index)
  })
  retryButton.hidden = true
  const closeButton = addButton('Close', () => dialog.close())
  closeButton.autofocus = true

  function updateRendering() {
    pixelatedButton.setAttribute('aria-pressed', String(pixelated))
    if (image) image.style.imageRendering = pixelated ? 'pixelated' : 'auto'
  }

  function resizeImage() {
    if (!image?.naturalWidth || image.hidden) return
    const size = imageCssSize(
      image.naturalWidth,
      image.naturalHeight,
      viewport.clientWidth,
      viewport.clientHeight,
      view,
      window.devicePixelRatio,
    )
    image.style.width = `${size.width}px`
    image.style.height = `${size.height}px`
  }

  function centerImage() {
    viewport.scrollTo({
      left: (viewport.scrollWidth - viewport.clientWidth) / 2,
      top: (viewport.scrollHeight - viewport.clientHeight) / 2,
      behavior: 'instant',
    })
  }

  function setView(nextView) {
    view = nextView
    viewport.dataset.view = view
    fitButton.setAttribute('aria-pressed', String(view === 'Fit'))
    actualButton.setAttribute('aria-pressed', String(view === '1:1'))
    resizeImage()
    centerImage()
  }

  function discardImage() {
    if (!image) return
    imageEvents.abort()
    image.removeAttribute('src')
    image.remove()
    image = undefined
    imageEvents = undefined
  }

  function load(nextIndex) {
    discardImage()
    retryButton.hidden = true
    index = nextIndex
    const file = files[index]
    const position = files.length > 1 ? `${index + 1} / ${files.length} · ` : ''
    status.textContent = `Loading ${position}${file.filename}…`

    const next = new Image()
    next.alt = file.filename
    next.hidden = true
    next.draggable = false
    image = next
    imageEvents = new AbortController()
    const imageSignal = imageEvents.signal
    updateRendering()
    stage.append(next)
    next.addEventListener('load', () => {
      if (!dialog.open || image !== next) return
      next.hidden = false
      status.textContent = `${position}${file.filename} · ${next.naturalWidth} × ${next.naturalHeight}`
      resizeImage()
      centerImage()
    }, { once: true, signal: imageSignal })
    next.addEventListener('error', () => {
      if (!dialog.open || image !== next) return
      discardImage()
      status.textContent = `Could not load ${position}${file.filename}`
      retryButton.hidden = false
    }, { once: true, signal: imageSignal })
    next.src = urlFor(file)
  }

  function observeDensity() {
    const densityQuery = matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`)
    densityQuery.addEventListener('change', () => {
      observeDensity()
      resizeImage()
    }, { once: true, signal })
  }

  const resizeObserver = new ResizeObserver(resizeImage)
  dialog.addEventListener('keydown', (event) => event.stopPropagation(), { signal })
  dialog.addEventListener('close', () => {
    events.abort()
    resizeObserver.disconnect()
    discardImage()
    dialog.remove()
    style.remove()
    if (document.activeElement === document.body) {
      const target = previouslyFocused?.isConnected && previouslyFocused !== document.body
        ? previouslyFocused
        : fallbackFocus
      target?.focus({ preventScroll: true })
    }
  }, { once: true })

  document.head.append(style)
  document.body.append(dialog)
  dialog.showModal()
  setView(view)
  resizeObserver.observe(viewport)
  observeDensity()
  load(index)
  return dialog
}
