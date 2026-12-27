from app.services.authentication_service import is_login_shell


def test_login_detection_requires_multiple_signals():
    assert is_login_shell("https://site.example/login", "<title>Sign in</title><form><input type='password'></form>")
    assert not is_login_shell("https://site.example/posts/login-experience", "<main><h1>Login form discussion</h1><p>People discuss login form UX at length.</p></main>")
    assert not is_login_shell("https://site.example/empty", "<html><body></body></html>")


def test_access_denied_without_content_is_auth_shell():
    assert is_login_shell("https://site.example/forum", "<title>Access denied</title><p>Sign in to continue.</p>")


def test_login_detection_recovers_from_malformed_namespace_markup(monkeypatch):
    html = "<html xmlns:broken><title>Sign in</title><form><input type='password'></form>"
    from app.utils import html_parsing
    original = html_parsing.BeautifulSoup

    def fail_lxml(markup, parser):
        if parser == "lxml":
            raise ValueError("malformed namespace")
        return original(markup, parser)

    monkeypatch.setattr(html_parsing, "BeautifulSoup", fail_lxml)
    assert is_login_shell("https://site.example/forum", html)


def test_actual_namespace_markup_is_parsed_with_installed_lxml():
    from app.utils.html_parsing import parse_html

    html = "<html xmlns:broken><title>Sign in</title><form><input type='password'></form>"
    soup = parse_html(html)
    assert soup.title.get_text(strip=True) == "Sign in"
    assert soup.select_one('input[type="password"]') is not None
