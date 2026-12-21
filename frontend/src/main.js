import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './app/styles/tokens.css'
import './app/styles/base.css'
import App from './App.vue'

createApp(App).use(createPinia()).use(ElementPlus).mount('#app')
