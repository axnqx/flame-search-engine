from app.services.authentication_service import is_login_shell


def test_login_detection_requires_multiple_signals():
    assert is_login_shell("https://site.example/login", "<title>Sign in</title><form><input type='password'></form>")
    assert not is_login_shell("https://site.example/posts/login-experience", "<main><h1>Login form discussion</h1><p>People discuss login form UX at length.</p></main>")
    assert not is_login_shell("https://site.example/empty", "<html><body></body></html>")


def test_access_denied_without_content_is_auth_shell():
    assert is_login_shell("https://site.example/forum", "<title>Access denied</title><p>Sign in to continue.</p>")
