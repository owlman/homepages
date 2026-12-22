(function () {
	"use strict";

	var html = document.documentElement;
	var STORAGE_KEY = "owlman-theme";

	function readStoredTheme() {
		try {
			return localStorage.getItem(STORAGE_KEY);
		} catch (e) {
			/* 隐私模式 / 禁用存储时读取会抛异常，降级为跟随系统 */
			return null;
		}
	}

	function storeTheme(theme) {
		try {
			localStorage.setItem(STORAGE_KEY, theme);
		} catch (e) {
			/* 写入失败不影响本次切换 */
		}
	}

	function systemTheme() {
		return window.matchMedia &&
			window.matchMedia("(prefers-color-scheme: light)").matches
			? "light"
			: "dark";
	}

	function getPreferredTheme() {
		var stored = readStoredTheme();
		if (stored === "light" || stored === "dark") {
			return stored;
		}
		// 未手动切换过时，跟随系统深浅色偏好
		return systemTheme();
	}

	function applyTheme(theme) {
		html.setAttribute("data-bs-theme", theme);
		var toggle = document.getElementById("themeToggle");
		if (toggle) {
			var label = theme === "dark" ? "切换到浅色模式" : "切换到深色模式";
			toggle.setAttribute("aria-label", label);
			toggle.setAttribute("title", label);
		}
		var meta = document.querySelector('meta[name="theme-color"]');
		if (meta) {
			meta.setAttribute("content", theme === "dark" ? "#15171a" : "#2c3e50");
		}
	}

	applyTheme(getPreferredTheme());

	// 标记 JS 可用：滚动入场动画仅在此时隐藏初始内容（与 head 内联脚本双保险）
	html.classList.add("js");

	document.addEventListener("DOMContentLoaded", function () {
		var toggle = document.getElementById("themeToggle");
		if (toggle) {
			toggle.addEventListener("click", function () {
				var next =
					html.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
				applyTheme(next);
				storeTheme(next);
			});
		}

		// 用户未手动切换时，系统深浅色偏好变化要实时跟随
		if (window.matchMedia) {
			var media = window.matchMedia("(prefers-color-scheme: light)");
			var onChange = function () {
				if (!readStoredTheme()) {
					applyTheme(systemTheme());
				}
			};
			if (media.addEventListener) {
				media.addEventListener("change", onChange);
			} else if (media.addListener) {
				media.addListener(onChange);
			}
		}

		var year = document.getElementById("year");
		if (year) {
			year.textContent = new Date().getFullYear();
		}

		loadBooks();
		loadPosts();
		loadProjects();
		renderSocial();
		initReveal();
		initBackToTop();
		initReadingProgress();
		initTabs();
		initNavScrollspy();
		initEmailCopy();
		registerServiceWorker();

		// 预渲染的静态文章先套用移动端折叠，数据刷新后再应用一次
		var staticPostsGrid = document.getElementById("posts-grid");
		if (staticPostsGrid) {
			var staticCount = staticPostsGrid.querySelectorAll(".post-card").length;
			if (staticCount > 0) {
				initPostsCollapse(staticPostsGrid, staticCount);
			}
		}

		// 告诉 head 内联脚本：主脚本已成功启动，可以使用 .js .reveal 初始隐藏
		window.__owlmanBooted = true;
	});

	function escapeHtml(s) {
		return String(s).replace(/[&<>"']/g, function (c) {
			return {
				"&": "&amp;",
				"<": "&lt;",
				">": "&gt;",
				'"': "&quot;",
				"'": "&#39;",
			}[c];
		});
	}

	// 把「系列名：主题」拆成 { series, main }，列表里系列名单独用 chip 呈现
	function splitPostTitle(title) {
		var raw = String(title || "").trim();
		var idx = -1;
		for (var i = 0; i < raw.length; i++) {
			if (raw.charAt(i) === "：" || raw.charAt(i) === ":") {
				idx = i;
				break;
			}
		}
		// 冒号来得太早或太晚都不像「系列名」，避免误拆普通标题
		if (idx < 2 || idx > 14) {
			return { series: "", main: raw };
		}
		var series = raw.slice(0, idx).trim();
		var main = raw.slice(idx + 1).trim();
		if (!series || !main) {
			return { series: "", main: raw };
		}
		return { series: series, main: main };
	}

	function renderHeroLatest(posts) {
		var box = document.getElementById("hero-latest");
		if (!box) {
			return;
		}
		if (!posts || posts.length === 0) {
			box.innerHTML = "";
			return;
		}
		var p = posts[0];
		var parts = splitPostTitle(p.title);
		var date = p.date || "";
		box.innerHTML =
			'<span class="hero-latest-label">最近更新</span>' +
			'<a class="hero-latest-link" target="_blank" rel="noopener noreferrer" href="' +
			escapeHtml(p.url) +
			'">' +
			escapeHtml(parts.main) +
			"</a>" +
			(date
				? '<time class="hero-latest-date" datetime="' +
				  escapeHtml(date) +
				  '">' +
				  escapeHtml(date) +
				  "</time>"
				: "");
	}

	function renderGrid(el, list) {
		el.innerHTML = list
			.map(function (b) {
				var t = escapeHtml(b.title);
				var yearBadge = b.year ? '<span class="book-year">' + b.year + "</span>" : "";
				return (
					'<div class="col">' +
					'<a class="book-thumb" target="_blank" rel="noopener noreferrer" href="' +
					escapeHtml(b.url) +
					'" title="' +
					t +
					'">' +
					'<span class="book-thumb-wrap">' +
					'<img src="' +
					escapeHtml(b.cover) +
					'" alt="《' +
					t +
					'》封面" width="' +
					b.w +
					'" height="' +
					b.h +
					'" loading="lazy" />' +
					yearBadge +
					"</span>" +
					'<span class="book-thumb-title">' +
					t +
					"</span>" +
					"</a>" +
					"</div>"
				);
			})
			.join("");
	}

	function loadBooks() {
		var origGrid = document.getElementById("tab-original-grid");
		var transGrid = document.getElementById("tab-translation-grid");
		if (!origGrid || !transGrid) {
			return;
		}
		fetch("books.json")
			.then(function (r) {
				return r.json();
			})
			.then(function (books) {
				var orig = books.filter(function (b) {
					return b.type === "original";
				});
				var trans = books.filter(function (b) {
					return b.type === "translation";
				});
				renderGrid(origGrid, orig);
				renderGrid(transGrid, trans);
				var ob = document.getElementById("count-original");
				var tb = document.getElementById("count-translation");
				if (ob) ob.textContent = orig.length;
				if (tb) tb.textContent = trans.length;
				updateJsonLd(books);
			})
			.catch(function (err) {
				console.error("加载 books.json 失败:", err);
				// 页面里有预渲染内容时保留它，不让一次网络失败清空作品墙
				if (origGrid.querySelector(".book-thumb")) {
					return;
				}
				// 骨架屏必须替换掉，否则失败时用户会一直看到占位块
				var msg =
					'<div class="col-12"><p class="text-center mb-0">作品列表加载失败，请刷新页面重试。</p></div>';
				origGrid.innerHTML = msg;
				transGrid.innerHTML = msg;
			});
	}

	function updateJsonLd(books) {
		var script = document.querySelector('script[type="application/ld+json"]');
		if (!script) return;
		try {
			var data = JSON.parse(script.textContent);
			var graph = data["@graph"];
			if (!Array.isArray(graph)) return;
			var nonBook = graph.filter(function (item) {
				return item["@type"] !== "Book";
			});
			var bookEntries = books.map(function (b) {
				var entry = {
					"@type": "Book",
					"name": b.title,
					"url": b.url,
					"inLanguage": "zh-CN"
				};
				if (b.type === "original") {
					entry.author = { "@id": "https://owlman.cn/#owlman" };
				} else {
					entry.translator = { "@id": "https://owlman.cn/#owlman" };
				}
				return entry;
			});
			data["@graph"] = nonBook.concat(bookEntries);
			script.textContent = JSON.stringify(data);
		} catch (e) {
			/* 静默降级——HTML 中的静态 JSON-LD 作为后备 */
		}
	}

	// 移动端文章列表只展示前 5 篇，按钮展开剩余部分
	function initPostsCollapse(grid, total) {
		var wrap = document.querySelector(".posts-more-wrap");
		var btn = document.getElementById("postsMore");
		if (!wrap || !btn) {
			return;
		}
		if (total <= 5) {
			wrap.classList.remove("is-ready");
			grid.classList.remove("posts-collapsed");
			return;
		}
		var mq = window.matchMedia("(max-width: 767.98px)");
		wrap.classList.add("is-ready");
		// 按钮文案带出剩余篇数，比「更多」明确
		btn.textContent = "展开其余 " + (total - 5) + " 篇";
		btn.setAttribute("aria-expanded", "false");
		if (mq.matches) {
			grid.classList.add("posts-collapsed");
		}
		// 静态预渲染与 fetch 刷新会各调用一次，事件只绑定一次
		if (!btn.dataset.bound) {
			btn.dataset.bound = "1";
			btn.addEventListener("click", function () {
				grid.classList.remove("posts-collapsed");
				wrap.classList.remove("is-ready");
				btn.setAttribute("aria-expanded", "true");
			});
			var onChange = function () {
				if (!mq.matches) {
					grid.classList.remove("posts-collapsed");
					wrap.classList.remove("is-ready");
				}
			};
			if (mq.addEventListener) {
				mq.addEventListener("change", onChange);
			} else if (mq.addListener) {
				mq.addListener(onChange);
			}
		}
	}

	function loadPosts() {
		var grid = document.getElementById("posts-grid");
		if (!grid) {
			return;
		}
		fetch("posts.json")
			.then(function (r) {
				return r.json();
			})
			.then(function (posts) {
				renderHeroLatest(posts);
				grid.innerHTML = posts
					.map(function (p) {
						var parts = splitPostTitle(p.title);
						var t = escapeHtml(parts.main);
						var series = parts.series
							? '<span class="post-card-series">' + escapeHtml(parts.series) + "</span>"
							: "";
						var d = p.date || "";
						var s = p.summary
							? '<p class="post-card-summary">' + escapeHtml(p.summary) + "</p>"
							: "";
						return (
							'<div class="col">' +
							'<a class="post-card" target="_blank" rel="noopener noreferrer" href="' +
							escapeHtml(p.url) +
							'">' +
							series +
							'<h3 class="post-card-title">' +
							t +
							"</h3>" +
							(d ? '<span class="post-card-date">' + d + "</span>" : "") +
							s +
							'<span class="post-card-more">阅读全文 →</span>' +
							"</a>" +
							"</div>"
						);
					})
					.join("");
				initPostsCollapse(grid, posts.length);
			})
			.catch(function (err) {
				console.error("加载 posts.json 失败:", err);
				if (grid.querySelector(".post-card")) {
					return;
				}
				// 骨架屏必须替换掉，并给出与 <noscript> 一致的降级入口
				grid.innerHTML =
					'<div class="col"><p class="text-center mb-0">' +
					"文章列表加载失败。你也可以直接访问 " +
					'<a href="https://www.cnblogs.com/owlman" target="_blank" rel="noopener noreferrer">博客园</a>' +
					' 或订阅 <a href="/feed.xml">RSS</a>。' +
					"</p></div>";
			});
	}

	function renderSocial() {
		// 社交入口唯一化：图标条只保留在首屏 Hero，侧栅与联系区用文字链接
		var containers = [document.getElementById("hero-social")].filter(Boolean);
		if (containers.length === 0) {
			return;
		}
		fetch("data/social-links.json")
			.then(function (r) {
				return r.json();
			})
			.then(function (links) {
				var html = links
					.map(function (l) {
						var attrs =
							'aria-label="' +
							escapeHtml(l.label) +
							'" title="' +
							escapeHtml(l.label) +
							'"';
						if (l.external) {
							attrs += ' target="_blank" rel="noopener noreferrer"';
						}
						return (
							'<li><a href="' +
							escapeHtml(l.href) +
							'" ' +
							attrs +
							">" +
							'<svg class="brand-icon" aria-hidden="true"><use href="#' +
							escapeHtml(l.id) +
							'" /></svg>' +
							"</a></li>"
						);
					})
					.join("");
				containers.forEach(function (el) {
					el.innerHTML = html;
				});
			})
			.catch(function (err) {
				console.error("加载 social-links.json 失败:", err);
			});
	}

	function loadProjects() {
		var grid = document.getElementById("projects-grid");
		if (!grid) {
			return;
		}
		fetch("projects.json")
			.then(function (r) {
				if (!r.ok) {
					throw new Error("HTTP " + r.status);
				}
				return r.json();
			})
			.then(function (projects) {
				grid.innerHTML = projects
					.map(function (p) {
						var stars = Number(p.stars) || 0;
						var category = p.category
							? '<span class="project-card-chip">' +
							  escapeHtml(p.category) +
							  "</span>"
							: "";
						var languageText = p.language_label || p.language;
						var language = languageText
							? '<span class="project-card-lang">' +
							  escapeHtml(languageText) +
							  "</span>"
							: "";
						var starsHtml = stars
							? '<span class="project-card-stars" aria-label="' +
							  stars +
							  ' 个 Star">★ ' +
							  stars +
							  "</span>"
							: "";
						var date = p.date || "";
						var dateHtml = date
							? '<time class="project-card-date" datetime="' +
							  escapeHtml(date) +
							  '">' +
							  escapeHtml(date) +
							  "</time>"
							: "";
						return (
							'<div class="col">' +
							'<a class="project-card" target="_blank" rel="noopener noreferrer" href="' +
							escapeHtml(p.url) +
							'">' +
							category +
							'<span class="project-card-head"><svg class="brand-icon" aria-hidden="true">' +
							'<use href="#i-github" /></svg>' +
							'<span class="project-card-name">' +
							escapeHtml(p.name) +
							"</span></span>" +
							'<p class="project-card-desc">' +
							escapeHtml(p.description_zh || p.description || "暂无描述") +
							"</p>" +
							'<div class="project-card-meta">' +
							language +
							starsHtml +
							dateHtml +
							"</div>" +
							'<span class="project-card-more">查看仓库 →</span>' +
							"</a></div>"
						);
					})
					.join("");
			})
			.catch(function (err) {
				console.error("加载 projects.json 失败:", err);
				if (grid.querySelector(".project-card")) {
					return;
				}
				grid.innerHTML =
					'<div class="col"><p class="text-center mb-0">' +
					"项目列表加载失败。你也可以直接访问 " +
					'<a href="https://github.com/owlman" target="_blank" rel="noopener noreferrer">GitHub</a>。' +
					"</p></div>";
			});
	}

	function initReveal() {
		var els = document.querySelectorAll(".reveal");
		if (!("IntersectionObserver" in window) || els.length === 0) {
			els.forEach(function (el) {
				el.classList.add("is-visible");
			});
			return;
		}
		var io = new IntersectionObserver(
			function (entries, obs) {
				entries.forEach(function (entry) {
					if (entry.isIntersecting) {
						entry.target.classList.add("is-visible");
						obs.unobserve(entry.target);
					}
				});
			},
			// threshold 0 + 底部收一点：长 section 也能在进入视口时触发
			{ threshold: 0, rootMargin: "0px 0px -8% 0px" }
		);
		els.forEach(function (el) {
			io.observe(el);
		});
		// 自动化截图 / 巡检场景不会滚动，1.5s 后展开全部内容；
		// 普通浏览器不做定时全量展开，避免 1.5s 之后滚动渐入失效
		if (navigator.webdriver) {
			setTimeout(function () {
				els.forEach(function (el) {
					el.classList.add("is-visible");
				});
				io.disconnect();
			}, 1500);
		}
	}

	function initBackToTop() {
		var btn = document.getElementById("backToTop");
		if (!btn) {
			return;
		}
		var footer = document.querySelector(".footer");
		var ticking = false;
		function update() {
			ticking = false;
			var show = window.scrollY > 400;
			// 页脚进入视口后收起，避免固定按钮遮挡页脚链接/内容
			if (footer) {
				var footerTop = footer.getBoundingClientRect().top;
				if (footerTop < window.innerHeight - 24) {
					show = false;
				}
			}
			btn.classList.toggle("show", show);
		}
		window.addEventListener(
			"scroll",
			function () {
				if (!ticking) {
					ticking = true;
					window.requestAnimationFrame(update);
				}
			},
			{ passive: true }
		);
		window.addEventListener("resize", update);
		btn.addEventListener("click", function () {
			window.scrollTo({ top: 0, behavior: "smooth" });
		});
		update();
	}

	function registerServiceWorker() {
		if (!("serviceWorker" in navigator) || !/^https?:$/.test(location.protocol)) {
			return;
		}
		window.addEventListener("load", function () {
			navigator.serviceWorker.register("sw.js").catch(function (err) {
				console.warn("Service Worker 注册失败:", err);
			});
		});
	}

	function copyText(text) {
		if (navigator.clipboard && window.isSecureContext) {
			return navigator.clipboard.writeText(text);
		}
		return new Promise(function (resolve, reject) {
			var ta = document.createElement("textarea");
			ta.value = text;
			ta.setAttribute("readonly", "");
			ta.style.position = "fixed";
			ta.style.opacity = "0";
			document.body.appendChild(ta);
			ta.select();
			try {
				if (document.execCommand("copy")) {
					resolve();
				} else {
					reject(new Error("copy failed"));
				}
			} catch (e) {
				reject(e);
			} finally {
				ta.remove();
			}
		});
	}

	function initEmailCopy() {
		var buttons = document.querySelectorAll(".contact-copy[data-copy]");
		if (buttons.length === 0) {
			return;
		}
		var status = document.getElementById("copyStatus");
		buttons.forEach(function (btn) {
			// 默认 hidden，确认 JS 可用后再显示，避免无脚本时留下无效按钮
			btn.hidden = false;
			btn.addEventListener("click", function () {
				var text = btn.getAttribute("data-copy") || "";
				copyText(text)
					.then(function () {
						btn.classList.add("is-copied");
						btn.setAttribute("aria-label", "已复制邮箱 " + text);
						if (status) {
							status.textContent = "已复制邮箱：" + text;
						}
						window.clearTimeout(btn._copyTimer);
						btn._copyTimer = window.setTimeout(function () {
							btn.classList.remove("is-copied");
							btn.setAttribute("aria-label", "复制邮箱 " + text);
						}, 1800);
					})
					.catch(function () {
						if (status) {
							status.textContent = "复制失败，请手动选择邮箱地址";
						}
					});
			});
		});
	}

	function initReadingProgress() {
		var bar = document.getElementById("readingProgress");
		if (!bar) {
			return;
		}
		window.addEventListener("scroll", function () {
			var scrollTop = window.scrollY;
			var docHeight = document.documentElement.scrollHeight - window.innerHeight;
			if (docHeight > 0) {
				bar.style.width = (scrollTop / docHeight) * 100 + "%";
			}
		});
	}

	function initNavScrollspy() {
		var links = document.querySelectorAll('.navbar-nav a.nav-link[href^="#"]');
		if (links.length < 2) {
			return;
		}
		var sections = [];
		links.forEach(function (a) {
			var id = a.getAttribute("href").slice(1);
			var sec = document.getElementById(id);
			if (sec) {
				sections.push({ link: a, section: sec });
			}
		});
		if (sections.length === 0) {
			return;
		}

		var ticking = false;
		function update() {
			ticking = false;
			var offset = 90; // sticky 导航高度 + 余量
			var current = -1;
			sections.forEach(function (pair, i) {
				if (pair.section.getBoundingClientRect().top <= offset) {
					current = i;
				}
			});
			// 滚动到页底时强制高亮最后一项（最后一个 section 可能不够高）
			var doc = document.documentElement;
			if (window.innerHeight + window.scrollY >= doc.scrollHeight - 2) {
				current = sections.length - 1;
			}
			sections.forEach(function (pair, i) {
				var active = i === current;
				pair.link.classList.toggle("active", active);
				if (active) {
					pair.link.setAttribute("aria-current", "location");
				} else {
					pair.link.removeAttribute("aria-current");
				}
			});
		}

		function requestUpdate() {
			if (!ticking) {
				ticking = true;
				window.requestAnimationFrame(update);
			}
		}

		window.addEventListener("scroll", requestUpdate, { passive: true });
		window.addEventListener("resize", requestUpdate);
		update();
	}

	function initTabs() {
		var tabBar = document.getElementById("worksTab");
		if (!tabBar) {
			return;
		}
		var buttons = tabBar.querySelectorAll("[data-tab-target]");
		if (buttons.length === 0) {
			return;
		}

		function hashFor(target) {
			var slug = target.replace(/^#tab-/, "").replace(/-tab$/, "");
			return "#works-" + slug;
		}

		function activate(target, updateHash) {
			buttons.forEach(function (btn) {
				var isActive = btn.dataset.tabTarget === target;
				btn.classList.toggle("active", isActive);
				btn.setAttribute("aria-selected", isActive ? "true" : "false");
				// 仅当前 tab 留在 Tab 键顺序中，左右方向键切换
				btn.tabIndex = isActive ? 0 : -1;
				var panel = document.querySelector(btn.dataset.tabTarget);
				if (panel) {
					panel.classList.toggle("show", isActive);
					panel.classList.toggle("active", isActive);
				}
			});
			if (updateHash && history.replaceState) {
				history.replaceState(null, "", hashFor(target));
			}
		}

		buttons.forEach(function (btn) {
			btn.addEventListener("click", function () {
				activate(btn.dataset.tabTarget, true);
			});
		});

		tabBar.addEventListener("keydown", function (e) {
			var current = -1;
			buttons.forEach(function (btn, i) {
				if (btn === document.activeElement) {
					current = i;
				}
			});
			if (current === -1) {
				return;
			}
			var next = -1;
			if (e.key === "ArrowRight") {
				next = (current + 1) % buttons.length;
			} else if (e.key === "ArrowLeft") {
				next = (current - 1 + buttons.length) % buttons.length;
			} else if (e.key === "Home") {
				next = 0;
			} else if (e.key === "End") {
				next = buttons.length - 1;
			}
			if (next === -1) {
				return;
			}
			e.preventDefault();
			var targetBtn = buttons[next];
			activate(targetBtn.dataset.tabTarget, true);
			targetBtn.focus();
		});

		window.addEventListener("hashchange", function () {
			if (location.hash === "#works-translation") {
				activate("#tab-translation", false);
			} else if (location.hash === "#works-original") {
				activate("#tab-original", false);
			}
		});

		if (location.hash === "#works-translation") {
			activate("#tab-translation", false);
		} else {
			activate("#tab-original", false);
		}
	}

})();
