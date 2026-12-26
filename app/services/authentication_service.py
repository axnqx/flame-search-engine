"""Authentication detection with benchmark-scoped HTTP and optional browser login."""
from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit
import re
import httpx
from bs4 import BeautifulSoup
from app.exceptions import EngineError
from app.models import Account
from app.security.url_validation import same_host, validate_url

@dataclass
class AuthResult:
    cookie_header: str | None
    warning: dict | None = None


def is_login_shell(url: str, html: str) -> bool:
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True).casefold() if soup.title else ""
    path = urlsplit(url).path.casefold()
    password_inputs = soup.select('input[type="password"]')
    login_forms = [form for form in soup.find_all("form") if form.select('input[type="password"]')]
    if password_inputs and login_forms:
        return True
    auth_route = bool(re.search(r"(^|/)(login|signin|sign-in|authenticate|auth)(/|$)", path))
    title_auth = any(word in title for word in ("sign in", "log in", "login", "authentication required"))
    visible = " ".join(soup.stripped_strings).casefold()
    access_message = any(text in visible for text in ("access denied", "sign in to continue", "log in to continue", "authentication required"))
    main = soup.find(attrs={"role": "main"}) or soup.find("main") or soup.find("article")
    main_text = main.get_text(" ", strip=True) if main else ""
    app_shell = bool(soup.find(id="root") or soup.find(id="app") or soup.find(id="__next")) and len(visible) < 180
    return bool(((auth_route or title_auth) and (not main_text or len(main_text) < 100)) or (access_message and not main_text) or app_shell and (auth_route or title_auth))


class AuthenticationService:
    def __init__(self, transport=None, validator=validate_url):
        self.transport = transport
        self.validator = validator

    def _warning(self, detail: str = "The page returned an authentication shell instead of the requested content.") -> dict:
        return {"code": "login_required", "detail": detail[:300]}

    async def _browser_login(self, page_url: str, account: Account, fetcher) -> str | None:
        """Use Playwright only when HTTP inspection shows a JS-dependent login flow."""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return None
        login_url = self.validator(account.login_url)
        if not same_host(login_url, page_url):
            return None
        browser = None
        try:
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                context = await browser.new_context(service_workers="block", viewport={"width": 1024, "height": 768})
                page = await context.new_page()
                page.set_default_timeout(min(20_000, int(fetcher.timeout * 1000)))
                async def guard(route):
                    try:
                        destination = self.validator(route.request.url)
                        if not same_host(destination, page_url):
                            await route.abort()
                        elif route.request.resource_type in {"image", "media", "font"}:
                            await route.abort()
                        else:
                            await route.continue_()
                    except EngineError:
                        await route.abort()
                await page.route("**/*", guard)
                await page.goto(login_url, wait_until="domcontentloaded", timeout=int(fetcher.timeout * 1000))
                if not same_host(page.url, page_url):
                    return None
                password = page.locator('input[type="password"]').first
                if await password.count() == 0:
                    return None
                user_field = page.locator('input:not([type="hidden"]):not([type="password"]):not([type="submit"])').first
                if await user_field.count():
                    await user_field.fill(account.username)
                await password.fill(account.password)
                submit = page.locator('button[type="submit"], input[type="submit"]').first
                if await submit.count():
                    await submit.click()
                else:
                    await password.press("Enter")
                await page.wait_for_load_state("domcontentloaded")
                if not same_host(page.url, page_url):
                    return None
                await page.goto(page_url, wait_until="domcontentloaded", timeout=int(fetcher.timeout * 1000))
                if not same_host(page.url, page_url) or is_login_shell(page.url, await page.content()):
                    return None
                cookies = await context.cookies([page_url])
                host = (urlsplit(page_url).hostname or "").casefold()
                safe = [f"{item['name']}={item['value']}" for item in cookies if item.get("name") and (item.get("domain", "").lstrip(".").casefold() == host)]
                return "; ".join(safe) or None
        except Exception:
            return None
        finally:
            if browser is not None:
                try:
                    await browser.close()
                except Exception:
                    pass

    async def authorize(self, page_url: str, account: Account | None, initial_html: str, fetcher, initial_status: int = 200) -> AuthResult:
        if initial_status not in {401, 403} and not is_login_shell(page_url, initial_html):
            return AuthResult(None)
        warning = self._warning()
        if account is None:
            return AuthResult(None, warning)
        if not same_host(page_url, account.login_url):
            return AuthResult(None, self._warning("Supplied account was not used because its login host did not match the requested site."))
        if account.cookie.strip():
            try:
                authorized = await fetcher.fetch(page_url, headers={"Cookie": account.cookie.strip()})
                authorized_html = authorized.body.decode("utf-8", errors="replace")
                if authorized.status_code < 400 and not is_login_shell(authorized.url, authorized_html):
                    return AuthResult(account.cookie.strip())
            except EngineError:
                pass
        if not account.username or not account.password:
            return AuthResult(None, warning)
        login_url = self.validator(account.login_url)
        timeout_value = fetcher.timeout_for(page_url) if hasattr(fetcher, "timeout_for") else fetcher.timeout
        timeout = httpx.Timeout(timeout_value, connect=min(10.0, timeout_value))
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, headers={"User-Agent": "FlameSearchEngine/0.1"}, transport=self.transport) as client:
                response = await client.get(login_url)
                if response.is_redirect:
                    destination = self.validator(urljoin(login_url, response.headers.get("location", "")))
                    if not same_host(destination, page_url):
                        return AuthResult(None, warning)
                    response = await client.get(destination)
                soup = BeautifulSoup(response.text, "lxml")
                form = next((item for item in soup.find_all("form") if item.select_one('input[type="password"]')), None)
                if form is None:
                    cookie = await self._browser_login(page_url, account, fetcher)
                    return AuthResult(cookie, None if cookie else warning)
                action = self.validator(urljoin(str(response.url), str(form.get("action") or response.url)))
                if not same_host(action, page_url):
                    return AuthResult(None, warning)
                method = str(form.get("method") or "post").casefold()
                values: dict[str, str] = {}
                username_name = None
                password_name = None
                for field in form.find_all("input"):
                    name = field.get("name")
                    if not name:
                        continue
                    input_type = str(field.get("type") or "text").casefold()
                    if input_type == "password":
                        password_name = str(name)
                    elif input_type in {"hidden", "submit"}:
                        values[str(name)] = str(field.get("value") or "")
                    elif username_name is None:
                        username_name = str(name)
                if not password_name:
                    cookie = await self._browser_login(page_url, account, fetcher)
                    return AuthResult(cookie, None if cookie else warning)
                values[password_name] = account.password
                if username_name:
                    values[username_name] = account.username
                submitted = await (client.get(action, params=values) if method == "get" else client.post(action, data=values))
                if submitted.is_redirect:
                    target = self.validator(urljoin(str(submitted.url), submitted.headers.get("location", "")))
                    if not same_host(target, page_url):
                        return AuthResult(None, warning)
                cookie_header = "; ".join(f"{key}={value}" for key, value in client.cookies.items())
                if cookie_header:
                    authorized = await fetcher.fetch(page_url, headers={"Cookie": cookie_header})
                    html = authorized.body.decode("utf-8", errors="replace")
                    if authorized.status_code < 400 and not is_login_shell(authorized.url, html):
                        return AuthResult(cookie_header)
        except (httpx.HTTPError, EngineError, ValueError):
            pass
        cookie = await self._browser_login(page_url, account, fetcher)
        return AuthResult(cookie, None if cookie else warning)
