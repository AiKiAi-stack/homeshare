import { createRouter, createWebHistory } from 'vue-router'

// 路由级懒加载：首屏只加载 feed，watch/add 按需分包
export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'feed', component: () => import('./views/FeedView.vue') },
    { path: '/watch/:id', name: 'watch', component: () => import('./views/WatchView.vue') },
    { path: '/add', name: 'add', component: () => import('./views/AddView.vue') },
    { path: '/status', name: 'status', component: () => import('./views/StatusView.vue') },
  ],
})
