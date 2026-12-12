#!/usr/bin/env python3
"""Yazılım Merkezi'ni gerçek GTK döngüsünde açar; sunucu JSON yerine HTML
döndüğünde hangi ekranda kaldığını ölçer.

Uygulamanın kodu, ağ istemcisi ve paket listesi değiştirilmez. Sunucu adresi
uygulamanın kendi ayar dosyasından (/etc/pardus/pardus-software.conf) gelir;
deney o dosyayı yerel html-sunucu.py adresine çevirerek kurulur.

Kullanım: software-html-yanit.py <src-dizini> <sonuç-öneki> [bekleme-sn]
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib

SRC, PREFIX = os.path.abspath(sys.argv[1]), Path(sys.argv[2]).resolve()
WAIT = float(sys.argv[3]) if len(sys.argv) > 3 else 45
NAVIGATE = len(sys.argv) > 4 and sys.argv[4] == "installed"
START = time.monotonic()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labwatch  # noqa: E402
# Denenen uygulamanın kendi geri çağrı hatası bu deneyde gözlemdir; kaydet, çıkma.
labwatch.start(interval=5, fatal=False)
errors = labwatch.errors
labwatch.phase("pencere-acilisi", 45)
for needed in ("Main.py", "../ui/MainWindow.glade", "../css/base.css", "../css/adwaita.css"):
    if not os.path.exists(os.path.join(SRC, needed)):
        labwatch.die("ön denetim: %s yok (%s)" % (needed, SRC), 73)
report = {"src": SRC, "steps": [],
          "conf": Path("/etc/pardus/pardus-software.conf").read_text().strip(),
          "package": subprocess.run(["dpkg-query", "-W", "-f=${Version}", "pardus-software"],
                                    capture_output=True, text=True).stdout}
phase, since, left_splash = "watch", None, None


def shot(window, suffix):
    root = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(root, 0, 0, root.get_width(), root.get_height()).savev(
        str(PREFIX) + "-" + suffix + ".png", "png", [], [])


def state(window):
    button = getattr(window, "offline_installed_button", None)
    return {"seconds": round(time.monotonic() - START, 1),
            "mainstack": window.mainstack.get_visible_child_name(),
            "homestack": window.homestack.get_visible_child_name(),
            "right_stack": window.ui_right_stack.get_visible_child_name(),
            "connection": window.Server.connection,
            "installed_button": None if button is None else {
                "mapped": button.get_mapped(), "sensitive": button.get_sensitive()},
            "installed_rows": len(window.ui_installedapps_flowbox.get_children()),
            "installed_rows_mapped": sum(1 for c in window.ui_installedapps_flowbox.get_children()
                                         if c.get_mapped() and c.get_child_visible()),
            "installed_list_height": window.ui_installedapps_flowbox.get_allocated_height(),
            "installed_scroll": (lambda adj: {"upper": round(adj.get_upper()), "page": round(adj.get_page_size())})(
                window.ui_installedapps_scrolledwindow.get_vadjustment()),
            "callback_errors": list(errors)}


def chain(window):
    """Listeden pencereye kadar her kabın yüksekliği ve dikey genişleme durumu."""
    from gi.repository import Gtk
    rows, w = [], window.ui_installedapps_scrolledwindow
    while w is not None:
        siblings = []
        if isinstance(w, Gtk.Box):
            siblings = ["%s:%s%s" % (Gtk.Buildable.get_name(c) or type(c).__name__,
                                     "görünür" if c.get_visible() else "gizli",
                                     ",vexpand" if c.get_vexpand() else "")
                        for c in w.get_children()]
        rows.append({"ad": Gtk.Buildable.get_name(w) or "", "tür": type(w).__name__,
                     "yükseklik": w.get_allocated_height(), "vexpand": w.get_vexpand(),
                     "vexpand_set": w.get_vexpand_set(),
                     "hesaplanan": w.compute_expand(Gtk.Orientation.VERTICAL),
                     "valign": w.get_valign().value_nick, "çocuklar": siblings})
        w = w.get_parent()
    return rows


def finish(app):
    Path(str(PREFIX) + ".json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=1), flush=True)
    app.quit()
    return False


def tick():
    global phase, since, left_splash
    app = getattr(sys.modules.get("Main"), "app", None)
    window = getattr(app, "window", None)
    if window is None or not hasattr(window, "homestack"):
        if errors:
            labwatch.die("uygulama penceresi kurulamadı")
        return True
    if phase == "watch" and labwatch._state["phase"] == "pencere-acilisi":
        labwatch.phase("sunucu-yaniti-bekleniyor", WAIT + 30)
    now = time.monotonic() - START
    try:
        if phase == "watch":
            if left_splash is None and window.mainstack.get_visible_child_name() != "splash":
                left_splash = round(now, 1)
            if now < WAIT:
                return True
            report["left_splash_after"] = left_splash
            report["steps"].append({"step": "bekleme-sonu", **state(window)})
            shot(window, "bekleme-sonu")
            button = getattr(window, "offline_installed_button", None)
            if NAVIGATE and window.Server.connection:
                # Kontrol: çevrimiçi akışta aynı sayfaya uygulamanın kendi gezinme işleviyle git.
                window.ui_right_stack_navigate_to("installed")
            elif button is None or not button.get_mapped() or not button.get_sensitive():
                return finish(app)
            else:
                button.grab_focus()
                button.clicked()
            phase, since = "clicked", time.monotonic()
            labwatch.phase("tiklama-sonrasi", 30)
            return True
        if time.monotonic() - since < 4:
            return True
        if phase == "clicked":
            report["steps"].append({"step": "kurulu-uygulamalar", **state(window)})
            shot(window, "kurulu-uygulamalar")
            phase = "settled"
            return True
        if time.monotonic() - since < 15:
            return True
        report["steps"].append({"step": "kurulu-uygulamalar-15sn", **state(window)})
        report["chain"] = chain(window)
        shot(window, "kurulu-uygulamalar-15sn")
    except Exception:
        report["error"] = traceback.format_exc()
    return finish(app)


os.chdir(SRC)
sys.path.insert(0, SRC)
sys.argv = [SRC + "/Main.py"]
GLib.timeout_add(250, tick)
import Main  # noqa: E402 -- uygulamanın kendi Gtk.Application.run çağrısı
