import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './style.css'
import './styles/tokens.css'
import './styles/layout.css'
import './glass.css'
import './glass-overlays.css'
import App from './App.vue'

createApp(App).use(createPinia()).use(ElementPlus).mount('#app')
