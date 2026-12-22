/* Service Worker：同源 GET 走网络优先，离线回退缓存。
   数据类 JSON / HTML 在线时始终取最新版本，离线时可使用上次成功缓存。 */
var CACHE_NAME = "owlman-static-v1";

var PRECACHE = [
	"./index.htm",
	"./css/style.css",
	"./js/main.js",
	"./vendor/bootstrap/css/bootstrap.min.css",
	"./vendor/bootstrap/js/bootstrap.collapse.min.js",
	"./vendor/fonts/noto-serif-sc-400.woff2",
	"./vendor/fonts/noto-serif-sc-700.woff2",
	"./data/social-links.json",
	"./books.json",
	"./posts.json",
	"./projects.json",
	"./feed.xml",
	"./site.webmanifest",
	"./img/me-128.webp",
	"./img/me-256.webp",
	"./img/favicon-16.png",
	"./img/favicon-32.png",
	"./img/books/10483528.webp",
	"./img/books/11580452.webp",
	"./img/books/21372235.webp",
	"./img/books/25730129.webp",
	"./img/books/25908396.webp",
	"./img/books/26302623.webp",
	"./img/books/26699412.webp",
	"./img/books/26967729.webp",
	"./img/books/27057666.webp",
	"./img/books/34711734.webp",
	"./img/books/35493728.webp",
	"./img/books/35886403.webp",
	"./img/books/36374893.webp",
	"./img/books/37533404.webp",
	"./img/books/38549104.webp"
];

self.addEventListener("install", function (event) {
	event.waitUntil(
		caches
			.open(CACHE_NAME)
			.then(function (cache) {
				return cache.addAll(PRECACHE);
			})
			.then(function () {
				return self.skipWaiting();
			})
	);
});

self.addEventListener("activate", function (event) {
	event.waitUntil(
		caches
			.keys()
			.then(function (keys) {
				return Promise.all(
					keys
						.filter(function (key) {
							return key.indexOf("owlman-static-") === 0 && key !== CACHE_NAME;
						})
						.map(function (key) {
							return caches.delete(key);
						})
				);
			})
			.then(function () {
				return self.clients.claim();
			})
	);
});

self.addEventListener("fetch", function (event) {
	var request = event.request;
	if (request.method !== "GET") {
		return;
	}
	var url = new URL(request.url);
	if (url.origin !== self.location.origin) {
		return;
	}
	// 范围请求直接走网络，避免把 206 局部响应写进缓存
	if (request.headers.has("range")) {
		return;
	}

	event.respondWith(
		fetch(request)
			.then(function (response) {
				if (response && response.ok) {
					var copy = response.clone();
					caches.open(CACHE_NAME).then(function (cache) {
						cache.put(request, copy);
					});
				}
				return response;
			})
			.catch(function () {
				// CSS / JS 带 ?v=版本参数；离线兜底时优先按原 URL 匹配，再回退到不带查询串的预缓存
				var matched = caches.match(request);
				if (url.search) {
					var cleanUrl = new URL(url.href);
					cleanUrl.search = "";
					matched = matched.then(function (cached) {
						return cached || caches.match(cleanUrl.href);
					});
				}
				return matched.then(function (cached) {
					if (cached) {
						return cached;
					}
					if (request.mode === "navigate") {
						return caches.match("./index.htm");
					}
					return Response.error();
				});
			})
	);
});
