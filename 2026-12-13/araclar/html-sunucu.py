#!/usr/bin/env python3
"""Her GET isteğine 200 koduyla HTML sayfa döner (ağ giriş sayfası benzetimi).

Kullanım: html-sunucu.py <port> <istek-günlüğü>
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys

PAGE = ("<!DOCTYPE html><html><head><title>Ag girisi</title></head>"
        "<body><h1>Internete baglanmak icin oturum acin</h1></body></html>").encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with open(sys.argv[2], "a") as log:
            log.write(self.path + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
