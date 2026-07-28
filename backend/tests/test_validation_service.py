from app.services.validation_service import validate_generated_html

VALID_GAME = """<!DOCTYPE html><html><head><style>body{margin:0}</style></head>
<body><canvas id="c" width="400" height="300"></canvas>
<script>
let score = 0;
function restart() { score = 0; }
function collide(a, b) { return Math.hypot(a.x - b.x, a.y - b.y) < 10; }
function loop() { requestAnimationFrame(loop); }
loop();
</script></body></html>"""


def test_valid_game_passes():
    result = validate_generated_html(VALID_GAME)
    assert result.is_valid
    assert result.violations == []


def test_rejects_eval():
    html = VALID_GAME.replace("function restart", "eval('x'); function restart")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("eval" in v.lower() for v in result.violations)


def test_rejects_fetch():
    html = VALID_GAME.replace("let score", "fetch('/x'); let score")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("fetch" in v.lower() for v in result.violations)


def test_rejects_external_script():
    html = VALID_GAME.replace("<head>", "<head><script src='https://evil.example.com/x.js'></script>")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("external" in v.lower() for v in result.violations)


def test_rejects_local_storage():
    html = VALID_GAME.replace("let score", "localStorage.setItem('x','y'); let score")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("localstorage" in v.lower() for v in result.violations)


def test_rejects_document_cookie():
    html = VALID_GAME.replace("let score", "document.cookie='x=y'; let score")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("cookie" in v.lower() for v in result.violations)


def test_missing_canvas_fails():
    html = VALID_GAME.replace("<canvas", "<div")
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("canvas" in v.lower() for v in result.violations)


def test_missing_collision_detection_fails():
    html = VALID_GAME.replace(
        "function collide(a, b) { return Math.hypot(a.x - b.x, a.y - b.y) < 10; }", ""
    )
    result = validate_generated_html(html)
    assert not result.is_valid
    assert any("collision" in v.lower() for v in result.violations)


def test_empty_response_fails():
    result = validate_generated_html("")
    assert not result.is_valid


def test_strips_markdown_fences_before_checking():
    fenced = "```html\n" + VALID_GAME + "\n```"
    result = validate_generated_html(fenced)
    assert result.is_valid
