// Shows notifications on the phone. It keeps no pages and no project data.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()))
self.addEventListener('push', e => {
    let d = {}
    try {
        d = e.data.json()
    } catch {}
    e.waitUntil(self.registration.showNotification(String(d.title || 'Studio Desk'), {
        body: String(d.text || ''),
        icon: '/desk-icon/192.png',
        badge: '/desk-icon/192.png',
        data: {
            path: String(d.path || '/')
        }
    }))
})
self.addEventListener('notificationclick', e => {
    e.notification.close()
    // Only pages of this Studio Desk.
    const url = new URL(e.notification.data?.path || '/', self.location.origin)
    if (url.origin !== self.location.origin) return
    e.waitUntil(self.clients.matchAll({
        type: 'window'
    }).then(all => all[0] ? all[0].navigate(url.href).then(c => (c || all[0]).focus()) : self.clients.openWindow(url.href)))
})
