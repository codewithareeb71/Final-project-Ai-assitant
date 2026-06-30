from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus

from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QFrame,
    QSplitter, QTabWidget, QMessageBox,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
DATA_DIR = BASE_DIR / "data"
FAVORITES_FILE = DATA_DIR / "map_favorites.json"
RECENTS_FILE = DATA_DIR / "map_recents.json"


class C:
    BG = "#00060a"; PANEL = "#010d14"; PANEL2 = "#010f18"
    BORDER = "#0d3347"; BORDER_B = "#1a5c7a"
    PRI = "#00d4ff"; PRI_DIM = "#007a99"; PRI_GHO = "#001f2e"
    ACC = "#ff6b00"; ACC2 = "#ffcc00"; GREEN = "#00ff88"
    RED = "#ff3355"; TEXT = "#8ffcff"; TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"; WHITE = "#d8f8ff"; DARK = "#000d14"


MAP_HTML_TPL = """<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { height: 100%; background: #0a0e14; color: #d8f8ff; font-family: 'Courier New', monospace; }
  #map { height: 100%; width: 100%; }
  .leaflet-container {{ background: #0a0e14 !important; }}
</style>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
</head>
<body>
<div id="map"></div>
<script>
  var map = L.map('map', {{
    center: [{lat}, {lng}],
    zoom: {zoom},
    zoomControl: true,
    attributionControl: false,
  }});
  L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
    maxZoom: 19,
  }}).addTo(map);
  var markers = [];
  function clearMarkers() {{
    markers.forEach(function(m) {{ map.removeLayer(m); }});
    markers = [];
  }}
  function addMarker(lat, lng, title) {{
    var m = L.marker([lat, lng]).addTo(map);
    if (title) m.bindPopup(title);
    markers.push(m);
  }}
  function flyTo(lat, lng, zoom) {{
    map.flyTo([lat, lng], zoom || 12);
  }}
  function searchQuery(q) {{
    fetch('https://nominatim.openstreetmap.org/search?format=json&limit=5&q=' + encodeURIComponent(q))
      .then(r => r.json())
      .then(data => {{
        clearMarkers();
        data.forEach(function(p) {{
          addMarker(p.lat, p.lon, p.display_name);
        }});
        if (data.length > 0) {{
          map.fitBounds(data.map(function(p) {{ return [p.lat, p.lon]; }}));
        }}
      }});
  }}
  {init_script}
</script>
</body>
</html>"""


class MapWidget(QWidget):
    location_selected = pyqtSignal(float, float, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fav_file = FAVORITES_FILE
        self._rec_file = RECENTS_FILE
        self._favorites = self._load_json(self._fav_file, [])
        self._recents = self._load_json(self._rec_file, [])
        self._current_lat = 40.7128
        self._current_lng = -74.0060
        self._current_zoom = 10
        self._markers = []

        self._setup_ui()

    def _load_json(self, path: Path, default=None):
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return default if default is not None else []

    def _save_json(self, path: Path, data):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(8, 6, 8, 6)
        toolbar.setSpacing(6)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search places, cities, landmarks...")
        self._search_input.setFont(QFont("Courier New", 9))
        self._search_input.setStyleSheet(f"""
            QLineEdit {{
                background: {C.PANEL2}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 6px 10px;
            }}
        """)
        self._search_input.returnPressed.connect(self._do_search)
        toolbar.addWidget(self._search_input, stretch=1)

        search_btn = QPushButton("Search")
        search_btn.setStyleSheet(self._btn_style())
        search_btn.clicked.connect(self._do_search)
        toolbar.addWidget(search_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet(self._btn_style(C.TEXT_DIM))
        clear_btn.clicked.connect(self._clear_map)
        toolbar.addWidget(clear_btn)

        layout.addLayout(toolbar)

        # Splitter: map + sidebar
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(f"background: {C.BG};")

        # Map view
        self._web = QWebEngineView()
        self._web.setMinimumWidth(400)
        self._refresh_map()
        splitter.addWidget(self._web)

        # Sidebar
        sidebar = QWidget()
        sidebar.setMinimumWidth(200)
        sidebar.setMaximumWidth(300)
        sidebar.setStyleSheet(f"background: {C.PANEL}; border-left: 1px solid {C.BORDER};")
        sbl = QVBoxLayout(sidebar)
        sbl.setContentsMargins(8, 8, 8, 8)
        sbl.setSpacing(6)

        # Tabs
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane {{ background: {C.PANEL2}; border: 1px solid {C.BORDER}; }}
            QTabBar::tab {{
                background: {C.PANEL}; color: {C.TEXT_MED}; padding: 6px 12px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QTabBar::tab:selected {{ background: {C.PANEL2}; color: {C.PRI}; }}
        """)
        sbl.addWidget(tabs)

        # Recents tab
        recents_widget = QWidget()
        rl = QVBoxLayout(recents_widget)
        rl.setContentsMargins(4, 4, 4, 4)
        self._recents_list = QListWidget()
        self._recents_list.setStyleSheet(f"""
            QListWidget {{ background: {C.PANEL2}; color: {C.TEXT}; border: none;
                font-family: 'Courier New'; font-size: 9px; }}
            QListWidget::item {{ padding: 6px; border-bottom: 1px solid {C.BORDER}; }}
            QListWidget::item:hover {{ background: {C.PRI_GHO}; }}
        """)
        self._recents_list.itemDoubleClicked.connect(self._on_recent_clicked)
        rl.addWidget(self._recents_list)
        tabs.addTab(recents_widget, "Recent")

        # Favorites tab
        fav_widget = QWidget()
        fl = QVBoxLayout(fav_widget)
        fl.setContentsMargins(4, 4, 4, 4)
        self._fav_list = QListWidget()
        self._fav_list.setStyleSheet(self._recents_list.styleSheet())
        self._fav_list.itemDoubleClicked.connect(self._on_fav_clicked)
        fl.addWidget(self._fav_list)

        fav_btn_row = QHBoxLayout()
        add_fav = QPushButton("+ Save Current")
        add_fav.setStyleSheet(self._btn_style(C.GREEN))
        add_fav.clicked.connect(self._save_current_location)
        fav_btn_row.addWidget(add_fav)
        del_fav = QPushButton("Remove")
        del_fav.setStyleSheet(self._btn_style(C.RED))
        del_fav.clicked.connect(self._remove_fav)
        fav_btn_row.addWidget(del_fav)
        fl.addLayout(fav_btn_row)
        tabs.addTab(fav_widget, "Favorites")

        splitter.addWidget(sidebar)
        layout.addWidget(splitter, stretch=1)

        self._refresh_lists()

    def _btn_style(self, color=None):
        c = color or C.PRI
        return f"""
            QPushButton {{
                background: transparent; color: {c};
                border: 1px solid {c}55; border-radius: 4px; padding: 6px 12px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QPushButton:hover {{ background: {c}22; }}
        """

    def _refresh_map(self):
        init = ""
        for lat, lng, title in self._markers:
            init += f"addMarker({lat}, {lng}, '{title}');"
        html = MAP_HTML_TPL.format(
            lat=self._current_lat, lng=self._current_lng,
            zoom=self._current_zoom, init_script=init
        )
        self._web.setHtml(html)

    def _do_search(self):
        q = self._search_input.text().strip()
        if not q:
            return
        self._add_recent(q)
        self._web.page().runJavaScript(f"searchQuery('{q}')")

    def _clear_map(self):
        self._markers = []
        self._current_lat = 40.7128
        self._current_lng = -74.0060
        self._current_zoom = 2
        self._refresh_map()

    def _add_recent(self, query: str):
        self._recents.insert(0, {"query": query, "time": time.time()})
        self._recents = self._recents[:50]
        self._save_json(self._rec_file, self._recents)
        self._refresh_lists()

    def _save_current_location(self):
        name = f"Location {len(self._favorites) + 1}"
        self._favorites.append({"lat": self._current_lat, "lng": self._current_lng, "name": name})
        self._save_json(self._fav_file, self._favorites)
        self._refresh_lists()

    def _remove_fav(self):
        row = self._fav_list.currentRow()
        if row >= 0 and row < len(self._favorites):
            self._favorites.pop(row)
            self._save_json(self._fav_file, self._favorites)
            self._refresh_lists()

    def _on_recent_clicked(self, item):
        q = item.text()
        self._search_input.setText(q)
        self._do_search()

    def _on_fav_clicked(self, item):
        row = self._fav_list.row(item)
        if 0 <= row < len(self._favorites):
            f = self._favorites[row]
            self._current_lat = f["lat"]
            self._current_lng = f["lng"]
            self.add_marker(f["lat"], f["lng"], f["name"])

    def _refresh_lists(self):
        self._recents_list.clear()
        for r in self._recents:
            self._recents_list.addItem(r.get("query", ""))
        self._fav_list.clear()
        for f in self._favorites:
            self._fav_list.addItem(f.get("name", "Unknown"))

    # ── Public API ──

    def add_marker(self, lat: float, lng: float, title: str = ""):
        self._markers.append((lat, lng, title))
        self._current_lat = lat
        self._current_lng = lng
        self._current_zoom = 12
        self._refresh_map()

    def fly_to(self, lat: float, lng: float, zoom: int = 12):
        self._current_lat = lat
        self._current_lng = lng
        self._current_zoom = zoom
        self._web.page().runJavaScript(f"flyTo({lat}, {lng}, {zoom})")

    def search_and_show(self, query: str):
        self._search_input.setText(query)
        self._do_search()

    def show_location(self, location: str):
        self.search_and_show(location)
