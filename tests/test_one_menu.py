"""The family menu on the bench page is apex's list, exactly as tools/family_menu.py writes it (2026-12-26)."""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_family_menu_is_the_sites_list():
    r = subprocess.run([sys.executable, "tools/family_menu.py", "check", "--menu", "puzzle/family-menu.json",
                        "--host", "tlon.resolveresearcher.com", "puzzle/static/index.html"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and "all 1 pages" in r.stdout, f"FAMILY-MENU-DRIFT: {r.stdout}{r.stderr}"


def test_the_old_bar_is_gone():
    page = (ROOT / "puzzle/static/index.html").read_text(encoding="utf-8")
    assert "assets/bar.css" not in page and "assets/bar.js" not in page and "rr-logo.png\" alt" not in page
    assert "aihome" not in page and "fbb.resolveresearcher.com" not in page, "STALE-MENU"
