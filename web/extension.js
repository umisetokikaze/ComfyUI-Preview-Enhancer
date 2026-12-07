import { api } from '../../scripts/api.js'
import { app } from '../../scripts/app.js'
import { createPreviewExtension } from './preview.js'

app.registerExtension(createPreviewExtension(app, api))
