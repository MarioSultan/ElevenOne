# -*- coding: utf-8 -*-
"""ElevenOne Explorer: a temporary, click-driven window to explore a ``Data``.

    >>> from elevenone.explorer import explore
    >>> explore(d)                  # opens the window with ``d``
    >>> explore(d1, d2, run=d3)     # several datasets (names taken from your variables)
    >>> explore()                   # every ``Data`` found in your notebook / script

What you get: a table (sort, filter, new columns), a statistical summary, every plot of ``Data``
with a form instead of code (and the Python code that reproduces it), and a Python console at the
bottom. Nothing is written to disk: your original objects are never modified (the explorer works on
copies) and everything disappears when the window is closed.

How it works: a tiny web server bound to ``127.0.0.1`` (standard library only) serves the interface
and runs the plots / console with your own ``Data``. Every request needs a random token, so other
pages or programs cannot talk to it.

Suggested integration (inside ``class Data``)::

    def explore(self, **kwargs):
        from .explorer import explore
        return explore(self, _stack=2, **kwargs)
"""
from __future__ import annotations

import ast
import base64
import contextlib
import importlib
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
import warnings
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure

from . import unit as _unit_mod
from .data import Data
from .unit import Quantity, Unit, _scheme_view

__all__ = ["explore", "Explorer"]

LOGO_URL = "https://raw.githubusercontent.com/MarioSultan/ElevenOne/main/docs/assets/logo.png"

_PAGE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ElevenOne Explorer</title>
<style id="theme">:root{__THEME__}</style>
<style>
*{box-sizing:border-box}
html{font-size:clamp(14px,.35vw + 11px,19px)}
html,body{height:100%;margin:0}
body{font-family:"Avenir Next","Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;color:var(--text);
  background:var(--bg);overflow:hidden}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.ic{display:block;flex:none}
#app{height:100vh;height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr)}

/* ---------- header ---------- */
.top{display:flex;align-items:center;gap:1rem;padding:.55rem 1rem;color:var(--head-ink);border-bottom:3px solid var(--accent);background:var(--bg)}
.brand{display:flex;align-items:center;gap:.7rem;flex:none}
.brand img{height:2.3rem;width:auto;display:block}
.brand b{font-size:1.15rem;font-weight:700}
.brand span{font-weight:400;opacity:.78;margin-left:.3rem}
.dsbar{display:flex;gap:.4rem;align-items:center;min-width:0;overflow-x:auto;flex:1;padding:.15rem}
.dsbar::-webkit-scrollbar{height:6px}
.ds{border:1px solid var(--head-ink);border-radius:99px;padding:.32rem .85rem;background:transparent;color:var(--head-ink);white-space:nowrap}
.ds:hover{background:var(--card);color:var(--text)}
.ds[aria-pressed=true]{background:var(--card);color:var(--text);border-color:var(--accent);font-weight:700}
.ds small{opacity:.7;margin-left:.35rem}
.hbtn{display:flex;align-items:center;gap:.4rem;border:1px solid var(--head-ink);border-radius:.5rem;padding:.4rem .7rem;background:transparent;color:var(--head-ink);white-space:nowrap}
.hbtn:hover{background:var(--card);color:var(--text)}
.hbtn.warn{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}

/* ---------- main grid ---------- */
.main{display:grid;min-height:0;padding:.8rem;gap:0 .8rem;grid-template-columns:minmax(14rem,19rem) minmax(0,1fr);
  grid-template-rows:minmax(0,1fr) auto var(--cons,9.5rem)}
.card{background:var(--card);border-radius:.7rem;min-height:0;min-width:0;display:flex;flex-direction:column;overflow:hidden;
  box-shadow:0 1px 2px rgba(0,0,0,.12),0 .5rem 1.2rem rgba(0,0,0,.18)}
.side{grid-row:1;grid-column:1}
.work{grid-row:1;grid-column:2}
.grip{grid-row:2;grid-column:1/-1;height:.8rem;cursor:row-resize;display:flex;justify-content:center;align-items:center;touch-action:none}
.grip i{width:4rem;height:.28rem;border-radius:9px;background:var(--accent);opacity:.9}
.cons{grid-row:3;grid-column:1/-1}
@media (max-width:900px){
  .top{flex-wrap:wrap}
  .main{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(7rem,.7fr) minmax(0,1.6fr) auto var(--cons,14rem)}
  .side{grid-row:1;grid-column:1}.work{grid-row:2;grid-column:1}.grip{grid-row:3}.cons{grid-row:4}
  .hide-sm{display:none}
}

/* ---------- controls ---------- */
.btn{border:1px solid var(--line);background:var(--card);padding:.32rem .75rem;border-radius:.45rem;color:var(--text);display:inline-flex;align-items:center;gap:.4rem;white-space:nowrap}
.btn:hover{border-color:var(--accent)}
.btn:disabled{opacity:.45;cursor:default}
.btn.pri{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.btn.pri:hover{filter:brightness(1.07)}
.btn.sm{padding:.18rem .5rem;font-size:.85rem}
.btn.icon{padding:.3rem}
input[type=text],input[type=number],input[type=search],select,textarea{width:100%;padding:.4rem .55rem;border:1px solid var(--line);border-radius:.4rem;background:var(--card);color:var(--text)}
input:focus,select:focus,textarea:focus{border-color:var(--accent)}
.mono{font-family:ui-monospace,"Cascadia Code","SF Mono",Consolas,Menlo,monospace;font-size:.92rem}
.muted{color:var(--muted)}
.pad{padding:.8rem}
.title{font-weight:700;font-size:1rem;margin:0}
.empty{margin:auto;max-width:30rem;text-align:center;color:var(--muted);padding:2rem;line-height:1.5}
.empty b{color:var(--text)}

/* ---------- sidebar ---------- */
.sidehead{padding:.8rem .8rem .5rem;display:grid;gap:.5rem;border-bottom:1px solid var(--line)}
.sidehead div{display:flex;justify-content:space-between;align-items:baseline}
.cols{flex:1;overflow:auto;padding:.3rem;min-height:3rem}
.col{display:flex;align-items:center;gap:.5rem;padding:.38rem .5rem;border-radius:.4rem;border-left:3px solid transparent;cursor:pointer;min-width:0}
.col:hover{background:var(--card2)}
.col[aria-selected=true]{background:var(--card2);border-left-color:var(--accent)}
.badge{flex:none;width:1.7rem;text-align:center;font-size:.72rem;font-weight:700;padding:.1rem 0;border-radius:.3rem;background:var(--card2);color:var(--text);border:1px solid var(--line)}
.col .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.col .un{color:var(--muted);font-size:.82rem;white-space:nowrap}
.col .acts{display:none;gap:.15rem}
.col:hover .acts,.col[aria-selected=true] .acts{display:flex}
.col input{padding:.15rem .3rem}
.detail{border-top:1px solid var(--line);padding:.7rem .8rem;max-height:46%;overflow:auto;background:var(--card2)}
.detail dl{display:grid;grid-template-columns:auto 1fr;gap:.15rem .8rem;margin:.4rem 0 .6rem;font-size:.88rem}
.detail dt{color:var(--muted)}.detail dd{margin:0;text-align:right;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.detail .row{display:flex;gap:.35rem;flex-wrap:wrap}
.sidefoot{border-top:1px solid var(--line);padding:.5rem .8rem;display:flex;justify-content:space-between;gap:.5rem;align-items:center}

/* ---------- work area ---------- */
.tabs{display:flex;gap:.2rem;padding:0 .8rem;border-bottom:1px solid var(--line);flex:none;overflow-x:auto}
.tab{border:0;background:none;padding:.75rem 1rem;color:var(--muted);font-weight:600;border-bottom:3px solid transparent;margin-bottom:-1px;white-space:nowrap}
.tab:hover{color:var(--text)}
.tab[aria-selected=true]{color:var(--text);border-bottom-color:var(--accent)}
.panel{flex:1;min-height:0;display:flex;flex-direction:column}
.bar{display:flex;gap:.5rem;align-items:center;padding:.6rem .8rem;flex-wrap:wrap;border-bottom:1px solid var(--line)}
.bar .grow{flex:1;min-width:12rem}
.bar .count{color:var(--muted);font-size:.88rem;white-space:nowrap}
.addrow{display:flex;gap:.5rem;align-items:center;padding:.5rem .8rem;background:var(--card2);border-bottom:1px solid var(--line);flex-wrap:wrap}
.addrow input{width:auto;flex:1;min-width:9rem}
.tablewrap{flex:1;overflow:auto;min-height:0}
table.grid{border-collapse:separate;border-spacing:0;width:max-content;min-width:100%;font-variant-numeric:tabular-nums}
.grid th{position:sticky;top:0;z-index:2;background:var(--card2);padding:.45rem .85rem;text-align:right;border-bottom:2px solid var(--line);white-space:nowrap;cursor:pointer;user-select:none;font-weight:700}
.grid th:hover{background:var(--line)}
.grid th.txt,.grid td.txt{text-align:left}
.grid th small{display:block;font-weight:400;color:var(--muted)}
.grid th .arr{color:var(--accent);margin-left:.25rem}
.grid td{padding:.3rem .85rem;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
.grid tbody tr:nth-child(even) td{background:var(--card2)}
.grid tbody tr:hover td{background:var(--line)}
.grid .er{color:var(--muted)}
.grid .ix{position:sticky;left:0;z-index:1;color:var(--muted);background:var(--card);border-right:1px solid var(--line);font-size:.85rem}
.grid thead .ix{z-index:3;cursor:default}
.pager{display:flex;gap:.4rem;align-items:center;justify-content:center;padding:.5rem;border-top:1px solid var(--line);flex:none;flex-wrap:wrap}
.pager input{width:4.5rem;text-align:center}
.pager select{width:auto}

.scroll{overflow:auto;padding:1rem 1.2rem;flex:1;min-height:0}
.scroll h3{margin:1.2rem 0 .5rem;font-size:1rem}
.scroll h3:first-child{margin-top:0}
table.stat{border-collapse:collapse;font-variant-numeric:tabular-nums}
.stat th,.stat td{padding:.35rem .8rem;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
.stat th{background:var(--card2);font-weight:700}
.stat th:first-child,.stat td:first-child{text-align:left;position:sticky;left:0;background:var(--card2)}
.stat td.hm{text-align:center;min-width:4.5rem}
.facts{display:flex;gap:2rem;flex-wrap:wrap;margin:0 0 .5rem}
.facts div{display:grid}.facts b{font-size:1.5rem}.facts span{color:var(--muted)}

/* ---------- plots ---------- */
.strip{display:flex;gap:.4rem;padding:.6rem .8rem;overflow-x:auto;border-bottom:1px solid var(--line);flex:none}
.ctype{flex:none;width:5.6rem;display:grid;justify-items:center;gap:.25rem;padding:.5rem .2rem;border:1px solid transparent;border-radius:.55rem;background:none;color:var(--muted);font-size:.8rem;text-align:center;line-height:1.15}
.ctype:hover{background:var(--card2);color:var(--text)}
.ctype[aria-pressed=true]{background:var(--card2);border-color:var(--accent);color:var(--text);font-weight:700}
.ctype .ic{color:var(--accent)}
.split{flex:1;min-height:0;display:grid;grid-template-columns:minmax(16rem,22rem) minmax(0,1fr);grid-template-rows:minmax(0,1fr)}
@media (max-width:1000px){.split{display:block;overflow:auto}.formcol{border-right:0;border-bottom:1px solid var(--line)}.formscroll,.gallery{overflow:visible}}
.formcol{display:flex;flex-direction:column;min-height:0;border-right:1px solid var(--line)}
.formscroll{flex:1;overflow:auto;padding:.8rem}
.formfoot{padding:.7rem .8rem;border-top:1px solid var(--line);display:grid}
.field{display:grid;gap:.25rem;margin-bottom:.75rem}
.field>label,.field>.lbl{font-weight:600;font-size:.86rem}
.field .hint{color:var(--muted);font-size:.8rem}
.chips{display:flex;flex-wrap:wrap;gap:.3rem}
.chips label{cursor:pointer}
.chips input{position:absolute;opacity:0;pointer-events:none}
.chips span{display:inline-block;padding:.22rem .6rem;border:1px solid var(--line);border-radius:99px;font-size:.86rem;background:var(--card)}
.chips input:checked+span{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
.chips input:focus-visible+span{outline:3px solid var(--accent);outline-offset:1px}
.chk{display:flex;gap:.5rem;align-items:center;margin-bottom:.6rem;cursor:pointer}
.chk input{width:1.05rem;height:1.05rem;accent-color:var(--accent)}
details{border-top:1px solid var(--line);padding:.5rem 0 .2rem}
summary{cursor:pointer;font-weight:700;padding:.2rem 0 .6rem}
.gallery{overflow:auto;padding:.8rem;display:grid;gap:.9rem;align-content:start;min-height:0}
.gitem{border:1px solid var(--line);border-radius:.6rem;overflow:hidden;background:var(--card)}
.ghead{display:flex;align-items:center;gap:.5rem;padding:.4rem .6rem;background:var(--card2);border-bottom:1px solid var(--line)}
.ghead b{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.imgbox{height:70vh;min-height:14rem;background:var(--card)}
.gitem img{display:block;width:100%;height:100%;object-fit:contain}
@media (min-width:1001px){.gallery{container-type:size}.imgbox{height:max(14rem,calc(100cqh - 6.6rem))}}
.gnote{padding:.4rem .7rem;color:var(--muted);font-size:.82rem;border-top:1px solid var(--line)}
.code{margin:0;padding:.7rem .8rem;background:var(--card2);border-top:1px solid var(--line);overflow:auto;white-space:pre;position:relative}
.errbox{border-left:4px solid var(--accent);background:var(--card2);padding:.6rem .8rem;border-radius:.3rem;margin:.2rem 0 .8rem;white-space:pre-wrap;overflow-wrap:anywhere}
.spin{width:1rem;height:1rem;border:3px solid currentColor;border-right-color:transparent;border-radius:50%;animation:sp .7s linear infinite}
@keyframes sp{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.spin{animation-duration:2s}}

/* ---------- console ---------- */
.conshead{display:flex;align-items:center;gap:.6rem;padding:.45rem .8rem;border-bottom:1px solid var(--line);flex:none}
.conshead .sp{flex:1}
.out{flex:1;overflow:auto;padding:.5rem .8rem;min-height:0}
.ent{margin-bottom:.7rem}
.ent .src{color:var(--muted);white-space:pre-wrap;overflow-wrap:anywhere}
.ent .src::before{content:">>> ";color:var(--accent);font-weight:700}
.ent pre{margin:.25rem 0 0;white-space:pre-wrap;overflow-wrap:anywhere}
.ent .err{color:#9b1239;border-left:4px solid var(--accent);padding-left:.6rem}
.ent img{max-width:min(100%,56rem);height:auto;display:block;margin-top:.4rem;border:1px solid var(--line);border-radius:.4rem}
.ent .html{overflow:auto;max-width:100%;margin-top:.25rem}
.ent table{border-collapse:collapse;font-size:.88rem;font-variant-numeric:tabular-nums}
.ent th,.ent td{padding:.25rem .7rem;border-bottom:1px solid var(--line);text-align:right}
.ent th{background:var(--card2)}
.inrow{display:flex;gap:.5rem;align-items:flex-end;padding:.5rem .8rem;border-top:1px solid var(--line);flex:none;background:var(--card2)}
.inrow .pr{color:var(--accent);font-weight:700;padding-bottom:.45rem}
.inrow textarea{resize:none;max-height:10rem;line-height:1.35}
.cons.min .out,.cons.min .inrow{display:none}

/* ---------- misc ---------- */
.toasts{position:fixed;right:1rem;bottom:1rem;display:grid;gap:.5rem;z-index:50;max-width:min(30rem,calc(100vw - 2rem))}
.toast{background:var(--card);color:var(--text);border-left:5px solid var(--text);padding:.6rem .9rem;border-radius:.4rem;box-shadow:0 .5rem 1.4rem rgba(0,0,0,.35);white-space:pre-wrap;overflow-wrap:anywhere}
.toast.bad{border-left-color:var(--accent)}
.veil{position:fixed;inset:0;display:none;align-items:center;justify-content:center;background:color-mix(in srgb,var(--bg) 88%,transparent);color:var(--head-ink);font-size:1.3rem;z-index:60;text-align:center;padding:2rem}
.veil.on{display:flex}
.veil div{border:3px dashed var(--accent);border-radius:1rem;padding:2.5rem 3.5rem}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:var(--accent);border-radius:9px;border:2px solid transparent;background-clip:content-box}
::-webkit-scrollbar-thumb:hover{background:var(--accent);background-clip:content-box}
</style>
</head>
<body>
<div id="app">
  <header class="top">
    <div class="brand"><img id="logo" src="__LOGO__" alt="ElevenOne" onerror="this.remove()"><b>Explorer</b></div>
    <div class="dsbar" id="dsbar" role="group" aria-label="Datasets"></div>
    <button class="hbtn" id="btnOpen" title="Open a CSV, Excel or JSON file"></button>
    <button class="hbtn" id="btnFull" title="Full screen"></button>
    <button class="hbtn" id="btnClose" title="Close the explorer"></button>
    <input type="file" id="file" hidden accept=".csv,.tsv,.txt,.xlsx,.xls,.json,.parquet">
  </header>
  <main class="main">
    <aside class="card side" id="side"></aside>
    <section class="card work" id="work"></section>
    <div class="grip" id="grip" title="Drag to resize the console"><i></i></div>
    <section class="card cons" id="cons"></section>
  </main>
</div>
<div class="toasts" id="toasts" aria-live="polite"></div>
<div class="veil" id="dropveil"><div>Drop the file to open it</div></div>
<div class="veil" id="endveil"><div>Session closed.<br><small>You can close this window now.</small></div></div>

<script>
(() => {
'use strict';
const TOKEN = new URLSearchParams(location.search).get('t') || '';
const $ = (s, r = document) => r.querySelector(s);

/* ---------- icons ---------- */
const ICON = {
  line:'<polyline points="3,17 8,10 12,14 21,5"/><path d="M3 21h18"/>',
  scatter:'<circle cx="6" cy="16" r="1.5" fill="currentColor"/><circle cx="10" cy="9" r="1.5" fill="currentColor"/><circle cx="14" cy="14" r="1.5" fill="currentColor"/><circle cx="18" cy="6" r="1.5" fill="currentColor"/><circle cx="19" cy="17" r="1.5" fill="currentColor"/>',
  errorbar:'<path d="M6 5v14M12 8v10M18 4v11M4 5h4M4 19h4M10 8h4M10 18h4M16 4h4M16 15h4"/><circle cx="6" cy="12" r="1.4" fill="currentColor"/><circle cx="12" cy="13" r="1.4" fill="currentColor"/><circle cx="18" cy="9" r="1.4" fill="currentColor"/>',
  bar:'<rect x="4" y="12" width="3.5" height="8"/><rect x="10" y="5" width="3.5" height="15"/><rect x="16" y="9" width="3.5" height="11"/>',
  hist:'<rect x="3" y="14" width="4" height="6"/><rect x="7" y="8" width="4" height="12"/><rect x="11" y="4" width="4" height="16"/><rect x="15" y="10" width="4" height="10"/>',
  boxplot:'<path d="M12 3v4M12 17v4M8 7h8v10H8zM8 12h8"/>',
  violin:'<path d="M12 3c4 3 4 6 0 9 4 3 4 6 0 9-4-3-4-6 0-9-4-3-4-6 0-9z"/>',
  pairplot:'<rect x="3" y="3" width="8" height="8"/><rect x="13" y="3" width="8" height="8"/><rect x="3" y="13" width="8" height="8"/><rect x="13" y="13" width="8" height="8"/><circle cx="17" cy="7" r="1" fill="currentColor"/><circle cx="7" cy="17" r="1" fill="currentColor"/>',
  corr:'<rect x="4" y="4" width="7" height="7" fill="currentColor"/><rect x="13" y="4" width="7" height="7" opacity=".35" fill="currentColor"/><rect x="4" y="13" width="7" height="7" opacity=".35" fill="currentColor"/><rect x="13" y="13" width="7" height="7" fill="currentColor"/>',
  fit:'<circle cx="6" cy="15" r="1.4" fill="currentColor"/><circle cx="10" cy="9" r="1.4" fill="currentColor"/><circle cx="15" cy="13" r="1.4" fill="currentColor"/><circle cx="19" cy="6" r="1.4" fill="currentColor"/><path d="M3 18L21 5"/>',
  residual:'<path d="M3 12h18" stroke-dasharray="3 3"/><circle cx="6" cy="8" r="1.4" fill="currentColor"/><circle cx="10" cy="15" r="1.4" fill="currentColor"/><circle cx="14" cy="10" r="1.4" fill="currentColor"/><circle cx="18" cy="14" r="1.4" fill="currentColor"/>',
  phase:'<ellipse cx="12" cy="12" rx="8" ry="5" transform="rotate(-25 12 12)"/><path d="M3 12h2M19 12h2M12 3v2M12 19v2"/>',
  polar:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 3v18M3 12h18"/>',
  vector:'<path d="M4 8h8M9 5l3 3-3 3M10 18h9M16 15l3 3-3 3M4 16l4-4"/>',
  scatter3d:'<path d="M12 3l8 4v10l-8 4-8-4V7zM4 7l8 4 8-4M12 11v10"/><circle cx="15" cy="14" r="1.2" fill="currentColor"/>',
  surface:'<path d="M3 13c3-7 6 5 9-1s6 5 9-1M3 18c3-7 6 5 9-1s6 5 9-1"/>',
  energy:'<path d="M4 6h7M13 10h7M4 14h7M13 19h7M11 6l2 4M11 14l2 5"/>',
  download:'<path d="M12 4v11M7 11l5 5 5-5M4 20h16"/>',
  full:'<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  unfull:'<path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/>',
  close:'<path d="M6 6l12 12M18 6L6 18"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  edit:'<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  trash:'<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
  copy:'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
  code:'<path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/>',
  open:'<path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4"/>',
  play:'<path d="M7 4l13 8-13 8z" fill="currentColor"/>',
  up:'<path d="M12 19V5M6 11l6-6 6 6"/>', down:'<path d="M12 5v14M6 13l6 6 6-6"/>',
  prev:'<path d="M15 5l-7 7 7 7"/>', next:'<path d="M9 5l7 7-7 7"/>',
  first:'<path d="M18 5l-7 7 7 7M6 5v14"/>', last:'<path d="M6 5l7 7-7 7M18 5v14"/>',
  chev:'<path d="M6 9l6 6 6-6"/>'
};
const ic = (n, s = 18) => `<svg class="ic" viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[n] || ''}</svg>`;

/* ---------- helpers ---------- */
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'html') el.innerHTML = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'checked' || k === 'disabled' || k === 'selected' || k === 'open') el[k] = true;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const clear = el => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
async function api(path, body) {
  let r;
  try {
    r = await fetch('api/' + path, {method: 'POST', headers: {'Content-Type': 'application/json', 'X-Token': TOKEN}, body: JSON.stringify(body || {})});
  } catch (e) { throw new Error('No connection to Python: has the session been closed?'); }
  let j; try { j = await r.json(); } catch (e) { throw new Error('Invalid response from Python.'); }
  if (!r.ok || j.error) throw new Error(j.error || ('Error ' + r.status));
  return j;
}
function toast(msg, bad) {
  const t = h('div', {class: 'toast' + (bad ? ' bad' : ''), role: bad ? 'alert' : 'status'}, msg);
  $('#toasts').append(t);
  setTimeout(() => t.remove(), bad ? 9000 : 4000);
}
const fail = e => toast(e.message || String(e), true);
function confirmBtn(btn, label, action) {
  let armed = null; const orig = btn.innerHTML;
  btn.addEventListener('click', ev => {
    ev.stopPropagation();
    if (armed) { clearTimeout(armed); armed = null; btn.innerHTML = orig; action(); return; }
    btn.innerHTML = label;
    armed = setTimeout(() => { armed = null; btn.innerHTML = orig; }, 3000);
  });
}

/* ---------- state ---------- */
const S = {st: null, tab: 'table', sel: null, page: 0, size: 50, chart: 'line', form: {}, gallery: [], detail: null,
           colFilter: '', addOpen: false, hist: [], hpos: 0, busy: false};
const ds = () => S.st && S.st.datasets.find(d => d.name === S.st.active);
const colsOf = d => d ? d.cols : [];
const nums = d => colsOf(d).filter(c => c.kind === 'num').map(c => c.name);

function applyTheme(t) {
  const r = document.documentElement.style;
  for (const [k, v] of Object.entries(t)) r.setProperty('--' + k.replace(/_/g, '-'), v);
}
async function refresh(parts = 'all') {
  S.st = await api('state');
  applyTheme(S.st.theme);
  const d = ds();
  if (!d) S.sel = null;
  else if (S.sel && !d.cols.some(c => c.name === S.sel)) S.sel = null;
  renderHeader(); renderSide();
  if (parts === 'all') renderWork();
}

/* ---------- header ---------- */
function renderHeader() {
  const bar = clear($('#dsbar'));
  for (const d of S.st.datasets) {
    bar.append(h('button', {class: 'ds', 'aria-pressed': String(d.name === S.st.active), title: `${d.rows} rows · ${d.cols.length} columns`,
      onclick: async () => { if (d.name === S.st.active) return; try { await api('activate', {dataset: d.name}); S.page = 0; S.sel = null; S.detail = null; await refresh(); } catch (e) { fail(e); } }},
      d.name, h('small', {}, d.touched ? '·edited' : String(d.rows))));
  }
}
$('#btnOpen').innerHTML = ic('open') + '<span class="hide-sm">Open file</span>';
$('#btnOpen').onclick = () => $('#file').click();
$('#file').onchange = e => { for (const f of e.target.files) upload(f); e.target.value = ''; };
const fsBtn = $('#btnFull');
function fsIcon() { fsBtn.innerHTML = ic(document.fullscreenElement ? 'unfull' : 'full') + '<span class="hide-sm">' + (document.fullscreenElement ? 'Exit' : 'Full screen') + '</span>'; }
if (document.fullscreenEnabled) {
  fsBtn.onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  document.addEventListener('fullscreenchange', fsIcon); fsIcon();
} else fsBtn.remove();
const closeBtn = $('#btnClose'); closeBtn.innerHTML = ic('close') + '<span class="hide-sm">Close</span>';
{ let armed = null;
  closeBtn.onclick = async () => {
    if (!armed) { closeBtn.classList.add('warn'); closeBtn.innerHTML = 'Click again to close'; armed = setTimeout(() => { armed = null; closeBtn.classList.remove('warn'); closeBtn.innerHTML = ic('close') + '<span class="hide-sm">Close</span>'; }, 3000); return; }
    try { await api('shutdown'); } catch (e) {}
    ended();
  }; }
function ended() { $('#endveil').classList.add('on'); try { window.close(); } catch (e) {} }

/* ---------- files ---------- */
async function upload(file) {
  try {
    const r = await fetch('api/upload?name=' + encodeURIComponent(file.name), {method: 'POST', headers: {'X-Token': TOKEN}, body: file});
    const j = await r.json(); if (!r.ok || j.error) throw new Error(j.error || 'The file could not be read.');
    S.page = 0; S.sel = null; S.detail = null; await refresh(); toast(`“${file.name}” opened as ${j.name}.`);
  } catch (e) { fail(e); }
}
{ let depth = 0; const veil = $('#dropveil');
  window.addEventListener('dragenter', e => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) { depth++; veil.classList.add('on'); e.preventDefault(); } });
  window.addEventListener('dragover', e => e.preventDefault());
  window.addEventListener('dragleave', () => { if (--depth <= 0) { depth = 0; veil.classList.remove('on'); } });
  window.addEventListener('drop', e => { e.preventDefault(); depth = 0; veil.classList.remove('on'); for (const f of (e.dataTransfer || {}).files || []) upload(f); }); }

/* ---------- sidebar ---------- */
function renderSide() {
  const side = clear($('#side')); const d = ds();
  if (!d) { side.append(h('div', {class: 'empty'}, h('b', {}, 'No data yet.'), h('br'), 'Drop a CSV or Excel file onto the window, or use “Open file”.')); return; }
  const search = h('input', {type: 'search', placeholder: 'Search columns…', value: S.colFilter, 'aria-label': 'Search columns',
    oninput: e => { S.colFilter = e.target.value; fillCols(); }});
  search.value = S.colFilter;
  side.append(h('div', {class: 'sidehead'}, h('div', {}, h('p', {class: 'title'}, 'Columns'), h('span', {class: 'muted'}, `${d.cols.length}`)), search));
  const list = h('div', {class: 'cols', role: 'listbox', 'aria-label': 'Columns'});
  side.append(list);
  function fillCols() {
    clear(list);
    const q = S.colFilter.trim().toLowerCase();
    for (const c of d.cols) {
      if (q && !c.name.toLowerCase().includes(q)) continue;
      const badge = c.kind === 'num' ? '#' : c.kind === 'bool' ? '✓' : 'Aa';
      const item = h('div', {class: 'col', role: 'option', tabindex: '0', 'aria-selected': String(S.sel === c.name),
        onclick: () => select(c.name), onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(c.name); } }},
        h('span', {class: 'badge', title: c.kind === 'num' ? 'numeric' : c.kind === 'bool' ? 'boolean' : 'text'}, badge),
        h('span', {class: 'nm', title: c.name}, c.name),
        c.err ? h('span', {class: 'un', title: 'with uncertainty'}, '±') : null,
        c.unit && c.unit !== '1' ? h('span', {class: 'un'}, c.unit) : null,
        h('span', {class: 'acts'},
          h('button', {class: 'btn sm icon', title: 'Rename', 'aria-label': 'Rename', html: ic('edit', 15), onclick: e => { e.stopPropagation(); startRename(c.name, item); }}),
          (() => { const b = h('button', {class: 'btn sm icon', title: 'Delete the column', 'aria-label': 'Delete the column', html: ic('trash', 15)});
                   confirmBtn(b, 'Sure?', async () => { try { await api('dropcol', {dataset: d.name, column: c.name}); if (S.sel === c.name) S.sel = null; await refresh(); } catch (e) { fail(e); } }); return b; })()));
      list.append(item);
    }
    if (!list.children.length) list.append(h('div', {class: 'muted pad'}, 'No column matches.'));
  }
  fillCols();
  if (S.sel) side.append(detailBox(d));
  const reset = h('button', {class: 'btn sm', title: 'Undo filters, sorting and column changes', html: 'Reset data'});
  confirmBtn(reset, 'Reset?', async () => { try { await api('reset', {dataset: d.name}); S.page = 0; S.sel = null; await refresh(); toast('Data reset.'); } catch (e) { fail(e); } });
  side.append(h('div', {class: 'sidefoot'}, h('span', {class: 'muted'}, `${d.shown === d.rows ? d.rows : d.shown + ' of ' + d.rows} rows`), reset));
}
function startRename(name, item) {
  const inp = h('input', {type: 'text', value: name, 'aria-label': 'New name'});
  inp.value = name;
  const finish = async ok => {
    if (!ok || !inp.value.trim() || inp.value === name) { renderSide(); return; }
    try { await api('renamecol', {dataset: S.st.active, column: name, new: inp.value}); if (S.sel === name) S.sel = inp.value.trim(); await refresh(); } catch (e) { fail(e); renderSide(); }
  };
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') finish(true); if (e.key === 'Escape') finish(false); });
  inp.addEventListener('blur', () => finish(true));
  inp.addEventListener('click', e => e.stopPropagation());
  clear(item).append(inp); inp.focus(); inp.select();
}
async function select(name) {
  S.sel = name; S.detail = null; renderSide();
  try { const r = await api('column', {dataset: S.st.active, column: name}); if (S.sel === name) { S.detail = r.items; renderSide(); } } catch (e) { fail(e); }
}
function detailBox(d) {
  const c = d.cols.find(x => x.name === S.sel) || {};
  const box = h('div', {class: 'detail'}, h('p', {class: 'title'}, S.sel, c.unit && c.unit !== '1' ? h('span', {class: 'muted'}, ` [${c.unit}]`) : null));
  const dl = h('dl'); for (const [k, v] of (S.detail || [])) dl.append(h('dt', {}, k), h('dd', {}, v)); box.append(dl);
  const row = h('div', {class: 'row'});
  row.append(h('button', {class: 'btn sm', html: 'Use as X', onclick: () => useCol('x')}),
             h('button', {class: 'btn sm', html: 'Use as Y', onclick: () => useCol('y')}),
             h('button', {class: 'btn sm', html: ic('up', 14) + 'Sort', onclick: () => sortBy(S.sel, true)}),
             h('button', {class: 'btn sm', html: ic('down', 14), title: 'Sort descending', 'aria-label': 'Sort descending', onclick: () => sortBy(S.sel, false)}));
  box.append(row); return box;
}
async function sortBy(col, asc) {
  try { await api('view', {dataset: S.st.active, sort_by: col, asc}); S.tab = 'table'; S.page = 0; await refresh(); } catch (e) { fail(e); }
}
function useCol(role) {
  const spec = chartSpec(); const f = formVals(); const name = S.sel;
  const cps = spec.params.filter(p => p.kind === 'col'), mps = spec.params.filter(p => p.kind === 'cols' && p.group === 'data');
  const target = role === 'x' ? cps[0] : (mps[0] || cps[1] || cps[0]);
  if (!target) { toast('This chart has no such field.', true); return; }
  if (target.kind === 'cols') { const cur = new Set(f[target.name] || []); cur.has(name) ? cur.delete(name) : cur.add(name); f[target.name] = [...cur]; }
  else f[target.name] = name;
  S.tab = 'charts'; renderWork();
}

/* ---------- work area ---------- */
const TABS = [['table', 'Table'], ['summary', 'Summary'], ['charts', 'Plots']];
function renderWork() {
  const w = clear($('#work'));
  w.append(h('div', {class: 'tabs', role: 'tablist'}, TABS.map(([k, t]) => h('button', {class: 'tab', role: 'tab', 'aria-selected': String(S.tab === k), onclick: () => { S.tab = k; renderWork(); }}, t))));
  const panel = h('div', {class: 'panel', role: 'tabpanel'}); w.append(panel);
  if (!ds()) { panel.append(h('div', {class: 'empty'}, h('b', {}, 'Your data will appear here.'), h('br'), 'Open a file or create a table from the console, for example ', h('span', {class: 'mono'}, 'data = Data({"x": [1, 2, 3], "y": [2, 4, 9]})'), '.')); return; }
  if (S.tab === 'table') tableTab(panel); else if (S.tab === 'summary') summaryTab(panel); else chartsTab(panel);
}

/* ---- table ---- */
function tableTab(panel) {
  const d = ds();
  const filt = h('input', {type: 'text', class: 'mono grow', placeholder: 'Filter rows, e.g.  (x > 3) & (y < 10)', value: d.filter, 'aria-label': 'Row filter'});
  filt.value = d.filter;
  const apply = async () => { try { await api('view', {dataset: d.name, filter: filt.value}); S.page = 0; await refresh(); } catch (e) { fail(e); } };
  filt.addEventListener('keydown', e => { if (e.key === 'Enter') apply(); });
  const count = h('span', {class: 'count'});
  const bar = h('div', {class: 'bar'}, filt,
    h('button', {class: 'btn pri', onclick: apply}, 'Filter'),
    d.filter ? h('button', {class: 'btn', onclick: async () => { filt.value = ''; apply(); }}, 'Clear filter') : null,
    h('button', {class: 'btn', 'aria-expanded': String(S.addOpen), html: ic('plus', 16) + 'New column', onclick: () => { S.addOpen = !S.addOpen; renderWork(); }}),
    count);
  panel.append(bar);
  if (S.addOpen) {
    const nm = h('input', {type: 'text', placeholder: 'name', 'aria-label': 'Name of the new column', style: 'max-width:12rem'});
    const ex = h('input', {type: 'text', class: 'mono', placeholder: 'expression, e.g.  x**2 + y   ·   sqrt(x)   ·   col("my column") * 2', 'aria-label': 'Expression'});
    const go = async () => { try { await api('addcol', {dataset: d.name, name: nm.value, expr: ex.value}); S.addOpen = false; S.sel = nm.value.trim(); await refresh(); toast('Column created.'); } catch (e) { fail(e); } };
    ex.addEventListener('keydown', e => { if (e.key === 'Enter') go(); });
    panel.append(h('div', {class: 'addrow'}, nm, h('span', {class: 'muted'}, '='), ex, h('button', {class: 'btn pri', onclick: go}, 'Create')));
  }
  const wrap = h('div', {class: 'tablewrap'}); const pager = h('div', {class: 'pager'});
  panel.append(wrap, pager);
  load();
  async function load() {
    let r; try { r = await api('rows', {dataset: d.name, page: S.page, size: S.size}); } catch (e) { fail(e); return; }
    S.page = r.page;
    count.textContent = r.total === r.all ? `${r.total} rows` : `${r.total} of ${r.all} rows`;
    const head = h('tr', {}, h('th', {class: 'ix'}, '#'));
    for (const c of r.columns) {
      const th = h('th', {class: c.num ? '' : 'txt', title: c.err ? 'Uncertainty' : 'Click to sort', 'aria-sort': (r.sort === c.col && !c.err) ? (r.asc ? 'ascending' : 'descending') : 'none'},
        c.label, (r.sort === c.col && !c.err) ? h('span', {class: 'arr'}, r.asc ? '▲' : '▼') : null,
        c.unit && c.unit !== '1' ? h('small', {}, c.unit) : (r.columns.some(z => z.unit && z.unit !== '1') ? h('small', {}, '\u00a0') : null));
      if (!c.err) th.addEventListener('click', () => sortBy(c.col, r.sort === c.col ? !r.asc : true).then(() => {}));
      head.append(th);
    }
    const body = h('tbody');
    r.rows.forEach((row, i) => { const tr = h('tr', {}, h('td', {class: 'ix'}, String(r.start + i)));
      row.forEach((v, j) => tr.append(h('td', {class: (r.columns[j].num ? '' : 'txt') + (r.columns[j].err ? ' er' : '')}, v))); body.append(tr); });
    clear(wrap).append(h('table', {class: 'grid'}, h('thead', {}, head), body));
    if (!r.rows.length) wrap.append(h('div', {class: 'empty'}, 'No row matches the filter.'));
    clear(pager);
    const go = p => () => { S.page = p; load(); };
    const sz = h('select', {'aria-label': 'Rows per page', onchange: e => { S.size = +e.target.value; S.page = 0; load(); }}, [25, 50, 100, 200, 500].map(n => h('option', {value: n, selected: n === S.size}, n + ' per page')));
    sz.value = S.size;
    const jump = h('input', {type: 'number', min: 1, max: r.pages, value: r.page + 1, 'aria-label': 'Go to page', onchange: e => { S.page = Math.max(0, Math.min(r.pages - 1, (+e.target.value || 1) - 1)); load(); }});
    jump.value = r.page + 1;
    pager.append(h('button', {class: 'btn icon', html: ic('first'), 'aria-label': 'First', disabled: r.page === 0, onclick: go(0)}),
      h('button', {class: 'btn icon', html: ic('prev'), 'aria-label': 'Previous', disabled: r.page === 0, onclick: go(r.page - 1)}),
      h('span', {}, 'Page'), jump, h('span', {class: 'muted'}, `of ${r.pages}`),
      h('button', {class: 'btn icon', html: ic('next'), 'aria-label': 'Next', disabled: r.page >= r.pages - 1, onclick: go(r.page + 1)}),
      h('button', {class: 'btn icon', html: ic('last'), 'aria-label': 'Last', disabled: r.page >= r.pages - 1, onclick: go(r.pages - 1)}), sz);
  }
}

/* ---- summary ---- */
async function summaryTab(panel) {
  const d = ds(); const box = h('div', {class: 'scroll'}); panel.append(box);
  let r; try { r = await api('summary', {dataset: d.name}); } catch (e) { fail(e); return; }
  box.append(h('div', {class: 'facts'}, h('div', {}, h('b', {}, String(r.rows)), h('span', {}, 'rows' + (d.filter ? ' (with the filter)' : ''))), h('div', {}, h('b', {}, String(r.cols)), h('span', {}, 'columns'))));
  if (r.describe) {
    box.append(h('h3', {}, 'Statistics of the numeric columns'));
    box.append(h('div', {style: 'overflow:auto'}, h('table', {class: 'stat'},
      h('thead', {}, h('tr', {}, h('th', {}, ''), r.describe.columns.map(c => h('th', {}, c)))),
      h('tbody', {}, r.describe.index.map((ix, i) => h('tr', {}, h('td', {}, ix), r.describe.values[i].map(v => h('td', {}, v))))))));
  } else box.append(h('p', {class: 'muted'}, 'There are no numeric columns to summarise.'));
  if (r.corr) {
    box.append(h('h3', {}, 'Correlations'));
    box.append(h('div', {style: 'overflow:auto'}, h('table', {class: 'stat'},
      h('thead', {}, h('tr', {}, h('th', {}, ''), r.corr.labels.map(c => h('th', {}, c)))),
      h('tbody', {}, r.corr.labels.map((lab, i) => h('tr', {}, h('td', {}, lab), r.corr.matrix[i].map(v => {
        const td = h('td', {class: 'hm'}, v == null ? '–' : v.toFixed(2));
        if (v != null) td.style.background = `color-mix(in srgb, var(${v >= 0 ? '--bg' : '--accent'}) ${Math.round(Math.abs(v) * 70)}%, transparent)`;
        return td; })))))));
  }
}

/* ---- plots ---- */
const chartSpec = () => S.st.charts.find(c => c.key === S.chart) || S.st.charts[0];
const formVals = () => (S.form[S.chart] = S.form[S.chart] || {});
function prefill() {
  const d = ds(), spec = chartSpec(), f = formVals(), ns = nums(d), names = d.cols.map(c => c.name);
  const cats = d.cols.filter(c => c.kind !== 'num').map(c => c.name);
  let i = 0;
  const pick = () => ns.length ? ns[(i++) % ns.length] : (names[(i++) % names.length] || '');
  for (const p of spec.params) {
    if (p.kind === 'col') { if (!names.includes(f[p.name])) f[p.name] = (spec.key === 'bar' && p.name === 'x' && cats.length) ? cats[0] : pick(); }
    else if (p.kind === 'colopt') { if (f[p.name] && !names.includes(f[p.name])) f[p.name] = ''; }
    else if (p.kind === 'cols') {
      f[p.name] = (f[p.name] || []).filter(c => names.includes(c));
      if (p.required !== false && !f[p.name].length) f[p.name] = [pick()];
    } else if (f[p.name] === undefined) f[p.name] = p.default !== undefined ? p.default : '';
  }
}
function chartsTab(panel) {
  const d = ds(); prefill();
  const spec = chartSpec(), f = formVals();
  panel.append(h('div', {class: 'strip', role: 'group', 'aria-label': 'Chart type'}, S.st.charts.map(c =>
    h('button', {class: 'ctype', 'aria-pressed': String(c.key === S.chart), title: c.help, html: ic(c.key, 26) + `<span>${c.label}</span>`,
      onclick: () => { S.chart = c.key; renderWork(); }}))));
  const names = d.cols.map(c => c.name);
  const form = h('div', {class: 'formscroll'});
  form.append(h('p', {class: 'muted', style: 'margin:0 0 .8rem'}, spec.help));
  const groups = {data: h('div'), opt: h('details', {open: true}, h('summary', {}, 'Options')), look: h('details', {}, h('summary', {}, 'Appearance'))};
  for (const p of spec.params) (groups[p.group || 'data']).append(field(p));
  form.append(groups.data);
  if (groups.opt.children.length > 1) form.append(groups.opt);
  form.append(groups.look);
  function field(p) {
    const id = 'f_' + p.name;
    if (p.kind === 'bool') return h('label', {class: 'chk'}, h('input', {type: 'checkbox', checked: !!f[p.name], onchange: e => { f[p.name] = e.target.checked; }}), p.label);
    const wrap = h('div', {class: 'field'});
    if (p.kind === 'cols') {
      wrap.append(h('span', {class: 'lbl'}, p.label));
      const chips = h('div', {class: 'chips', role: 'group', 'aria-label': p.label});
      const pool = names;
      for (const n of pool) chips.append(h('label', {}, h('input', {type: 'checkbox', checked: (f[p.name] || []).includes(n),
        onchange: e => { const cur = new Set(f[p.name] || []); e.target.checked ? cur.add(n) : cur.delete(n); f[p.name] = pool.filter(x => cur.has(x)); }}), h('span', {}, n)));
      wrap.append(chips); if (p.hint) wrap.append(h('span', {class: 'hint'}, p.hint)); return wrap;
    }
    wrap.append(h('label', {for: id}, p.label));
    let el;
    if (p.kind === 'col' || p.kind === 'colopt') {
      el = h('select', {id, onchange: e => { f[p.name] = e.target.value; }}, p.kind === 'colopt' ? h('option', {value: ''}, '(none)') : null, names.map(n => h('option', {value: n}, n)));
      el.value = f[p.name] || '';
    } else if (p.kind === 'choice') {
      el = h('select', {id, onchange: e => { f[p.name] = e.target.value; }}, p.options.map(([v, l]) => h('option', {value: v}, l)));
      el.value = f[p.name] ?? p.default;
    } else if (p.kind === 'int' || p.kind === 'float') {
      el = h('input', {id, type: 'number', min: p.min, max: p.max, step: p.step || 'any', onchange: e => { f[p.name] = e.target.value; }}); el.value = f[p.name];
    } else {
      el = h('input', {id, type: 'text', placeholder: p.placeholder || '', onchange: e => { f[p.name] = e.target.value; }}); el.value = f[p.name] ?? '';
      el.addEventListener('input', e => { f[p.name] = e.target.value; });
    }
    wrap.append(el); return wrap;
  }
  const btn = h('button', {class: 'btn pri', html: ic('play', 15) + 'Draw', onclick: draw});
  async function draw() {
    if (S.busy) return;
    S.busy = true; const old = btn.innerHTML; btn.innerHTML = '<span class="spin"></span>Drawing…'; btn.disabled = true;
    try {
      const r = await api('plot', {dataset: d.name, kind: S.chart, params: f});
      S.gallery.unshift({id: Date.now() + Math.random(), ds: d.name, ...r, showCode: false});
      renderGallery();
    } catch (e) { fail(e); }
    finally { S.busy = false; btn.innerHTML = old; btn.disabled = false; }
  }
  function download(g) {
    const name = (g.title + '_' + g.ds).replace(/[^\w.-]+/g, '_') + '.png';
    const a = h('a', {href: 'data:image/png;base64,' + g.png, download: name});
    document.body.append(a); a.click(); a.remove();
  }
  const gal = h('div', {class: 'gallery', 'aria-live': 'polite'});
  function renderGallery() {
    clear(gal);
    if (!S.gallery.length) { gal.append(h('div', {class: 'empty'}, h('b', {}, 'Choose columns and press “Draw”.'), h('br'), 'Plots pile up here so you can compare them; they disappear when the explorer is closed.')); return; }
    gal.append(h('div', {style: 'display:flex;justify-content:flex-end'}, h('button', {class: 'btn sm', onclick: () => { S.gallery = []; renderGallery(); }}, 'Remove all')));
    for (const g of S.gallery) {
      const code = h('pre', {class: 'code mono'}, g.code);
      const item = h('article', {class: 'gitem'},
        h('div', {class: 'ghead'}, h('b', {}, `${g.title} · ${g.ds}`),
          h('button', {class: 'btn sm', html: ic('download', 15) + 'Download', title: 'Download as PNG', onclick: () => download(g)}),
          h('button', {class: 'btn sm', html: ic('code', 15) + 'Code', 'aria-expanded': String(g.showCode), onclick: () => { g.showCode = !g.showCode; renderGallery(); }}),
          h('button', {class: 'btn sm icon', html: ic('close', 15), title: 'Remove this plot', 'aria-label': 'Remove this plot', onclick: () => { S.gallery = S.gallery.filter(x => x !== g); renderGallery(); }})),
        h('div', {class: 'imgbox'}, h('img', {src: 'data:image/png;base64,' + g.png, alt: `${g.title} of ${g.ds}`})),
        g.notes && g.notes.length ? h('div', {class: 'gnote'}, g.notes.join(' · ')) : null);
      if (g.showCode) item.append(h('div', {style: 'position:relative'}, code,
        h('button', {class: 'btn sm', style: 'position:absolute;top:.4rem;right:.5rem', html: ic('copy', 14) + 'Copy', onclick: async e => {
          try { await navigator.clipboard.writeText(g.code); } catch (x) { const r = document.createRange(); r.selectNodeContents(code); const s = getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand('copy'); }
          toast('Code copied.'); }})));
      gal.append(item);
    }
  }
  renderGallery();
  panel.append(h('div', {class: 'split'}, h('div', {class: 'formcol'}, form, h('div', {class: 'formfoot'}, btn)), gal));
}

/* ---------- console ---------- */
const hist = []; let hpos = 0, consMin = false;
const consEl = $('#cons');
const out = h('div', {class: 'out', 'aria-live': 'polite'});
const inp = h('textarea', {class: 'mono', rows: 1, spellcheck: 'false', autocomplete: 'off', autocapitalize: 'off', 'aria-label': 'Python code',
  placeholder: 'Write Python: data.describe() · data["x"].mean() · plt.plot(...)   (Ctrl+Enter runs)'});
const runBtn = h('button', {class: 'btn pri', html: ic('play', 15) + 'Run', onclick: () => run()});
consEl.append(
  h('div', {class: 'conshead'}, h('p', {class: 'title'}, 'Python console'),
    h('span', {class: 'muted hide-sm'}, 'Your data is available as ', h('span', {class: 'mono'}, 'data'), ' and by its own name. Changes only live in this session.'), h('span', {class: 'sp'}),
    h('button', {class: 'btn sm', onclick: () => clear(out)}, 'Clear'),
    h('button', {class: 'btn sm icon', id: 'minBtn', 'aria-label': 'Collapse or expand the console', title: 'Collapse or expand', html: ic('chev', 16), onclick: toggleCons})),
  out, h('div', {class: 'inrow'}, h('span', {class: 'pr mono'}, '>>>'), inp, runBtn));
function toggleCons() { consMin = !consMin; consEl.classList.toggle('min', consMin); $('.main').style.setProperty('--cons', consMin ? 'auto' : (consH + 'px')); $('#minBtn').style.transform = consMin ? 'rotate(180deg)' : ''; }
function grow() { inp.style.height = 'auto'; inp.style.height = Math.min(inp.scrollHeight + 2, 160) + 'px'; }
inp.addEventListener('input', grow);
inp.addEventListener('keydown', e => {
  const v = inp.value, multi = v.includes('\n');
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); return; }
  if (e.key === 'Enter' && !e.shiftKey) {
    const lastLine = v.slice(v.lastIndexOf('\n') + 1);
    const openBlock = /:\s*$/.test(lastLine) || /[\(\[\{,\\]\s*$/.test(lastLine);
    if (!multi && !openBlock) { e.preventDefault(); run(); return; }
    if (multi && lastLine.trim() === '' && inp.selectionStart === v.length) { e.preventDefault(); run(); return; }
    e.preventDefault();
    const indent = (lastLine.match(/^\s*/) || [''])[0] + (/:\s*$/.test(lastLine) ? '    ' : '');
    const s = inp.selectionStart; inp.setRangeText('\n' + indent, s, inp.selectionEnd, 'end'); grow(); return;
  }
  if (e.key === 'Tab') { e.preventDefault(); const s = inp.selectionStart; inp.setRangeText('    ', s, inp.selectionEnd, 'end'); return; }
  if (e.key === 'ArrowUp' && !multi && hist.length) { e.preventDefault(); hpos = Math.max(0, hpos - 1); inp.value = hist[hpos]; grow(); }
  if (e.key === 'ArrowDown' && !multi && hist.length) { e.preventDefault(); hpos = Math.min(hist.length, hpos + 1); inp.value = hist[hpos] || ''; grow(); }
});
async function run() {
  const code = inp.value.replace(/\s+$/, ''); if (!code.trim()) return;
  hist.push(code); hpos = hist.length; inp.value = ''; grow();
  const ent = h('div', {class: 'ent'}, h('div', {class: 'src mono'}, code)); out.append(ent);
  runBtn.disabled = true;
  try {
    const r = await api('exec', {code});
    if (r.stdout) ent.append(h('pre', {class: 'mono'}, r.stdout));
    if (r.result_html) ent.append(h('div', {class: 'html', html: r.result_html}));
    else if (r.result_text) ent.append(h('pre', {class: 'mono'}, r.result_text));
    for (const png of r.figures) ent.append(h('img', {src: 'data:image/png;base64,' + png, alt: 'Figure'}));
    if (r.error) ent.append(h('pre', {class: 'mono err'}, r.error));
  } catch (e) { ent.append(h('pre', {class: 'mono err'}, e.message)); }
  runBtn.disabled = false; out.scrollTop = out.scrollHeight; inp.focus();
  try { await refresh(); } catch (e) {}
}
/* draggable console height */
let consH = Math.round(Math.max(128, window.innerHeight * 0.17));
$('.main').style.setProperty('--cons', consH + 'px');
{ const grip = $('#grip');
  grip.addEventListener('pointerdown', e => {
    if (consMin) return; grip.setPointerCapture(e.pointerId);
    const y0 = e.clientY, h0 = consH;
    const mv = ev => { consH = Math.max(90, Math.min(window.innerHeight - 260, h0 + (y0 - ev.clientY))); $('.main').style.setProperty('--cons', consH + 'px'); };
    const up = () => { grip.removeEventListener('pointermove', mv); grip.removeEventListener('pointerup', up); };
    grip.addEventListener('pointermove', mv); grip.addEventListener('pointerup', up);
  }); }

/* ---------- heartbeat: tells Python the window is still open ---------- */
let misses = 0;
setInterval(async () => { try { await api('ping'); misses = 0; } catch (e) { if (++misses >= 3) ended(); } }, 15000);
window.addEventListener('pagehide', () => { try { navigator.sendBeacon('api/bye?t=' + encodeURIComponent(TOKEN), ''); } catch (e) {} });

/* ---------- start ---------- */
(async () => {
  try { await api('ping'); await refresh(); } catch (e) { fail(e); }
  if (S.st && S.st.datasets.length) toast(`Ready: ${S.st.datasets.length} dataset${S.st.datasets.length > 1 ? 's' : ''} open.`);
  inp.focus();
})();
})();
</script>
</body>
</html>
'''


# ======================================================================================
# Chart catalogue: one entry per plotting method of ``Data``. The interface builds its
# forms from this list, so adding a chart here is all it takes to show it in the window.
# ======================================================================================

def _p(name, kind, label, **kw):
    d = dict(name=name, kind=kind, label=label)
    d.update(kw)
    return d


_PALETTES = [("", "Brand colours"), ("viridis", "Viridis"), ("plasma", "Plasma"),
             ("magma", "Magma"), ("coolwarm", "Coolwarm"), ("tab10", "Tab10"), ("Set2", "Set2")]
_LEGEND = [("auto", "Automatic"), ("true", "Show"), ("false", "Hide")]
_FIGSIZES = [("", "Default"), ("6x6", "Square"), ("11x4.5", "Wide"),
             ("10x6", "Large"), ("13x7.5", "Extra large")]


def _x(label="X axis", name="x"):
    return _p(name, "col", label, group="data")


def _y(label="Y axis (one or several)", name="y"):
    return _p(name, "cols", label, group="data", single_as_str=True)


def _by():
    return _p("by", "colopt", "Split into groups by", group="data")


_TITLE = _p("title", "text", "Title", group="look", placeholder="Automatic")
_XL = _p("xlabel", "text", "X axis label", group="look", placeholder="Automatic")
_YL = _p("ylabel", "text", "Y axis label", group="look", placeholder="Automatic")
_ZL = _p("zlabel", "text", "Z axis label", group="look", placeholder="Automatic")
_GRID = _p("grid", "bool", "Grid", default=True, group="look")
_PAL = _p("palette", "choice", "Group palette", options=_PALETTES, default="", group="look")
_CMAP = _p("cmap", "choice", "Colour map", options=_PALETTES, default="", group="look")
_LEG = _p("legend", "choice", "Legend", options=_LEGEND, default="auto", cast="tri", group="look")
_FIG = _p("figsize", "choice", "Figure size", options=_FIGSIZES, default="", cast="figsize", group="look")
_ALLNUM = "Leave empty to use every numeric column."

CHARTS = [
    dict(key="line", label="Lines", method="plot", help="One or several Y curves against X.", params=[
        _x(), _y(), _by(),
        _p("linestyle", "choice", "Line style", group="opt", default="-",
           options=[("-", "Solid"), ("--", "Dashed"), (":", "Dotted"), ("-.", "Dash-dot")]),
        _p("linewidth", "float", "Line width", default=2.2, min=0.5, max=8, step=0.1, group="opt"),
        _p("fill_area", "bool", "Fill the area under the curve", default=False, group="opt"),
        _p("sort_x", "bool", "Sort the points by X", default=True, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="scatter", label="Scatter", method="scatter", help="Cloud of points, with an optional fit.", params=[
        _x(), _y(), _by(),
        _p("s", "int", "Point size", default=45, min=2, max=400, step=1, group="opt"),
        _p("alpha", "float", "Opacity", default=1.0, min=0.05, max=1, step=0.05, group="opt"),
        _p("fit", "bool", "Draw a fit", default=False, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="errorbar", label="Error bars", method="errorbar",
         help="Points with their uncertainty (the data's own, or that of a column).", params=[
        _x(), _y(), _by(),
        _p("yerr", "colopt", "Column with the Y error", group="data"),
        _p("xerr", "colopt", "Column with the X error", group="data"),
        _p("capsize", "int", "Cap size", default=4, min=0, max=12, step=1, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="bar", label="Bars", method="bar", help="Bars per category (or per X value).", params=[
        _x(), _y(), _by(),
        _p("stacked", "bool", "Stacked", default=False, group="opt"),
        _p("width", "float", "Bar width", default=0.6, min=0.1, max=1, step=0.05, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="hist", label="Histogram", method="hist", help="Distribution of one column.", params=[
        _p("column", "col", "Column", group="data"), _by(),
        _p("bins", "int", "Number of bins", default=12, min=2, max=200, step=1, group="opt"),
        _p("density", "bool", "Normalise (density)", default=False, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="boxplot", label="Box plot", method="boxplot", help="Box plot of numeric columns.", params=[
        _p("columns", "cols", "Columns", group="data", required=False, hint=_ALLNUM), _by(),
        _TITLE, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="violin", label="Violin", method="violin", help="Density of numeric columns.", params=[
        _p("columns", "cols", "Columns", group="data", required=False, hint=_ALLNUM), _by(),
        _TITLE, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="pairplot", label="Pair plot", method="pairplot", help="Matrix of scatter plots between columns.", params=[
        _p("columns", "cols", "Columns", group="data", required=False, hint=_ALLNUM),
        _by(), _PAL, _FIG]),
    dict(key="corr", label="Correlation", method="corr_heatmap", help="Heat map of the correlation matrix.", params=[
        _p("annot", "bool", "Show the values", default=True, group="opt"),
        _p("fmt", "text", "Value format", default=".2f", group="opt"),
        _TITLE, _CMAP, _FIG]),
    dict(key="fit", label="Fit", method="fit_plot", help="Polynomial fit with band and residuals.", params=[
        _x(), _p("y", "col", "Y axis", group="data"),
        _p("degree", "int", "Polynomial degree", default=1, min=1, max=12, step=1, group="opt"),
        _p("residuals", "bool", "Residuals panel", default=True, group="opt"),
        _p("band", "bool", "Confidence band", default=True, group="opt"),
        _p("show_stats", "bool", "Show parameters and statistics", default=True, group="opt"),
        _p("use_x_errors", "bool", "Take the X error into account", default=True, group="opt"),
        _p("n_sigma", "float", "Band width (σ)", default=1.0, min=0.5, max=5, step=0.5, group="opt"),
        _TITLE, _XL, _YL, _GRID, _FIG]),
    dict(key="residual", label="Residuals", method="residual_plot", help="Residuals of a linear fit.", params=[
        _x(), _p("y", "col", "Y axis", group="data"), _TITLE, _GRID, _FIG]),
    dict(key="phase", label="Phase space", method="phase_space", help="Position against momentum.", params=[
        _x("Position (x)"), _p("p", "col", "Momentum or velocity (p)", group="data"), _by(),
        _p("show_errors", "bool", "Show the uncertainties", default=True, group="opt"),
        _p("error_scale", "float", "Uncertainty scale", default=1.0, min=0.1, max=10, step=0.1, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="polar", label="Polar", method="polar_plot", help="Angle against radius, or angular histogram.", params=[
        _x("Angle (θ)", "theta"), _p("r", "colopt", "Radius (optional)", group="data"), _by(),
        _p("kind", "choice", "Type", default="line", group="opt",
           options=[("line", "Line"), ("scatter", "Points"), ("bar", "Bars")]),
        _p("degrees", "choice", "Angle unit", default="auto", cast="tri", group="opt",
           options=[("auto", "Detect"), ("true", "Degrees"), ("false", "Radians")]),
        _p("fill_area", "bool", "Fill", default=False, group="opt"),
        _p("close", "bool", "Close the curve", default=False, group="opt"),
        _TITLE, _GRID, _PAL, _LEG, _FIG]),
    dict(key="vector", label="Vector field", method="vector_field", help="Arrows (u, v) at every point (x, y).", params=[
        _x(), _p("y", "col", "Y axis", group="data"),
        _p("u", "col", "Component u", group="data"), _p("v", "col", "Component v", group="data"),
        _p("color_by_magnitude", "bool", "Colour by magnitude", default=False, group="opt"),
        _p("max_length", "float", "Maximum arrow length", default=0.12, min=0.02, max=0.4, step=0.01, group="opt"),
        _TITLE, _XL, _YL, _GRID, _FIG]),
    dict(key="scatter3d", label="3D scatter", method="scatter_3d", help="Cloud of points in three dimensions.", params=[
        _x(), _p("y", "col", "Y axis", group="data"), _p("z", "col", "Z axis", group="data"), _by(),
        _p("s", "int", "Point size", default=30, min=2, max=300, step=1, group="opt"),
        _p("alpha", "float", "Opacity", default=1.0, min=0.05, max=1, step=0.05, group="opt"),
        _TITLE, _XL, _YL, _ZL, _GRID, _PAL, _LEG, _FIG]),
    dict(key="surface", label="3D surface", method="surface_3d", help="Surface z = f(x, y).", params=[
        _x(), _p("y", "col", "Y axis", group="data"), _p("z", "col", "Z axis", group="data"),
        _p("alpha", "float", "Opacity", default=1.0, min=0.05, max=1, step=0.05, group="opt"),
        _TITLE, _XL, _YL, _ZL, _GRID, _CMAP, _FIG]),
    dict(key="energy", label="Energy levels", method="energy_levels", help="Level diagram, grouped and coloured.", params=[
        _p("energy", "col", "Energy", group="data"),
        _p("group", "colopt", "Group in columns by", group="data"),
        _p("color_by", "colopt", "Colour by", group="data"),
        _p("label", "colopt", "Label of each level", group="data"),
        _p("show_values", "bool", "Show the value of each level", default=False, group="opt"),
        _p("show_errors", "bool", "Show the uncertainties", default=True, group="opt"),
        _p("split_degenerate", "bool", "Split degenerate levels", default=True, group="opt"),
        _TITLE, _XL, _YL, _GRID, _PAL, _FIG]),
]
_CHARTS_BY_KEY = {c["key"]: c for c in CHARTS}


def _num_equal(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-12
    except (TypeError, ValueError):
        return a == b


def _build_kwargs(spec, values, columns):
    """Turns the form values into keyword arguments (only the ones that differ from the defaults)."""
    kwargs = {}
    for p in spec["params"]:
        name, kind = p["name"], p["kind"]
        raw = values.get(name)
        if kind in ("col", "colopt"):
            if raw in (None, ""):
                if kind == "col" and p.get("required", True):
                    raise ValueError(f"Choose a column for “{p['label']}”.")
                continue
            if raw not in columns:
                raise ValueError(f"Column “{raw}” no longer exists.")
            kwargs[name] = raw
        elif kind == "cols":
            lst = [c for c in (raw or [])]
            missing = [c for c in lst if c not in columns]
            if missing:
                raise ValueError(f"Column “{missing[0]}” no longer exists.")
            if not lst:
                if p.get("required", True):
                    raise ValueError(f"Choose at least one column for “{p['label']}”.")
                continue
            kwargs[name] = lst[0] if (p.get("single_as_str") and len(lst) == 1) else lst
        elif kind == "bool":
            if raw is not None and bool(raw) != p["default"]:
                kwargs[name] = bool(raw)
        elif kind in ("int", "float"):
            if raw in (None, ""):
                continue
            try:
                v = int(float(raw)) if kind == "int" else float(raw)
            except ValueError:
                raise ValueError(f"“{p['label']}” must be a number.")
            if not _num_equal(v, p["default"]):
                kwargs[name] = v
        elif kind == "text":
            if raw is not None and str(raw).strip() != "" and str(raw) != str(p.get("default", "")):
                kwargs[name] = str(raw)
        elif kind == "choice":
            if raw is None or raw == p["default"]:
                continue
            cast = p.get("cast")
            if cast == "tri":
                if raw == "true":
                    kwargs[name] = True
                elif raw == "false":
                    kwargs[name] = False
                # "auto" is the library's own default
            elif cast == "figsize":
                if raw:
                    w, h = raw.split("x")
                    kwargs[name] = (float(w), float(h))
            elif raw != "":
                kwargs[name] = raw
    return kwargs


def _py(v):
    """Python source of a simple value (for the 'show code' box)."""
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        inner = ", ".join(_py(i) for i in v)
        return f"[{inner}]" if isinstance(v, list) else f"({inner}{',' if len(v) == 1 else ''})"
    return repr(v)


# ======================================================================================
# Small helpers
# ======================================================================================

def _n(d):
    return int(d._length or 0)


def _kind(col):
    if isinstance(col, Quantity):
        return "num"
    a = np.asarray(col)
    if a.dtype == bool:
        return "bool"
    return "num" if np.issubdtype(a.dtype, np.number) else "cat"


def _plain(col):
    """Values of a column as a plain ndarray (in the active unit scheme)."""
    return np.asarray(_scheme_view(col).value) if isinstance(col, Quantity) else np.asarray(col)


def _fmt(v):
    if isinstance(v, (float, np.floating)):
        return "NaN" if np.isnan(v) else f"{v:.6g}"
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    return str(v)


def _g(v):
    return f"{v:.6g}"


def _ident(name, taken=()):
    base = re.sub(r"\W+", "_", str(name)).strip("_") or "datos"
    if base[0].isdigit():
        base = "d_" + base
    out, i = base, 2
    while out in taken:
        out, i = f"{base}_{i}", i + 1
    return out


def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def _rel_lum(c):
    ch = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(c)]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def _ink_on(bg, a, b):
    """Whichever of two style colours reads better on ``bg``."""
    def ratio(c):
        hi, lo = sorted((_rel_lum(bg), _rel_lum(c)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)
    return a if ratio(a) >= ratio(b) else b


def _theme():
    """Colours of the window: exactly the ones stored in the active ``Data`` style, unmodified.
    primary -> window, secondary -> accents, figure_facecolor -> boxes, facecolor -> stripes and
    hovers, grid_color -> borders, text_color -> text, error_color -> secondary text."""
    bg, accent = Data._primary_color, Data._secondary_color
    card, card2 = Data._figure_facecolor, Data._facecolor
    text, line, muted = Data._text_color, Data._grid_color, Data._error_color
    return dict(bg=bg, accent=accent, card=card, card2=card2, text=text, line=line, muted=muted,
                accent_ink=_ink_on(accent, text, card), head_ink=_ink_on(bg, text, card))


def _theme_css(t):
    return ";".join(f"--{k.replace('_', '-')}:{v}" for k, v in t.items())


def _fig_png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=min(float(fig.dpi), 170), facecolor=fig.get_facecolor(),
                bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _first_figure(out):
    items = out if isinstance(out, (tuple, list)) else [out]
    for it in items:
        if isinstance(it, Figure):
            return it
    return None


def _in_ipython():
    try:
        from IPython import get_ipython
        return get_ipython() is not None
    except Exception:
        return False


def _to_data(obj):
    if isinstance(obj, Data):
        return obj
    if isinstance(obj, pd.DataFrame) or isinstance(obj, pd.Series):
        return Data.from_pandas(obj)
    if isinstance(obj, dict):
        return Data(obj)
    if isinstance(obj, (str, os.PathLike)):
        try:
            from .load import load_data
            return load_data(str(obj))
        except ImportError:
            path = str(obj)
            return Data.from_pandas(pd.read_excel(path) if path.lower().endswith(("xls", "xlsx")) else pd.read_csv(path))
    raise TypeError(f"Cannot explore an object of type {type(obj).__name__}: use a Data, a DataFrame, "
                    "a dict or the path of a file.")


def _find_app_browser():
    """Chrome / Edge / Brave / Chromium, to open the explorer as a real app window (no tabs)."""
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
             "microsoft-edge-stable", "brave-browser", "chrome", "msedge"]
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    cands = []
    if sys.platform == "darwin":
        for a in ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"):
            cands.append(f"/Applications/{a}.app/Contents/MacOS/{a}")
    elif sys.platform.startswith("win"):
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            root = os.environ.get(env)
            if root:
                cands += [os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"),
                          os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(root, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")]
    return next((c for c in cands if os.path.exists(c)), None)


# ======================================================================================
# The explorer
# ======================================================================================

_SAFE_BACKENDS = {"agg", "cairo", "pdf", "pgf", "ps", "svg", "template"}
_EVAL_NAMES = ("sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sinh", "cosh", "tanh",
               "exp", "log", "log10", "log2", "sqrt", "cbrt")


class Explorer:
    """A running explorer session (returned by :func:`explore`).

    Attributes: ``url`` (address of the window), ``namespace`` (what the console sees).
    Methods: ``add(name, data)``, ``open()``, ``stop()``, ``wait()``.
    """

    def __init__(self, datasets, namespace=None, port=0, auto_close=True):
        self.token = secrets.token_urlsafe(18)
        self.lock = threading.RLock()
        self.records = {}
        self.active = None
        self.auto_close = auto_close
        self._stopped = False
        self._stop_lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._last_ping = None
        self._bye_at = None
        self._cache = {}

        self._style_snapshot = dict(
            name=Data._current_style, primary=Data._primary_color, secondary=Data._secondary_color,
            facecolor=Data._facecolor, figure_facecolor=Data._figure_facecolor, grid_color=Data._grid_color,
            text_color=Data._text_color, error_color=Data._error_color)
        cur = matplotlib.get_backend()
        self._old_backend = None if (cur.lower() in _SAFE_BACKENDS or "inline" in cur.lower()) else cur
        if self._old_backend:
            plt.switch_backend("Agg")

        self.ns = self._build_namespace(namespace or {})
        self._base_ids = {id(v) for v in self.ns.values() if isinstance(v, Data)}
        for name, d in datasets.items():
            self._register(name, d)
        self._push_ns()

        try:
            self.httpd = ThreadingHTTPServer(("127.0.0.1", port), self._make_handler())
        except Exception:
            self._restore_env()
            raise
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/?t={self.token}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True, name="elevenone-explorer").start()
        threading.Thread(target=self._watchdog, daemon=True, name="elevenone-explorer-watch").start()

    def __repr__(self):
        return f"<ElevenOne Explorer {'closed' if self._stopped else self.url}>"

    # ---------------------------------------------------------------- datasets
    def _register(self, name, data):
        name = _ident(name, self.records)
        data = _to_data(data)
        orig = data.copy()
        self.records[name] = dict(orig=orig, work=orig.copy(), filter=None, sort=None, asc=True, rev=0,
                                  touched=False)
        if self.active is None:
            self.active = name
        return name

    def add(self, name, data):
        """Adds a dataset to the open window."""
        with self.lock:
            name = self._register(name, data)
            self._push_ns()
        return name

    def _build_namespace(self, caller_ns):
        ns = {k: v for k, v in caller_ns.items() if not k.startswith("__")}
        pkg = None
        if __package__:
            try:
                pkg = importlib.import_module(__package__)
            except Exception:
                pkg = None
        if pkg is not None:
            for k, v in vars(pkg).items():
                if not k.startswith("_") and k not in ns:
                    ns[k] = v
            ns.setdefault("eo", pkg)
        ns.update(np=np, pd=pd, plt=plt, Data=Data, Quantity=Quantity)
        return ns

    def _push_ns(self):
        for name, rec in self.records.items():
            self.ns[name] = rec["work"]
        if self.active:
            self.ns["data"] = self.records[self.active]["work"]

    def _sync_from_ns(self):
        """Picks up datasets the console re-assigned or created."""
        for name, rec in self.records.items():
            v = self.ns.get(name)
            if isinstance(v, Data) and v is not rec["work"]:
                rec["work"], rec["touched"] = v, True
        d = self.ns.get("data")
        if self.active and isinstance(d, Data) and d is not self.records[self.active]["work"]:
            self.records[self.active]["work"] = d
            self.records[self.active]["touched"] = True
        known = {id(r["work"]) for r in self.records.values()}
        for k, v in list(self.ns.items()):
            if (isinstance(v, Data) and not k.startswith("_") and k != "data"
                    and id(v) not in known and id(v) not in self._base_ids and k not in self.records):
                self.records[k] = dict(orig=v.copy(), work=v, filter=None, sort=None, asc=True, rev=0, touched=True)
                known.add(id(v))
        for rec in self.records.values():
            rec["rev"] += 1
        self._push_ns()

    def _rec(self, name=None):
        name = name or self.active
        if name not in self.records:
            raise ValueError("No dataset is open: drop a CSV or Excel file onto the window.")
        return self.records[name]

    def _filtered(self, rec):
        key = ("f", id(rec["work"]), rec["rev"], rec["filter"])
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        d = rec["work"]
        if rec["filter"]:
            d = d.query(rec["filter"])
        if len(self._cache) > 12:
            self._cache.clear()
        self._cache[key] = d
        return d

    def _view(self, rec):
        d = self._filtered(rec)
        if rec["sort"] and rec["sort"] in d.dict and _n(d) > 1:
            key = ("v", id(rec["work"]), rec["rev"], rec["filter"], rec["sort"], rec["asc"])
            hit = self._cache.get(key)
            if hit is None:
                hit = d.sort_values(rec["sort"], ascending=rec["asc"])
                self._cache[key] = hit
            return hit
        return d

    # ---------------------------------------------------------------- api
    def _col_info(self, name, col):
        info = dict(name=name, kind=_kind(col), unit="", err=False)
        if isinstance(col, Quantity):
            info["unit"] = _scheme_view(col).unit.symbol
            info["err"] = bool(np.any(col.error != 0))
        return info

    def api_state(self, p):
        ds = []
        for name, rec in self.records.items():
            d = rec["work"]
            shown = _n(d)
            if name == self.active:
                try:
                    shown = _n(self._filtered(rec))
                except Exception:  # the filter no longer fits the data (e.g. a column was dropped)
                    rec["filter"] = None
            ds.append(dict(name=name, rows=_n(d), shown=shown, filter=rec["filter"] or "", sort=rec["sort"],
                           asc=rec["asc"], touched=rec["touched"],
                           cols=[self._col_info(c, v) for c, v in d.dict.items()]))
        return dict(datasets=ds, active=self.active, theme=_theme(), charts=CHARTS)

    def api_activate(self, p):
        self._rec(p["dataset"])
        self.active = p["dataset"]
        self._push_ns()
        return {}

    def api_view(self, p):
        rec = self._rec(p["dataset"])
        if "filter" in p:
            expr = (p["filter"] or "").strip() or None
            if expr:
                rec["work"].query(expr)  # raises a readable error if the expression is wrong
            rec["filter"] = expr
        if "sort_by" in p:
            rec["sort"], rec["asc"] = p["sort_by"] or None, bool(p.get("asc", True))
        rec["rev"] += 1
        return {}

    def api_rows(self, p):
        rec = self._rec(p["dataset"])
        view = self._view(rec)
        total, size = _n(view), max(1, min(int(p.get("size", 50)), 500))
        pages = max(1, -(-total // size))
        page = min(max(int(p.get("page", 0)), 0), pages - 1)
        a, b = page * size, min(total, (page + 1) * size)
        cols, data = [], []
        for name, col in view.dict.items():
            if isinstance(col, Quantity):
                q = _scheme_view(col)
                cols.append(dict(col=name, label=name, unit=q.unit.symbol, num=True, err=False))
                data.append([_fmt(v) for v in np.asarray(q.value)[a:b]])
                if np.any(q.error != 0):
                    cols.append(dict(col=name, label=f"{name}_err", unit=q.unit.symbol, num=True, err=True))
                    data.append([_fmt(v) for v in np.asarray(q.error)[a:b]])
            else:
                arr = np.asarray(col)
                cols.append(dict(col=name, label=name, unit="", num=_kind(col) == "num", err=False))
                data.append([_fmt(v) for v in arr[a:b]])
        rows = [list(r) for r in zip(*data)] if data else []
        return dict(columns=cols, rows=rows, start=a, total=total, pages=pages, page=page,
                    all=_n(rec["work"]), sort=rec["sort"], asc=rec["asc"])

    def api_column(self, p):
        rec = self._rec(p["dataset"])
        d = rec["work"]
        name = p["column"]
        if name not in d.dict:
            raise ValueError(f"Column “{name}” does not exist.")
        col = self._filtered(rec).dict[name]
        items = []
        if _kind(col) == "num":
            v = np.asarray(_plain(col), dtype=float)
            ok = v[np.isfinite(v)]
            unit = _scheme_view(col).unit.symbol if isinstance(col, Quantity) else ""
            items.append(["Values", f"{len(v)}" + (f" ({len(v) - len(ok)} empty)" if len(ok) != len(v) else "")])
            if len(ok):
                u = f" {unit}" if unit else ""
                items += [["Mean", _g(ok.mean()) + u],
                          ["Std. dev.", _g(ok.std(ddof=1) if len(ok) > 1 else 0.0) + u],
                          ["Minimum", _g(ok.min()) + u], ["Median", _g(np.median(ok)) + u],
                          ["Maximum", _g(ok.max()) + u]]
            if isinstance(col, Quantity) and np.any(col.error != 0):
                items.append(["Mean uncertainty", _g(float(np.mean(_scheme_view(col).error))) + (f" {unit}" if unit else "")])
        else:
            s = pd.Series(_plain(col).astype(str))
            vc = s.value_counts()
            items.append(["Values", f"{len(s)}"])
            items.append(["Distinct", f"{len(vc)}"])
            for k, c in vc.head(5).items():
                items.append([f"“{k}”", f"{c}"])
        return dict(items=items)

    def api_summary(self, p):
        rec = self._rec(p["dataset"])
        d = self._filtered(rec)
        out = dict(rows=_n(d), cols=len(d.dict), describe=None, corr=None)
        try:
            df = d.describe().df
            out["describe"] = dict(columns=[str(c) for c in df.columns], index=[str(i) for i in df.index],
                                   values=[[str(v) for v in row] for row in df.to_numpy()])
        except Exception:
            pass
        try:
            cm = d.corr()
            if cm.shape[0] >= 2:
                out["corr"] = dict(labels=[str(c) for c in cm.columns],
                                   matrix=[[(float(v) if np.isfinite(v) else None) for v in row] for row in cm.to_numpy()])
        except Exception:
            pass
        return out

    def _eval_column(self, d, expr):
        errs = []
        for mode in ("units", "plain"):
            if mode == "units":
                funcs = {n: getattr(_unit_mod, n) for n in _EVAL_NAMES if hasattr(_unit_mod, n)}
                local = dict(d.dict)
            else:
                funcs = {n: getattr(np, n) for n in _EVAL_NAMES if hasattr(np, n)}
                funcs.update(asin=np.arcsin, acos=np.arccos, atan=np.arctan, atan2=np.arctan2, cbrt=np.cbrt)
                local = {k: _plain(v) for k, v in d.dict.items()}
            units = {k: v for k, v in self.ns.items() if isinstance(v, Unit) and not k.startswith("_")}
            glob = {"np": np, "col": lambda n, _l=local: _l[n], **units, **funcs}
            try:
                return eval(expr, glob, local)
            except Exception as e:  # noqa: BLE001
                errs.append(e)
        e = errs[0] if isinstance(errs[0], (NameError, SyntaxError)) else errs[-1]
        raise ValueError(f"Could not evaluate “{expr}”: {e}")

    def api_addcol(self, p):
        rec = self._rec(p["dataset"])
        name, expr = (p.get("name") or "").strip(), (p.get("expr") or "").strip()
        if not name or not expr:
            raise ValueError("Enter the column name and the expression that computes it.")
        d = rec["work"]
        d[name] = self._eval_column(d, expr)
        rec["rev"] += 1
        rec["touched"] = True
        self._push_ns()
        return {}

    def api_dropcol(self, p):
        rec = self._rec(p["dataset"])
        del rec["work"][p["column"]]
        if rec["sort"] == p["column"]:
            rec["sort"] = None
        rec["rev"] += 1
        rec["touched"] = True
        return {}

    def api_renamecol(self, p):
        rec = self._rec(p["dataset"])
        old, new = p["column"], (p.get("new") or "").strip()
        if not new:
            raise ValueError("The name cannot be empty.")
        if new != old and new in rec["work"].dict:
            raise ValueError(f"A column named “{new}” already exists.")
        rec["work"] = rec["work"].rename({old: new})
        if rec["sort"] == old:
            rec["sort"] = new
        rec["rev"] += 1
        rec["touched"] = True
        self._push_ns()
        return {}

    def api_reset(self, p):
        rec = self._rec(p["dataset"])
        rec.update(work=rec["orig"].copy(), filter=None, sort=None, asc=True, touched=False)
        rec["rev"] += 1
        self._push_ns()
        return {}

    def api_plot(self, p):
        rec = self._rec(p["dataset"])
        spec = _CHARTS_BY_KEY.get(p["kind"])
        if spec is None:
            raise ValueError("Unknown chart type.")
        d = self._filtered(rec)
        if _n(d) == 0:
            raise ValueError("There are no rows to draw (does the filter leave the data empty?).")
        kwargs = _build_kwargs(spec, p.get("params") or {}, list(d.dict.keys()))
        before = set(plt.get_fignums())
        figs = []
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                out = getattr(d, spec["method"])(**kwargs)
            fig = _first_figure(out)
            new = [plt.figure(n) for n in plt.get_fignums() if n not in before]
            figs = new + ([fig] if fig is not None and fig not in new else [])
            target = fig if fig is not None else (new[-1] if new else None)
            if target is None:
                raise ValueError("The plot did not produce any figure.")
            png = _fig_png(target)
        finally:
            for f in figs:
                plt.close(f)
            for n in set(plt.get_fignums()) - before:
                plt.close(n)
        notes = list(dict.fromkeys(str(w.message).strip() for w in caught if str(w.message).strip()))[:3]
        var = p["dataset"] if p["dataset"].isidentifier() else "data"
        lines = []
        src = var
        if rec["filter"]:
            lines.append(f"subset = {var}.query({_py(rec['filter'])})")
            src = "subset"
        args = ", ".join(f"{k}={_py(v)}" for k, v in kwargs.items())
        lines.append(f"fig, ax = {src}.{spec['method']}({args})" if spec["key"] != "fit"
                     else f"fig, axes = {src}.{spec['method']}({args})")
        return dict(png=png, code="\n".join(lines), notes=notes, title=spec["label"])

    def api_exec(self, p):
        code = p.get("code") or ""
        res = dict(stdout="", result_html=None, result_text=None, error=None, figures=[])
        buf = io.StringIO()
        before = set(plt.get_fignums())
        old_show = plt.show
        plt.show = lambda *a, **k: None
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                tree = ast.parse(code, "<explorer>", "exec")
                last = None
                if tree.body and isinstance(tree.body[-1], ast.Expr):
                    last = ast.Expression(tree.body.pop().value)
                exec(compile(tree, "<explorer>", "exec"), self.ns)
                if last is not None:
                    val = eval(compile(last, "<explorer>", "eval"), self.ns)
                    if val is not None:
                        self.ns["_"] = val
                        if not (isinstance(val, tuple) and val and isinstance(val[0], Figure)) \
                                and not isinstance(val, Figure):
                            rh = getattr(val, "_repr_html_", None)
                            html_repr = None
                            if callable(rh):
                                try:
                                    html_repr = rh()
                                except Exception:
                                    html_repr = None
                            if isinstance(html_repr, str):
                                res["result_html"] = html_repr
                            else:
                                res["result_text"] = repr(val)[:20000]
        except SystemExit:
            res["error"] = "SystemExit ignored: the console cannot close Python."
        except BaseException as e:  # noqa: BLE001
            tb = e.__traceback__.tb_next if e.__traceback__ and e.__traceback__.tb_next else e.__traceback__
            res["error"] = "".join(traceback.format_exception(type(e), e, tb)).rstrip()
        finally:
            plt.show = old_show
        res["stdout"] = buf.getvalue()[-60000:]
        for n in [n for n in plt.get_fignums() if n not in before]:
            fig = plt.figure(n)
            try:
                res["figures"].append(_fig_png(fig))
            except Exception:
                pass
            plt.close(fig)
        self._sync_from_ns()
        return res

    def api_upload(self, name, body):
        stem, ext = os.path.splitext(os.path.basename(name or "datos"))
        ext = ext.lower()
        bio = io.BytesIO(body)
        if ext in (".xls", ".xlsx", ".xlsm"):
            df = pd.read_excel(bio)
        elif ext == ".json":
            df = pd.read_json(bio)
        elif ext == ".parquet":
            df = pd.read_parquet(bio)
        else:
            df = pd.read_csv(bio, sep=None, engine="python")
        name = self._register(stem, Data.from_pandas(df))
        self.active = name
        self._push_ns()
        return dict(name=name)

    def api_shutdown(self, p):
        threading.Thread(target=self.stop, daemon=True).start()
        return {}

    # ---------------------------------------------------------------- http
    def _make_handler(self):
        ex = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "ElevenOneExplorer"

            def log_message(self, *a):
                pass

            def _host_ok(self):
                host = (self.headers.get("Host") or "").lower()
                if host not in (f"127.0.0.1:{ex.port}", f"localhost:{ex.port}"):
                    return False
                origin = self.headers.get("Origin")
                if origin:
                    return urlparse(origin).netloc.lower() in (f"127.0.0.1:{ex.port}", f"localhost:{ex.port}")
                return True

            def _send(self, code, body, ctype="application/json; charset=utf-8"):
                if isinstance(body, str):
                    body = body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            def _json(self, code, obj):
                self._send(code, json.dumps(obj, default=_json_default, ensure_ascii=False))

            def do_GET(self):
                u = urlparse(self.path)
                if not self._host_ok():
                    return self._send(403, "forbidden", "text/plain")
                if u.path == "/":
                    if parse_qs(u.query).get("t", [""])[0] != ex.token:
                        return self._send(403, "Missing session token: open the address printed by explore().", "text/plain; charset=utf-8")
                    page = (_PAGE.replace("__THEME__", _theme_css(_theme()))
                            .replace("__LOGO__", LOGO_URL))
                    return self._send(200, page, "text/html; charset=utf-8")
                if u.path == "/favicon.ico":
                    return self._send(204, b"", "image/x-icon")
                self._send(404, "not found", "text/plain")

            def do_POST(self):
                u = urlparse(self.path)
                if not self._host_ok():
                    return self._send(403, "forbidden", "text/plain")
                q = parse_qs(u.query)
                tok = self.headers.get("X-Token") or q.get("t", [""])[0]
                if not secrets.compare_digest(tok or "", ex.token):
                    return self._json(403, {"error": "Invalid session."})
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                name = u.path[len("/api/"):] if u.path.startswith("/api/") else ""
                try:
                    if name == "ping":
                        ex._last_ping, ex._bye_at = time.time(), None
                        return self._json(200, {"ok": True})
                    if name == "bye":
                        ex._bye_at = time.time() + 8
                        return self._json(200, {"ok": True})
                    with ex.lock:
                        if name == "upload":
                            out = ex.api_upload(q.get("name", ["datos"])[0], raw)
                        else:
                            fn = getattr(ex, "api_" + name, None)
                            if fn is None or name == "upload":
                                return self._json(404, {"error": "Unknown operation."})
                            out = fn(json.loads(raw.decode("utf-8")) if raw else {})
                    self._json(200, out)
                except Exception as e:  # noqa: BLE001
                    msg = str(e).strip().strip("'\"") or type(e).__name__
                    if isinstance(e, KeyError):
                        msg = f"“{msg}” not found."
                    self._json(400, {"error": msg})

        return Handler

    # ---------------------------------------------------------------- life cycle
    def _watchdog(self):
        while not self._stop_evt.wait(1.0):
            now = time.time()
            if self._bye_at and now > self._bye_at:
                break
            if self.auto_close and self._last_ping and now - self._last_ping > 240:
                break
        self.stop()

    def open(self, window=True):
        """Opens the window: a chromeless app window if Chrome/Edge/Brave is installed, otherwise
        a normal browser tab. Returns True if something was opened."""
        if window:
            exe = _find_app_browser()
            if exe:
                try:
                    subprocess.Popen([exe, f"--app={self.url}", "--window-size=1500,940", "--new-window"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True
                except Exception:
                    pass
        try:
            return bool(webbrowser.open(self.url))
        except Exception:
            return False

    def wait(self):
        """Blocks until the window is closed (Ctrl+C also closes it)."""
        try:
            while not self._stop_evt.wait(0.3):
                pass
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        """Closes the session and restores the style / backend that were active before."""
        with self._stop_lock:
            if self._stopped:
                return
            self._stopped = True
        self._stop_evt.set()
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass
        self._restore_env()
        print("ElevenOne Explorer closed.")

    def _restore_env(self):
        try:
            snap = dict(self._style_snapshot)
            Data.set_style(snap.pop("name"), **snap)
        except Exception:
            pass
        if self._old_backend:
            try:
                plt.switch_backend(self._old_backend)
            except Exception:
                pass


def _discover(ns):
    """Every public ``Data`` variable of a namespace, as {name: Data} (without duplicates)."""
    out, seen = {}, set()
    for k, v in ns.items():
        if isinstance(v, Data) and not k.startswith("_") and id(v) not in seen:
            out[k] = v
            seen.add(id(v))
    return out


def explore(*datasets, inline=False, window=None, height=860, block=None, port=0, auto_close=True,
            inherit_namespace=True, _stack=1, **named):
    """Opens the interactive explorer window.

    Parameters
    ----------
    *datasets, **named :
        ``Data`` objects (also DataFrames, dicts or file paths). Positional ones are named after
        your variables; keyword ones use the name you give (``explore(run1=d1, run2=d2)``). With
        nothing, every ``Data`` found in the calling namespace is opened.
    inline : bool
        In Jupyter, embeds the explorer in the output of the cell instead of opening a window.
    window : bool, optional
        Open a window now. Default: yes, unless ``inline=True``.
    height : int
        Height (px) of the embedded view when ``inline=True``.
    block : bool, optional
        Wait until the window is closed. Default: only when running a plain script.
    port : int
        Port to listen on (0 = any free one). Always bound to 127.0.0.1.
    auto_close : bool
        Stop the server by itself some minutes after the window disappears.
    inherit_namespace : bool
        Let the console see the variables of the code that called ``explore``.

    Returns
    -------
    Explorer
        With ``.url``, ``.add(name, data)``, ``.open()``, ``.stop()`` and ``.wait()``.
    """
    try:
        frame = sys._getframe(_stack)
        caller = {**frame.f_globals, **frame.f_locals}
    except Exception:
        caller = {}
    found = {}
    for obj in datasets:
        name = next((k for k, v in caller.items() if v is obj and not k.startswith("_")), None)
        found[_ident(name or "datos", found)] = obj
    for k, v in named.items():
        found[_ident(k, found)] = v
    if not found:
        found = _discover(caller)
    session = Explorer(found, namespace=caller if inherit_namespace else None, port=port, auto_close=auto_close)

    print(f"ElevenOne Explorer: {session.url}")
    if inline:
        try:
            from IPython.display import IFrame, display
            display(IFrame(session.url, width="100%", height=height, extras=['allowfullscreen']))
        except Exception:
            print("(could not embed it: open the address above in your browser)")
    if window if window is not None else not inline:
        if not session.open():
            print("Could not open a window: copy the address above into your browser.")
    if block is None:
        block = not _in_ipython() and not hasattr(sys, "ps1")
    if block:
        session.wait()
    return session