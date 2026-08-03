import { createRouter, createWebHistory } from 'vue-router'
import FeedView from './views/FeedView.vue'
import WatchView from './views/WatchView.vue'
import AddView from './views/AddView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'feed', component: FeedView },
    { path: '/watch/:id', name: 'watch', component: WatchView },
    { path: '/add', name: 'add', component: AddView },
  ],
})
