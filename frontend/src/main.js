import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import { applyPreferences } from './preferences'

const stopPreferences = applyPreferences()
const app = createApp(App)
app.onUnmount(stopPreferences)
app.mount('#app')
if (import.meta.hot) import.meta.hot.dispose(stopPreferences)
