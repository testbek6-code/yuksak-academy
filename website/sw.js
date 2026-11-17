// Self-destruct Service Worker: Clear all caches and unregister
self.addEventListener('install', event => {
    console.log('[SW] Installing self-destruct service worker...');
    self.skipWaiting();
});

self.addEventListener('activate', event => {
    console.log('[SW] Activating: Wiping all caches and unregistering...');
    event.waitUntil(
        caches.keys().then(keys => {
            return Promise.all(keys.map(k => {
                console.log('[SW] Deleting cache:', k);
                return caches.delete(k);
            }));
        }).then(() => {
            return self.registration.unregister();
        }).then(() => {
            return self.clients.matchAll();
        }).then(clients => {
            clients.forEach(client => {
                client.navigate(client.url);
            });
        })
    );
});

self.addEventListener('fetch', event => {
    // Never cache, always direct network
    event.respondWith(fetch(event.request));
});
