from playwright.sync_api import BrowserContext

AD_PATTERNS = [
    "**/*googlesyndication.com/**",
    "**/*googleadservices.com/**",
    "**/*google-analytics.com/**",
    "**/pagead/js/adsbygoogle.js*",
    "**/show_ads_impl*.js*",
    "**/*pagead2.googlesyndication*",
    "**/*tpc.googlesyndication*",
]

AD_INIT_SCRIPT = """
    // Заглушка для об'єкта Google Ads, щоб скрипти сайту не викликали помилок
    Object.defineProperty(window, 'adsbygoogle', {
        get: () => [],
        set: () => {}
    });

    // Видалення хешу #google_vignette з URL
    if (window.location.hash.includes('google_vignette')) {
        history.replaceState("", document.title, window.location.pathname + window.location.search);
    }

    // Приховування рекламних контейнерів
    document.addEventListener('DOMContentLoaded', () => {
        const style = document.createElement('style');
        style.innerHTML = `
            #google_vignette,
            .google-vignette-test,
            ins.adsbygoogle,
            iframe[src*="google"],
            div[id*="google_ads_iframe"] {
                display: none !important;
                visibility: hidden !important;
                pointer-events: none !important;
            }
            body {
                overflow: auto !important;
            }
        `;
        document.head.appendChild(style);
    });
"""


def block_ads(context: BrowserContext) -> None:
    """Блокує рекламу на рівні контексту (діє на всі сторінки цього контексту)."""
    for pattern in AD_PATTERNS:
        context.route(pattern, lambda route: route.abort())
    context.add_init_script(AD_INIT_SCRIPT)