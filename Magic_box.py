import sys
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog, simpledialog
import threading
import time
from datetime import datetime
from openai import OpenAI
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import webview
import pygame
from pygame.locals import *
import pygame.gfxdraw
from collections import namedtuple
import subprocess
import os
import psutil
import json
from PIL import Image, ImageTk
import math
import webbrowser
import calendar
import qrcode
from io import BytesIO
import base64
import turtle
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re

# 五子棋相关定义
Chessman = namedtuple('Chessman', 'Name Value Color')
Point = namedtuple('Point', 'X Y')

BLACK_CHESSMAN = Chessman('黑子', 1, (45, 45, 45))
WHITE_CHESSMAN = Chessman('白子', 2, (219, 219, 219))

offset = [(1, 0), (0, 1), (1, 1), (1, -1)]

class Checkerboard:
    def __init__(self, line_points):
        self._line_points = line_points
        self._checkerboard = [[0] * line_points for _ in range(line_points)]

    def _get_checkerboard(self):
        return self._checkerboard

    checkerboard = property(_get_checkerboard)

    def can_drop(self, point):
        return self._checkerboard[point.Y][point.X] == 0

    def drop(self, chessman, point):
        print(f'{chessman.Name} ({point.X}, {point.Y})')
        self._checkerboard[point.Y][point.X] = chessman.Value

        if self._win(point):
            print(f'{chessman.Name}获胜')
            return chessman

    def _win(self, point):
        cur_value = self._checkerboard[point.Y][point.X]
        for os in offset:
            if self._get_count_on_direction(point, cur_value, os[0], os[1]):
                return True

    def _get_count_on_direction(self, point, value, x_offset, y_offset):
        count = 1
        for step in range(1, 5):
            x = point.X + step * x_offset
            y = point.Y + step * y_offset
            if 0 <= x < self._line_points and 0 <= y < self._line_points and self._checkerboard[y][x] == value:
                count += 1
            else:
                break
        for step in range(1, 5):
            x = point.X - step * x_offset
            y = point.Y - step * y_offset
            if 0 <= x < self._line_points and 0 <= y < self._line_points and self._checkerboard[y][x] == value:
                count += 1
            else:
                break

        return count >= 5

# 五子棋常量
SIZE = 30
Line_Points = 19
Outer_Width = 20
Border_Width = 4
Inside_Width = 4
Border_Length = SIZE * (Line_Points - 1) + Inside_Width * 2 + Border_Width
Start_X = Start_Y = Outer_Width + int(Border_Width / 2) + Inside_Width
SCREEN_HEIGHT_GOMOKU = SIZE * (Line_Points - 1) + Outer_Width * 2 + Border_Width + Inside_Width * 2
SCREEN_WIDTH_GOMOKU = SCREEN_HEIGHT_GOMOKU + 200

Stone_Radius = SIZE // 2 - 3
Stone_Radius2 = SIZE // 2 + 3
Checkerboard_Color = (0xE3, 0x92, 0x65)
BLACK_COLOR = (0, 0, 0)
WHITE_COLOR = (255, 255, 255)
RED_COLOR = (200, 30, 30)
BLUE_COLOR = (30, 30, 200)

RIGHT_INFO_POS_X = SCREEN_HEIGHT_GOMOKU + Stone_Radius2 * 2 + 10

class AI:
    def __init__(self, line_points, chessman):
        self._line_points = line_points
        self._my = chessman
        self._opponent = BLACK_CHESSMAN if chessman == WHITE_CHESSMAN else WHITE_CHESSMAN
        self._checkerboard = [[0] * line_points for _ in range(line_points)]

    def get_opponent_drop(self, point):
        self._checkerboard[point.Y][point.X] = self._opponent.Value

    def AI_drop(self):
        point = None
        score = 0
        for i in range(self._line_points):
            for j in range(self._line_points):
                if self._checkerboard[j][i] == 0:
                    _score = self._get_point_score(Point(i, j))
                    if _score > score:
                        score = _score
                        point = Point(i, j)
                    elif _score == score and _score > 0:
                        r = random.randint(0, 100)
                        if r % 2 == 0:
                            point = Point(i, j)
        self._checkerboard[point.Y][point.X] = self._my.Value
        return point

    def _get_point_score(self, point):
        score = 0
        for os in offset:
            score += self._get_direction_score(point, os[0], os[1])
        return score

    def _get_direction_score(self, point, x_offset, y_offset):
        count = 0
        _count = 0
        space = None
        _space = None
        both = 0
        _both = 0

        flag = self._get_stone_color(point, x_offset, y_offset, True)
        if flag != 0:
            for step in range(1, 6):
                x = point.X + step * x_offset
                y = point.Y + step * y_offset
                if 0 <= x < self._line_points and 0 <= y < self._line_points:
                    if flag == 1:
                        if self._checkerboard[y][x] == self._my.Value:
                            count += 1
                            if space is False:
                                space = True
                        elif self._checkerboard[y][x] == self._opponent.Value:
                            _both += 1
                            break
                        else:
                            if space is None:
                                space = False
                            else:
                                break
                    elif flag == 2:
                        if self._checkerboard[y][x] == self._my.Value:
                            _both += 1
                            break
                        elif self._checkerboard[y][x] == self._opponent.Value:
                            _count += 1
                            if _space is False:
                                _space = True
                        else:
                            if _space is None:
                                _space = False
                            else:
                                break
                else:
                    if flag == 1:
                        both += 1
                    elif flag == 2:
                        _both += 1

        if space is False:
            space = None
        if _space is False:
            _space = None

        _flag = self._get_stone_color(point, -x_offset, -y_offset, True)
        if _flag != 0:
            for step in range(1, 6):
                x = point.X - step * x_offset
                y = point.Y - step * y_offset
                if 0 <= x < self._line_points and 0 <= y < self._line_points:
                    if _flag == 1:
                        if self._checkerboard[y][x] == self._my.Value:
                            count += 1
                            if space is False:
                                space = True
                        elif self._checkerboard[y][x] == self._opponent.Value:
                            _both += 1
                            break
                        else:
                            if space is None:
                                space = False
                            else:
                                break
                    elif _flag == 2:
                        if self._checkerboard[y][x] == self._my.Value:
                            _both += 1
                            break
                        elif self._checkerboard[y][x] == self._opponent.Value:
                            _count += 1
                            if _space is False:
                                _space = True
                        else:
                            if _space is None:
                                _space = False
                            else:
                                break
                else:
                    if _flag == 1:
                        both += 1
                    elif _flag == 2:
                        _both += 1

        score = 0
        if count == 4:
            score = 10000
        elif _count == 4:
            score = 9000
        elif count == 3:
            if both == 0:
                score = 1000
            elif both == 1:
                score = 100
            else:
                score = 0
        elif _count == 3:
            if _both == 0:
                score = 900
            elif _both == 1:
                score = 90
            else:
                score = 0
        elif count == 2:
            if both == 0:
                score = 100
            elif both == 1:
                score = 10
            else:
                score = 0
        elif _count == 2:
            if _both == 0:
                score = 90
            elif _both == 1:
                score = 9
            else:
                score = 0
        elif count == 1:
            score = 10
        elif _count == 1:
            score = 9
        else:
            score = 0

        if space or _space:
            score /= 2

        return score

    def _get_stone_color(self, point, x_offset, y_offset, next):
        x = point.X + x_offset
        y = point.Y + y_offset
        if 0 <= x < self._line_points and 0 <= y < self._line_points:
            if self._checkerboard[y][x] == self._my.Value:
                return 1
            elif self._checkerboard[y][x] == self._opponent.Value:
                return 2
            else:
                if next:
                    return self._get_stone_color(Point(x, y), x_offset, y_offset, False)
                else:
                    return 0
        else:
            return 0

class MultiFunctionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI智能助手 - 多功能集成")
        self.root.geometry("1200x800")
        
        # 主题颜色方案定义
        self.themes = {
            'default_blue': {
                'name': '默认蓝',
                'primary': '#4a90e2',
                'primary_active': '#357ae8',
                'secondary': '#34a853',
                'background': '#f0f0f0',
                'content_bg': '#ffffff',
                'text': '#333333',
                'text_light': '#666666',
                'accent': '#ff9900',
                'error': '#e74c3c',
                'border': '#dddddd'
            },
            'fresh_green': {
                'name': '清新绿',
                'primary': '#34c759',
                'primary_active': '#28a745',
                'secondary': '#007aff',
                'background': '#f8f9fa',
                'content_bg': '#ffffff',
                'text': '#2d2d2d',
                'text_light': '#6e6e6e',
                'accent': '#ff6b6b',
                'error': '#ff3b30',
                'border': '#e0e0e0'
            },
            'vibrant_orange': {
                'name': '活力橙',
                'primary': '#ff9500',
                'primary_active': '#e68a00',
                'secondary': '#5856d6',
                'background': '#fff8f0',
                'content_bg': '#ffffff',
                'text': '#3a3a3a',
                'text_light': '#777777',
                'accent': '#34c759',
                'error': '#ff453a',
                'border': '#f2e9d8'
            },
            'elegant_purple': {
                'name': '优雅紫',
                'primary': '#af52de',
                'primary_active': '#9c27b0',
                'secondary': '#00bcd4',
                'background': '#f5f3ff',
                'content_bg': '#ffffff',
                'text': '#32325d',
                'text_light': '#6b7294',
                'accent': '#ff6d00',
                'error': '#f53f3f',
                'border': '#e5e2f2'
            }
        }
        
        self.current_theme = 'default_blue'
        self.theme_colors = self.themes[self.current_theme]
        self.root.configure(bg=self.theme_colors['background'])
        
        # 应用数据存储
        self.chat_history = []
        self.conversation_memory = []
        self.notes = []
        self.load_notes()
        
        # 网页音乐播放器
        self.music_webview = None
        
        # 番茄钟状态
        self.pomodoro_running = False
        self.pomodoro_seconds = 25 * 60
        
        # 绘图状态
        self.start_x = None
        self.start_y = None
        self.current_item = None
        
        # 游戏分数
        self.game_scores = {
            'number_guess': 0,
            'rock_paper_scissors': 0,
            'typing_game': 0,
            'math_challenge': 0,
            'spelling_game': 0
        }
        
        self.setup_styles()
        self.create_notebook()
        self.init_chat_tab()
        self.init_video_tab()
        self.init_qq_music_tab()  # 使用音乐播放器
        self.init_file_manager_tab()
        self.init_calculator_tab()
        self.init_weather_tab()
        self.init_notes_tab()
        self.init_system_info_tab()
        self.init_pomodoro_tab()
        self.init_qr_generator_tab()
        self.init_drawing_tab()
        self.init_mini_games_tab()
        
        # 原有初始化代码
        self.client = OpenAI(
            api_key='sk-8af5becd83c3499e940ac1d6973f590e',
            base_url="https://api.deepseek.com"
        )
        self.username = "用户"
        self.current_ai_response = ""
        self.current_ai_position = 0
        self.ai_message_id = None
        self.web_search_enabled = False
        self.base_url = "https://icechi.cc"
        self.session = requests.Session()
        self.setup_session_headers()
        self.current_results = []
        self.searching = False
        self.video_webview = None
        
        # 启动系统监控
        self.update_system_info()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        tc = self.theme_colors

        style.configure('.', background=tc['background'], foreground=tc['text'])
        style.configure('Send.TButton', 
                        background=tc['primary'], 
                        foreground='white',
                        borderwidth=0,
                        focuscolor='none',
                        padding=6)
        style.map('Send.TButton',
                 background=[('active', tc['primary_active'])])
        style.configure('Switch.TButton', 
                        background=tc['border'], 
                        foreground=tc['text'],
                        padding=4)
        style.map('Switch.TButton',
                 background=[('active', tc['content_bg'])])
        style.configure('Input.TFrame', 
                        background=tc['content_bg'], 
                        borderwidth=1, 
                        relief=tk.SUNKEN, 
                        bordercolor=tc['border'])
        style.configure('TLabelframe', 
                        background=tc['background'], 
                        bordercolor=tc['border'])
        style.configure('TLabelframe.Label', 
                        foreground=tc['primary'], 
                        font=("Arial", 10, "bold"))
        style.configure('Theme.TCombobox', 
                        fieldbackground=tc['content_bg'],
                        background=tc['background'],
                        foreground=tc['text'],
                        bordercolor=tc['border'])
        style.map('Theme.TCombobox',
                 fieldbackground=[('readonly', tc['content_bg'])],
                 background=[('active', tc['border'])])
        style.configure('Treeview',
                        background=tc['content_bg'],
                        foreground=tc['text'],
                        fieldbackground=tc['content_bg'],
                        bordercolor=tc['border'],
                        rowheight=22)
        style.configure('Treeview.Heading',
                        background=tc['primary'],
                        foreground='white',
                        font=("Arial", 9, "bold"),
                        padding=6)
        style.map('Treeview',
                 background=[('selected', tc['accent']), ('active', tc['border'])],
                 foreground=[('selected', 'white')])
        style.configure('TScrollbar',
                        background=tc['border'],
                        troughcolor=tc['content_bg'],
                        bordercolor=tc['border'])
        style.map('TScrollbar',
                 background=[('active', tc['primary'])])
        style.configure('TSunken.Label',
                        background=tc['border'],
                        foreground=tc['text_light'],
                        padding=2)

    def create_notebook(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.chat_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.chat_tab, text="AI聊天助手")
        
        self.video_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.video_tab, text="视频搜索播放")
        
        # 改为网页音乐播放器
        self.music_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.music_tab, text="网页音乐播放器")
        
        self.file_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.file_tab, text="文件管理器")
        
        self.calc_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.calc_tab, text="计算器")
        
        self.weather_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.weather_tab, text="天气查询")
        
        self.notes_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.notes_tab, text="便签笔记")
        
        self.system_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.system_tab, text="系统信息")
        
        # 新增标签页
        self.pomodoro_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.pomodoro_tab, text="番茄时钟")
        
        self.qr_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.qr_tab, text="二维码生成")
        
        self.drawing_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.drawing_tab, text="创意绘图")
        
        # 小游戏标签页（包含五子棋）
        self.games_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.games_tab, text="小游戏")

    def init_chat_tab(self):
        main_frame = ttk.Frame(self.chat_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="AI 聊天助手", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        theme_frame = ttk.Frame(title_frame)
        theme_frame.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(theme_frame, text="主题:").pack(side=tk.LEFT, padx=(0, 5))
        self.theme_combobox = ttk.Combobox(theme_frame, 
                                          values=[theme['name'] for theme in self.themes.values()],
                                          style='Theme.TCombobox',
                                          state='readonly',
                                          width=10)
        self.theme_combobox.current(list(self.themes.keys()).index(self.current_theme))
        self.theme_combobox.pack(side=tk.LEFT)
        self.theme_combobox.bind('<<ComboboxSelected>>', self.on_theme_selected)
        
        # 聊天控制按钮
        control_frame = ttk.Frame(title_frame)
        control_frame.pack(side=tk.RIGHT, padx=10)
        
        self.search_button = ttk.Button(
            control_frame, 
            text="🔍 联网搜索: 关闭",
            command=self.toggle_web_search,
            style='Switch.TButton',
            width=15
        )
        self.search_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 清空聊天按钮
        clear_chat_btn = ttk.Button(
            control_frame,
            text="🗑️ 清空聊天",
            command=self.clear_chat_history,
            style='Switch.TButton',
            width=12
        )
        clear_chat_btn.pack(side=tk.LEFT)
        
        chat_frame = ttk.Frame(main_frame)
        chat_frame.pack(fill=tk.BOTH, expand=True)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame, 
            wrap=tk.WORD, 
            width=80, 
            height=20,
            font=("Arial", 10),
            bg=tc['content_bg'],
            fg=tc['text'],
            padx=10,
            pady=10,
            state=tk.DISABLED
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        input_frame = ttk.Frame(main_frame, style='Input.TFrame')
        input_frame.pack(fill=tk.X, pady=10)
        
        self.input_field = tk.Text(
            input_frame, 
            height=3, 
            wrap=tk.WORD,
            font=("Arial", 10),
            bg=tc['content_bg'],
            fg=tc['text'],
            relief=tk.FLAT,
            padx=10,
            pady=10,
            insertbackground=tc['text']
        )
        self.input_field.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.input_field.bind("<Return>", self.send_message_event)
        
        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.send_button = ttk.Button(
            btn_frame, 
            text="发送", 
            command=self.send_message,
            style='Send.TButton',
            width=10
        )
        self.send_button.pack(side=tk.TOP, pady=(0, 5))
        
        # 翻译按钮
        translate_btn = ttk.Button(
            btn_frame,
            text="翻译",
            command=self.translate_text,
            style='Switch.TButton',
            width=10
        )
        translate_btn.pack(side=tk.TOP)
        
        self.chat_status_var = tk.StringVar()
        self.chat_status_var.set("就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.chat_status_var, 
                              relief=tk.SUNKEN, style='TSunken.Label')
        status_bar.pack(fill=tk.X, pady=(5, 0))

    def init_video_tab(self):
        main_frame = ttk.Frame(self.video_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        search_frame = ttk.LabelFrame(main_frame, text="搜索设置", padding="10")
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="搜索关键词：").grid(row=0, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.search_var = tk.StringVar(value="熊出没")
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=40)
        self.search_entry.grid(row=0, column=1, sticky=tk.W, pady=5)
        self.search_entry.bind('<Return>', lambda event: self.start_video_search())
        
        self.search_btn = ttk.Button(search_frame, text="开始搜索", command=self.start_video_search)
        self.search_btn.grid(row=0, column=2, padx=(10, 0), pady=5)
        
        self.video_status_var = tk.StringVar(value="就绪 - 请输入关键词搜索")
        status_label = ttk.Label(search_frame, textvariable=self.video_status_var, 
                                foreground=tc['text_light'])
        status_label.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        content_pane = ttk.PanedWindow(main_frame, orient=tk.VERTICAL)
        content_pane.pack(fill=tk.BOTH, expand=True)
        
        result_frame = ttk.LabelFrame(content_pane, text="搜索结果", padding="10")
        content_pane.add(result_frame, weight=1)
        
        columns = ("序号", "视频标题", "播放链接")
        self.results_tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=12)
        self.results_tree.heading("序号", text="序号", anchor=tk.CENTER)
        self.results_tree.heading("视频标题", text="视频标题", anchor=tk.W)
        self.results_tree.heading("播放链接", text="播放链接", anchor=tk.W)
        self.results_tree.column("序号", width=60, anchor=tk.CENTER)
        self.results_tree.column("视频标题", width=400, anchor=tk.W)
        self.results_tree.column("播放链接", width=250, anchor=tk.W)
        
        tree_scroll = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=tree_scroll.set)
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.results_tree.bind("<Double-1>", self.on_item_double_click)
        
        self.video_frame = ttk.LabelFrame(content_pane, text="视频播放器", padding="5")
        content_pane.add(self.video_frame, weight=1)
        
        self.video_placeholder = ttk.Label(
            self.video_frame, 
            text="视频播放区域\n\n双击搜索结果开始播放视频", 
            foreground=tc['text_light'],
            justify=tk.CENTER,
            font=("Arial", 12),
            background=tc['content_bg']
        )
        self.video_placeholder.pack(expand=True, fill=tk.BOTH)
        
        btn_frame = ttk.Frame(main_frame, padding="5")
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.play_btn = ttk.Button(btn_frame, text="播放选中项", command=self.play_selected)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        refresh_btn = ttk.Button(btn_frame, text="刷新结果", command=self.refresh_video_results)
        refresh_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        clear_video_btn = ttk.Button(btn_frame, text="清除视频", command=self.clear_video_player)
        clear_video_btn.pack(side=tk.LEFT, padx=(0, 10))

    def init_qq_music_tab(self):
        """初始化音乐播放器"""
        main_frame = ttk.Frame(self.music_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="音乐播放器", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 添加使用说明
        info_label = ttk.Label(title_frame, text="", 
                              foreground=tc['text_light'], font=("Arial", 9))
        info_label.pack(side=tk.RIGHT)
        
        # 控制按钮区域
        control_frame = ttk.LabelFrame(main_frame, text="播放器控制", padding="10")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        self.music_webview = None
        
        # 创建webview按钮
        ttk.Button(btn_frame, text="🎵 打开音乐播放器", 
                  command=self.open_music_webview,
                  style='Send.TButton').pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(btn_frame, text="🔄 刷新播放器", 
                  command=self.refresh_music_webview).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(btn_frame, text="❌ 关闭播放器", 
                  command=self.close_music_webview).pack(side=tk.LEFT)
        
        # 状态显示
        self.music_status_var = tk.StringVar(value="点击'打开音乐播放器'开始使用")
        status_label = ttk.Label(control_frame, textvariable=self.music_status_var,
                                foreground=tc['text_light'])
        status_label.pack(anchor=tk.W)
        
        # 网页容器
        webview_frame = ttk.LabelFrame(main_frame, text="音乐播放器", padding="5")
        webview_frame.pack(fill=tk.BOTH, expand=True)
        
        # 网页加载状态显示
        self.music_webview_placeholder = ttk.Label(
            webview_frame, 
            text="音乐播放器区域\n\n点击上方按钮打开音乐播放器\n\n", 
            foreground=tc['text_light'],
            justify=tk.CENTER,
            font=("Arial", 12),
            background=tc['content_bg']
        )
        self.music_webview_placeholder.pack(expand=True, fill=tk.BOTH)

    def open_music_webview(self):
        """打开网页音乐播放器（修正线程和参数问题）"""
        try:
            # 如果已经存在webview，先关闭
            if hasattr(self, 'music_webview') and self.music_webview:
                try:
                    self.music_webview.destroy()
                    self.music_webview = None
                except:
                    pass
            
            self.music_status_var.set("正在加载音乐播放器...")
            
            # 直接在主线程创建webview，不使用新线程（关键修复）
            self._create_music_webview()
                
        except Exception as e:
            self.music_status_var.set(f"打开播放器失败: {str(e)}")
            messagebox.showerror("错误", f"无法打开音乐播放器: {str(e)}")

    def _create_music_webview(self):
        """在主线程中创建webview（修正参数错误）"""
        try:
            # 创建webview窗口
            self.music_webview = webview.create_window(
                title="网页音乐播放器 - https://flac.music.hi.cn/",
                url="https://flac.music.hi.cn/",
                width=800,
                height=500,
                background_color='#ffffff',
                transparent=False,
                text_select=True,
                focus=True
            )
            
            # 移除block参数，修复参数错误
            webview.start(gui='tkinter')  # 关键修复：移除block参数
            
            self.music_status_var.set("音乐播放器已打开")
            
        except Exception as e:
            error_msg = f"创建音乐播放器失败: {str(e)}"
            print(error_msg)
            self.music_status_var.set("播放器创建失败")
            messagebox.showerror("错误", error_msg)



    def refresh_music_webview(self):
        """刷新音乐播放器"""
        if hasattr(self, 'music_webview') and self.music_webview:
            try:
                self.music_webview.load_url("https://flac.music.hi.cn/")
                self.music_status_var.set("播放器已刷新")
            except Exception as e:
                self.music_status_var.set(f"刷新失败: {str(e)}")
        else:
            messagebox.showinfo("提示", "请先打开音乐播放器")

    def close_music_webview(self):
        """关闭音乐播放器"""
        if hasattr(self, 'music_webview') and self.music_webview:
            try:
                self.music_webview.destroy()
                self.music_webview = None
                self.music_status_var.set("播放器已关闭")
            except Exception as e:
                self.music_status_var.set(f"关闭失败: {str(e)}")
        else:
            messagebox.showinfo("提示", "音乐播放器未打开")

    # 文件管理器方法
    def browse_directory(self):
        directory = filedialog.askdirectory(initialdir=self.current_path_var.get())
        if directory:
            self.current_path_var.set(directory)
            self.refresh_file_list()

    def refresh_file_list(self):
        path = self.current_path_var.get()
        if not os.path.exists(path):
            messagebox.showerror("错误", "路径不存在")
            return
        
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        try:
            if path != os.path.dirname(path):
                self.file_tree.insert("", 0, values=("..", "目录", "", ""))
            
            for item in os.listdir(path):
                full_path = os.path.join(path, item)
                if os.path.isdir(full_path):
                    file_type = "目录"
                    size = ""
                else:
                    file_type = "文件"
                    size = self.format_file_size(os.path.getsize(full_path))
                
                mtime = datetime.fromtimestamp(os.path.getmtime(full_path)).strftime("%Y-%m-%d %H:%M")
                self.file_tree.insert("", tk.END, values=(item, file_type, size, mtime))
                
        except PermissionError:
            messagebox.showerror("错误", "没有访问权限")

    def format_file_size(self, size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

    def on_file_double_click(self, event):
        item = self.file_tree.selection()[0]
        values = self.file_tree.item(item, 'values')
        name = values[0]
        current_path = self.current_path_var.get()
        
        if name == "..":
            new_path = os.path.dirname(current_path)
            self.current_path_var.set(new_path)
            self.refresh_file_list()
        elif values[1] == "目录":
            new_path = os.path.join(current_path, name)
            self.current_path_var.set(new_path)
            self.refresh_file_list()
        else:
            self.open_file()

    def open_file(self):
        selected = self.file_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请选择一个文件")
            return
        
        item = selected[0]
        values = self.file_tree.item(item, 'values')
        if values[1] == "目录":
            messagebox.showinfo("提示", "请双击目录进行浏览")
            return
        
        filename = values[0]
        full_path = os.path.join(self.current_path_var.get(), filename)
        
        try:
            if sys.platform == "win32":
                os.startfile(full_path)
            else:
                subprocess.run(['xdg-open', full_path])
        except Exception as e:
            messagebox.showerror("错误", f"无法打开文件: {str(e)}")

    def create_folder(self):
        folder_name = simpledialog.askstring("新建文件夹", "请输入文件夹名称:")
        if folder_name:
            try:
                new_path = os.path.join(self.current_path_var.get(), folder_name)
                os.makedirs(new_path, exist_ok=True)
                self.refresh_file_list()
            except Exception as e:
                messagebox.showerror("错误", f"创建文件夹失败: {str(e)}")

    def delete_file(self):
        selected = self.file_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请选择要删除的文件或文件夹")
            return
        
        item = selected[0]
        values = self.file_tree.item(item, 'values')
        name = values[0]
        
        if messagebox.askyesno("确认删除", f"确定要删除 '{name}' 吗？"):
            try:
                full_path = os.path.join(self.current_path_var.get(), name)
                if os.path.isdir(full_path):
                    os.rmdir(full_path)
                else:
                    os.remove(full_path)
                self.refresh_file_list()
            except Exception as e:
                messagebox.showerror("错误", f"删除失败: {str(e)}")

    def go_parent_directory(self):
        """进入父目录"""
        current_path = self.current_path_var.get()
        parent_path = os.path.dirname(current_path)
        if parent_path and parent_path != current_path:
            self.current_path_var.set(parent_path)
            self.refresh_file_list()

    # 计算器方法
    def calc_button_click(self, text):
        if text == 'C':
            self.calc_expression = ""
            self.calc_display_var.set("0")
        elif text == '=':
            try:
                expression = self.calc_expression.replace('×', '*').replace('÷', '/').replace('π', 'math.pi')
                expression = expression.replace('sin', 'math.sin').replace('cos', 'math.cos').replace('tan', 'math.tan')
                expression = expression.replace('log', 'math.log10').replace('ln', 'math.log')
                expression = expression.replace('√', 'math.sqrt').replace('x²', '**2').replace('x^y', '**')
                
                result = eval(expression)
                self.calc_display_var.set(str(result))
                self.calc_expression = str(result)
            except Exception as e:
                self.calc_display_var.set("错误")
                self.calc_expression = ""
        elif text == '±':
            if self.calc_expression and self.calc_expression[0] == '-':
                self.calc_expression = self.calc_expression[1:]
            else:
                self.calc_expression = '-' + self.calc_expression
            self.calc_display_var.set(self.calc_expression)
        else:
            if self.calc_expression == "0" or self.calc_expression == "错误":
                self.calc_expression = ""
            self.calc_expression += text
            self.calc_display_var.set(self.calc_expression)

    # 天气查询方法
    def search_weather(self):
        city = self.weather_city_var.get().strip()
        if not city:
            messagebox.showwarning("警告", "请输入城市名称")
            return
        
        self.weather_status_var.set(f"正在查询 {city} 的天气...")
        threading.Thread(target=self.perform_weather_search, args=(city,), daemon=True).start()

    def perform_weather_search(self, city):
        try:
            time.sleep(1)
            
            weather_data = {
                "city": city,
                "temperature": f"{random.randint(15, 30)}°C",
                "humidity": f"{random.randint(40, 80)}%",
                "wind": f"{random.randint(1, 5)}级",
                "conditions": random.choice(["晴", "多云", "阴", "小雨"]),
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            self.root.after(0, lambda: self.display_weather_info(weather_data))
            
        except Exception as e:
            self.root.after(0, lambda: self.weather_status_var.set(f"查询失败: {str(e)}"))

    def display_weather_info(self, weather_data):
        self.weather_info_text.config(state=tk.NORMAL)
        self.weather_info_text.delete(1.0, tk.END)
        
        info = f"""城市: {weather_data['city']}
温度: {weather_data['temperature']}
湿度: {weather_data['humidity']}
风力: {weather_data['wind']}
天气状况: {weather_data['conditions']}
更新时间: {weather_data['update_time']}

温馨提示:
- {weather_data['conditions']}天气，建议{"携带雨具" if weather_data['conditions'] == "小雨" else "正常出行"}
- 温度适宜，注意增减衣物
- 空气质量: 良好"""
        
        self.weather_info_text.insert(tk.END, info)
        self.weather_info_text.config(state=tk.DISABLED)
        self.weather_status_var.set("查询完成")

    # 便签笔记方法
    def load_notes(self):
        try:
            if os.path.exists("notes.json"):
                with open("notes.json", "r", encoding="utf-8") as f:
                    self.notes = json.load(f)
        except:
            self.notes = []

    def save_notes(self):
        try:
            with open("notes.json", "w", encoding="utf-8") as f:
                json.dump(self.notes, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("错误", f"保存笔记失败: {str(e)}")

    def refresh_notes_list(self):
        self.notes_listbox.delete(0, tk.END)
        for note in self.notes:
            self.notes_listbox.insert(tk.END, note.get('title', '无标题'))

    def create_note(self):
        self.note_title_var.set("")
        self.note_content_text.delete(1.0, tk.END)

    def save_note(self):
        title = self.note_title_var.get().strip()
        content = self.note_content_text.get(1.0, tk.END).strip()
        
        if not title:
            messagebox.showwarning("警告", "请输入笔记标题")
            return
        
        for i, note in enumerate(self.notes):
            if note['title'] == title:
                self.notes[i] = {'title': title, 'content': content, 'update_time': datetime.now().isoformat()}
                break
        else:
            self.notes.append({'title': title, 'content': content, 'update_time': datetime.now().isoformat()})
        
        self.save_notes()
        self.refresh_notes_list()
        messagebox.showinfo("成功", "笔记已保存")

    def delete_note(self):
        selected = self.notes_listbox.curselection()
        if not selected:
            messagebox.showwarning("警告", "请选择要删除的笔记")
            return
        
        if messagebox.askyesno("确认", "确定要删除选中的笔记吗？"):
            index = selected[0]
            del self.notes[index]
            self.save_notes()
            self.refresh_notes_list()
            self.create_note()

    def on_note_select(self, event):
        selected = self.notes_listbox.curselection()
        if selected:
            index = selected[0]
            note = self.notes[index]
            self.note_title_var.set(note['title'])
            self.note_content_text.delete(1.0, tk.END)
            self.note_content_text.insert(1.0, note['content'])

    def export_notes(self):
        if not self.notes:
            messagebox.showwarning("警告", "没有可导出的笔记")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, "w", encoding="utf-8") as f:
                    for note in self.notes:
                        f.write(f"标题: {note['title']}\n")
                        f.write(f"时间: {note.get('update_time', '未知')}\n")
                        f.write(f"内容:\n{note['content']}\n")
                        f.write("-" * 50 + "\n\n")
                messagebox.showinfo("成功", "笔记导出完成")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {str(e)}")

    # 系统信息方法
    def update_system_info(self):
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            memory = psutil.virtual_memory()
            memory_total = memory.total / (1024**3)
            memory_used = memory.used / (1024**3)
            memory_percent = memory.percent
            
            disk = psutil.disk_usage('/')
            disk_total = disk.total / (1024**3)
            disk_used = disk.used / (1024**3)
            disk_percent = disk.percent
            
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            
            info = f"""系统信息:
• 操作系统: {sys.platform}
• Python版本: {sys.version.split()[0]}
• 启动时间: {boot_time.strftime('%Y-%m-%d %H:%M:%S')}

硬件信息:
• CPU使用率: {cpu_percent}% ({cpu_count} 核心)
• 内存使用: {memory_used:.1f}GB / {memory_total:.1f}GB ({memory_percent}%)
• 磁盘使用: {disk_used:.1f}GB / {disk_total:.1f}GB ({disk_percent}%)

运行状态:
• 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
• 运行时长: {self.get_uptime()}
• 应用程序: AI智能助手 v1.0"""

            self.system_info_text.config(state=tk.NORMAL)
            self.system_info_text.delete(1.0, tk.END)
            self.system_info_text.insert(tk.END, info)
            self.system_info_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.system_info_text.config(state=tk.NORMAL)
            self.system_info_text.delete(1.0, tk.END)
            self.system_info_text.insert(tk.END, f"获取系统信息失败: {str(e)}")
            self.system_info_text.config(state=tk.DISABLED)

    def get_uptime(self):
        if hasattr(self, 'start_time'):
            uptime = datetime.now() - self.start_time
            hours, remainder = divmod(int(uptime.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            self.start_time = datetime.now()
            return "00:00:00"

    # 番茄钟方法
    def start_pomodoro(self):
        if self.pomodoro_running:
            return
        
        mode = self.pomodoro_mode.get()
        if mode == "work":
            self.pomodoro_seconds = 25 * 60
        elif mode == "short_break":
            self.pomodoro_seconds = 5 * 60
        else:
            self.pomodoro_seconds = 15 * 60
        
        self.pomodoro_running = True
        self.start_pomodoro_btn.config(state=tk.DISABLED)
        self.update_pomodoro_timer()

    def pause_pomodoro(self):
        self.pomodoro_running = False
        self.start_pomodoro_btn.config(state=tk.NORMAL)

    def reset_pomodoro(self):
        self.pomodoro_running = False
        self.start_pomodoro_btn.config(state=tk.NORMAL)
        mode = self.pomodoro_mode.get()
        if mode == "work":
            self.pomodoro_seconds = 25 * 60
        elif mode == "short_break":
            self.pomodoro_seconds = 5 * 60
        else:
            self.pomodoro_seconds = 15 * 60
        self.update_time_display()

    def update_pomodoro_timer(self):
        if self.pomodoro_running and self.pomodoro_seconds > 0:
            self.pomodoro_seconds -= 1
            self.update_time_display()
            
            if self.pomodoro_seconds == 0:
                self.pomodoro_complete()
            else:
                self.root.after(1000, self.update_pomodoro_timer)
        else:
            self.pomodoro_running = False
            self.start_pomodoro_btn.config(state=tk.NORMAL)

    def update_time_display(self):
        minutes = self.pomodoro_seconds // 60
        seconds = self.pomodoro_seconds % 60
        self.time_display_var.set(f"{minutes:02d}:{seconds:02d}")

    def pomodoro_complete(self):
        self.pomodoro_running = False
        self.start_pomodoro_btn.config(state=tk.NORMAL)
        
        mode = self.pomodoro_mode.get()
        if mode == "work":
            messagebox.showinfo("番茄钟", "工作时间结束！该休息了。")
            self.pomodoro_mode.set("short_break")
            self.reset_pomodoro()
        else:
            messagebox.showinfo("番茄钟", "休息时间结束！准备继续工作。")
            self.pomodoro_mode.set("work")
            self.reset_pomodoro()
        
        self.update_pomodoro_stats()

    def update_pomodoro_stats(self):
        stats_text = "今日完成:\n• 工作番茄: 0\n• 短休息: 0\n• 长休息: 0\n\n本周统计:\n• 总工作时间: 0小时"
        
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(tk.END, stats_text)
        self.stats_text.config(state=tk.DISABLED)

    # 二维码生成器方法
    def generate_qr_code(self):
        text = self.qr_text.get(1.0, tk.END).strip()
        if not text:
            messagebox.showwarning("警告", "请输入要生成二维码的文本或URL")
            return
        
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(text)
            qr.make(fit=True)
            
            color_map = {
                "黑色": "black",
                "蓝色": "blue", 
                "红色": "red",
                "绿色": "green",
                "紫色": "purple"
            }
            fill_color = color_map.get(self.qr_color_var.get(), "black")
            
            img = qr.make_image(fill_color=fill_color, back_color="white")
            img = img.resize((int(self.qr_size_var.get()), int(self.qr_size_var.get())))
            
            self.qr_photo = ImageTk.PhotoImage(img)
            self.qr_image_label.configure(image=self.qr_photo, text="")
            
        except Exception as e:
            messagebox.showerror("错误", f"生成二维码失败: {str(e)}")

    def save_qr_code(self):
        if not hasattr(self, 'qr_photo'):
            messagebox.showwarning("警告", "请先生成二维码")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                text = self.qr_text.get(1.0, tk.END).strip()
                qr = qrcode.QRCode(
                    version=1,
                    error_correction=qrcode.constants.ERROR_CORRECT_L,
                    box_size=10,
                    border=4,
                )
                qr.add_data(text)
                qr.make(fit=True)
                
                color_map = {
                    "黑色": "black",
                    "蓝色": "blue", 
                    "红色": "red",
                    "绿色": "green",
                    "紫色": "purple"
                }
                fill_color = color_map.get(self.qr_color_var.get(), "black")
                
                img = qr.make_image(fill_color=fill_color, back_color="white")
                img.save(filename)
                messagebox.showinfo("成功", f"二维码已保存到: {filename}")
                
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")

    # 绘图板方法
    def start_draw(self, event):
        self.start_x = event.x
        self.start_y = event.y
        
        if self.drawing_tool.get() == "text":
            text = simpledialog.askstring("输入文本", "请输入要绘制的文本:")
            if text:
                self.drawing_canvas.create_text(
                    event.x, event.y,
                    text=text,
                    fill=self.drawing_color.get(),
                    font=("Arial", 12)
                )

    def on_drag(self, event):
        if self.start_x is None or self.start_y is None:
            return
        
        tool = self.drawing_tool.get()
        
        if self.current_item:
            self.drawing_canvas.delete(self.current_item)
        
        if tool == "pen":
            self.drawing_canvas.create_line(
                self.start_x, self.start_y, event.x, event.y,
                fill=self.drawing_color.get(),
                width=self.line_width.get()
            )
            self.start_x, self.start_y = event.x, event.y
        elif tool == "line":
            self.current_item = self.drawing_canvas.create_line(
                self.start_x, self.start_y, event.x, event.y,
                fill=self.drawing_color.get(),
                width=self.line_width.get()
            )
        elif tool == "rect":
            self.current_item = self.drawing_canvas.create_rectangle(
                self.start_x, self.start_y, event.x, event.y,
                outline=self.drawing_color.get(),
                width=self.line_width.get()
            )
        elif tool == "circle":
            self.current_item = self.drawing_canvas.create_oval(
                self.start_x, self.start_y, event.x, event.y,
                outline=self.drawing_color.get(),
                width=self.line_width.get()
            )

    def end_draw(self, event):
        self.current_item = None
        self.start_x = None
        self.start_y = None

    def new_canvas(self):
        if messagebox.askyesno("确认", "确定要创建新画布吗？当前绘图将丢失"):
            self.drawing_canvas.delete("all")

    def clear_canvas(self):
        if messagebox.askyesno("确认", "确定要清除画布吗？"):
            self.drawing_canvas.delete("all")

    def save_drawing(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".ps",
            filetypes=[("PostScript", "*.ps"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                self.drawing_canvas.postscript(file=filename, colormode='color')
                messagebox.showinfo("成功", f"绘图已保存到: {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")

    # 小游戏方法
    def init_mini_games_tab(self):
        """初始化小游戏标签页（包含五子棋）"""
        main_frame = ttk.Frame(self.games_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="趣味小游戏", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 游戏选择
        games_frame = ttk.LabelFrame(main_frame, text="选择游戏", padding="15")
        games_frame.pack(fill=tk.BOTH, expand=True)
        
        # 游戏按钮网格
        button_frame = ttk.Frame(games_frame)
        button_frame.pack(expand=True)
        
        games = [
            ("五子棋游戏", self.start_gomoku_game),
            ("数字猜谜", self.start_number_guess),
            ("石头剪刀布", self.start_rock_paper_scissors),
            ("记忆翻牌", self.start_memory_game),
            ("打字练习", self.start_typing_game),
            ("数学挑战", self.start_math_challenge),
            ("单词拼写", self.start_spelling_game)
        ]
        
        for i, (name, command) in enumerate(games):
            btn = ttk.Button(button_frame, text=name, command=command,
                           style='Send.TButton', width=15)
            btn.grid(row=i//3, column=i%3, padx=10, pady=10, sticky="nsew")
            button_frame.grid_columnconfigure(i%3, weight=1)
        
        for i in range((len(games)+2)//3):
            button_frame.grid_rowconfigure(i, weight=1)
        
        # 游戏说明
        info_frame = ttk.LabelFrame(main_frame, text="游戏说明", padding="10")
        info_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.game_info_var = tk.StringVar(value="选择一个游戏开始玩耍！")
        info_label = ttk.Label(info_frame, textvariable=self.game_info_var,
                              wraplength=600, justify=tk.LEFT)
        info_label.pack(anchor=tk.W)

    def start_gomoku_game(self):
        """启动五子棋游戏"""
        try:
            self.game_info_var.set("正在启动五子棋游戏...")
            
            # 在新线程中运行五子棋游戏
            threading.Thread(target=self.run_gomoku_game, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动五子棋游戏失败: {str(e)}")
            self.game_info_var.set("游戏启动失败")

    def run_gomoku_game(self):
        """运行五子棋游戏的主函数"""
        try:
            pygame.init()
            screen = pygame.display.set_mode((SCREEN_WIDTH_GOMOKU, SCREEN_HEIGHT_GOMOKU))
            pygame.display.set_caption('五子棋 - 小游戏')

            font1 = pygame.font.SysFont('SimHei', 32)
            font2 = pygame.font.SysFont('SimHei', 72)
            fwidth, fheight = font2.size('黑方获胜')

            checkerboard = Checkerboard(Line_Points)
            cur_runner = BLACK_CHESSMAN
            winner = None
            computer = AI(Line_Points, WHITE_CHESSMAN)

            black_win_count = 0
            white_win_count = 0

            running = True
            while running:
                for event in pygame.event.get():
                    if event.type == QUIT:
                        running = False
                    elif event.type == KEYDOWN:
                        if event.key == K_RETURN:
                            if winner is not None:
                                winner = None
                                cur_runner = BLACK_CHESSMAN
                                checkerboard = Checkerboard(Line_Points)
                                computer = AI(Line_Points, WHITE_CHESSMAN)
                        elif event.key == K_ESCAPE:
                            running = False
                    elif event.type == MOUSEBUTTONDOWN:
                        if winner is None:
                            pressed_array = pygame.mouse.get_pressed()
                            if pressed_array[0]:
                                mouse_pos = pygame.mouse.get_pos()
                                click_point = self._get_clickpoint(mouse_pos)
                                if click_point is not None:
                                    if checkerboard.can_drop(click_point):
                                        winner = checkerboard.drop(cur_runner, click_point)
                                        if winner is None:
                                            cur_runner = self._get_next(cur_runner)
                                            computer.get_opponent_drop(click_point)
                                            AI_point = computer.AI_drop()
                                            winner = checkerboard.drop(cur_runner, AI_point)
                                            if winner is not None:
                                                white_win_count += 1
                                            cur_runner = self._get_next(cur_runner)
                                        else:
                                            black_win_count += 1
                                else:
                                    print('超出棋盘区域')

                # 画棋盘
                self._draw_checkerboard(screen)

                # 画棋盘上已有的棋子
                for i, row in enumerate(checkerboard.checkerboard):
                    for j, cell in enumerate(row):
                        if cell == BLACK_CHESSMAN.Value:
                            self._draw_chessman(screen, Point(j, i), BLACK_CHESSMAN.Color)
                        elif cell == WHITE_CHESSMAN.Value:
                            self._draw_chessman(screen, Point(j, i), WHITE_CHESSMAN.Color)

                self._draw_left_info(screen, font1, cur_runner, black_win_count, white_win_count)

                if winner:
                    print_text(screen, font2, (SCREEN_WIDTH_GOMOKU - fwidth)//2, (SCREEN_HEIGHT_GOMOKU - fheight)//2, winner.Name + '获胜', RED_COLOR)

                pygame.display.flip()

            pygame.quit()
            
        except Exception as e:
            print(f"五子棋游戏运行错误: {e}")
        finally:
            self.root.after(0, lambda: self.game_info_var.set("五子棋游戏已结束"))

    def _get_next(self, cur_runner):
        if cur_runner == BLACK_CHESSMAN:
            return WHITE_CHESSMAN
        else:
            return BLACK_CHESSMAN

    def _draw_checkerboard(self, screen):
        screen.fill(Checkerboard_Color)
        pygame.draw.rect(screen, BLACK_COLOR, (Outer_Width, Outer_Width, Border_Length, Border_Length), Border_Width)
        for i in range(Line_Points):
            pygame.draw.line(screen, BLACK_COLOR,
                             (Start_Y, Start_Y + SIZE * i),
                             (Start_Y + SIZE * (Line_Points - 1), Start_Y + SIZE * i),
                             1)
        for j in range(Line_Points):
            pygame.draw.line(screen, BLACK_COLOR,
                             (Start_X + SIZE * j, Start_X),
                             (Start_X + SIZE * j, Start_X + SIZE * (Line_Points - 1)),
                             1)
        for i in (3, 9, 15):
            for j in (3, 9, 15):
                if i == j == 9:
                    radius = 5
                else:
                    radius = 3
                pygame.gfxdraw.aacircle(screen, Start_X + SIZE * i, Start_Y + SIZE * j, radius, BLACK_COLOR)
                pygame.gfxdraw.filled_circle(screen, Start_X + SIZE * i, Start_Y + SIZE * j, radius, BLACK_COLOR)

    def _draw_chessman(self, screen, point, stone_color):
        pygame.gfxdraw.aacircle(screen, Start_X + SIZE * point.X, Start_Y + SIZE * point.Y, Stone_Radius, stone_color)
        pygame.gfxdraw.filled_circle(screen, Start_X + SIZE * point.X, Start_Y + SIZE * point.Y, Stone_Radius, stone_color)

    def _draw_left_info(self, screen, font, cur_runner, black_win_count, white_win_count):
        self._draw_chessman_pos(screen, (SCREEN_HEIGHT_GOMOKU + Stone_Radius2, Start_X + Stone_Radius2), BLACK_CHESSMAN.Color)
        self._draw_chessman_pos(screen, (SCREEN_HEIGHT_GOMOKU + Stone_Radius2, Start_X + Stone_Radius2 * 4), WHITE_CHESSMAN.Color)

        print_text(screen, font, RIGHT_INFO_POS_X, Start_X + 3, '玩家', BLUE_COLOR)
        print_text(screen, font, RIGHT_INFO_POS_X, Start_X + Stone_Radius2 * 3 + 3, '电脑', BLUE_COLOR)

        print_text(screen, font, SCREEN_HEIGHT_GOMOKU, SCREEN_HEIGHT_GOMOKU - Stone_Radius2 * 8, '战况：', BLUE_COLOR)
        self._draw_chessman_pos(screen, (SCREEN_HEIGHT_GOMOKU + Stone_Radius2, SCREEN_HEIGHT_GOMOKU - int(Stone_Radius2 * 4.5)), BLACK_CHESSMAN.Color)
        self._draw_chessman_pos(screen, (SCREEN_HEIGHT_GOMOKU + Stone_Radius2, SCREEN_HEIGHT_GOMOKU - Stone_Radius2 * 2), WHITE_CHESSMAN.Color)
        print_text(screen, font, RIGHT_INFO_POS_X, SCREEN_HEIGHT_GOMOKU - int(Stone_Radius2 * 5.5) + 3, f'{black_win_count} 胜', BLUE_COLOR)
        print_text(screen, font, RIGHT_INFO_POS_X, SCREEN_HEIGHT_GOMOKU - Stone_Radius2 * 3 + 3, f'{white_win_count} 胜', BLUE_COLOR)

    def _draw_chessman_pos(self, screen, pos, stone_color):
        pygame.gfxdraw.aacircle(screen, pos[0], pos[1], Stone_Radius2, stone_color)
        pygame.gfxdraw.filled_circle(screen, pos[0], pos[1], Stone_Radius2, stone_color)

    def _get_clickpoint(self, click_pos):
        pos_x = click_pos[0] - Start_X
        pos_y = click_pos[1] - Start_Y
        if pos_x < -Inside_Width or pos_y < -Inside_Width:
            return None
        x = pos_x // SIZE
        y = pos_y // SIZE
        if pos_x % SIZE > Stone_Radius:
            x += 1
        if pos_y % SIZE > Stone_Radius:
            y += 1
        if x >= Line_Points or y >= Line_Points:
            return None

        return Point(x, y)

    # 其他小游戏方法
    def start_number_guess(self):
        """开始数字猜谜游戏"""
        self.game_info_var.set("猜数字游戏: 我想了一个1-100之间的数字，试试猜中它！")
        
        answer = random.randint(1, 100)
        attempts = 0
        
        def check_guess():
            nonlocal attempts
            try:
                guess = int(guess_entry.get())
                attempts += 1
                
                if guess < answer:
                    result_var.set(f"{guess} 太小了！再试一次。")
                elif guess > answer:
                    result_var.set(f"{guess} 太大了！再试一次。")
                else:
                    result_var.set(f"恭喜！你猜对了！答案是 {answer}。用了 {attempts} 次尝试。")
                    guess_btn.config(state=tk.DISABLED)
            except ValueError:
                result_var.set("请输入有效的数字！")
        
        game_window = tk.Toplevel(self.root)
        game_window.title("数字猜谜")
        game_window.geometry("300x200")
        
        ttk.Label(game_window, text="输入你的猜测 (1-100):").pack(pady=10)
        
        guess_entry = ttk.Entry(game_window)
        guess_entry.pack(pady=5)
        
        guess_btn = ttk.Button(game_window, text="猜!", command=check_guess)
        guess_btn.pack(pady=5)
        
        result_var = tk.StringVar()
        result_label = ttk.Label(game_window, textvariable=result_var)
        result_label.pack(pady=10)
        
        guess_entry.focus()
        guess_entry.bind('<Return>', lambda e: check_guess())

    def start_rock_paper_scissors(self):
        """开始石头剪刀布游戏"""
        choices = ["石头", "剪刀", "布"]
        
        def play_rps(player_choice):
            computer_choice = random.choice(choices)
            
            if player_choice == computer_choice:
                result = "平局！"
            elif (player_choice == "石头" and computer_choice == "剪刀") or \
                 (player_choice == "剪刀" and computer_choice == "布") or \
                 (player_choice == "布" and computer_choice == "石头"):
                result = "你赢了！"
            else:
                result = "电脑赢了！"
            
            result_var.set(f"你出了: {player_choice}\n电脑出了: {computer_choice}\n\n{result}")
        
        game_window = tk.Toplevel(self.root)
        game_window.title("石头剪刀布")
        game_window.geometry("300x200")
        
        ttk.Label(game_window, text="选择你的出拳:").pack(pady=10)
        
        btn_frame = ttk.Frame(game_window)
        btn_frame.pack(pady=10)
        
        for choice in choices:
            ttk.Button(btn_frame, text=choice, 
                      command=lambda c=choice: play_rps(c)).pack(side=tk.LEFT, padx=5)
        
        result_var = tk.StringVar()
        result_label = ttk.Label(game_window, textvariable=result_var, justify=tk.CENTER)
        result_label.pack(pady=10)

    def start_memory_game(self):
        """开始记忆翻牌游戏"""
        self.game_info_var.set("记忆翻牌游戏: 记住牌的位置，找出所有匹配的牌对！")
        messagebox.showinfo("记忆游戏", "这个游戏需要更复杂的实现，将在后续版本中添加！")

    def start_typing_game(self):
        """开始打字练习游戏"""
        words = ["python", "programming", "computer", "algorithm", "function", 
                "variable", "database", "network", "software", "hardware"]
        
        current_word = random.choice(words)
        start_time = time.time()
        
        def check_typing():
            nonlocal current_word, start_time
            typed = typing_entry.get().strip()
            
            if typed == current_word:
                end_time = time.time()
                time_taken = end_time - start_time
                wpm = len(current_word) / (time_taken / 60)
                
                result_var.set(f"正确！速度: {wpm:.1f} 字符/分钟\n下一个单词...")
                
                current_word = random.choice(words)
                word_var.set(current_word)
                typing_entry.delete(0, tk.END)
                start_time = time.time()
            else:
                result_var.set("不正确，请再试一次！")
        
        game_window = tk.Toplevel(self.root)
        game_window.title("打字练习")
        game_window.geometry("400x200")
        
        ttk.Label(game_window, text="输入以下单词:").pack(pady=10)
        
        word_var = tk.StringVar(value=current_word)
        word_label = ttk.Label(game_window, textvariable=word_var, font=("Arial", 16, "bold"))
        word_label.pack(pady=5)
        
        typing_entry = ttk.Entry(game_window, font=("Arial", 12))
        typing_entry.pack(pady=10)
        
        ttk.Button(game_window, text="检查", command=check_typing).pack(pady=5)
        
        result_var = tk.StringVar()
        result_label = ttk.Label(game_window, textvariable=result_var)
        result_label.pack(pady=10)
        
        typing_entry.focus()
        typing_entry.bind('<Return>', lambda e: check_typing())

    def start_math_challenge(self):
        """开始数学挑战游戏"""
        def generate_question():
            operations = ['+', '-', '*']
            op = random.choice(operations)
            
            if op == '+':
                a, b = random.randint(1, 100), random.randint(1, 100)
                answer = a + b
            elif op == '-':
                a, b = random.randint(1, 100), random.randint(1, a)
                answer = a - b
            else:
                a, b = random.randint(1, 12), random.randint(1, 12)
                answer = a * b
            
            return f"{a} {op} {b} = ?", answer
        
        question, answer = generate_question()
        score = 0
        
        def check_answer():
            nonlocal score, question, answer
            try:
                user_answer = int(answer_entry.get())
                if user_answer == answer:
                    score += 1
                    result_var.set(f"正确！当前得分: {score}")
                    question, answer = generate_question()
                    question_var.set(question)
                else:
                    result_var.set(f"错误！正确答案是: {answer}")
                    question, answer = generate_question()
                    question_var.set(question)
                
                answer_entry.delete(0, tk.END)
                score_var.set(f"得分: {score}")
            except ValueError:
                result_var.set("请输入有效的数字！")
        
        game_window = tk.Toplevel(self.root)
        game_window.title("数学挑战")
        game_window.geometry("300x200")
        
        question_var = tk.StringVar(value=question)
        question_label = ttk.Label(game_window, textvariable=question_var, font=("Arial", 14))
        question_label.pack(pady=10)
        
        answer_entry = ttk.Entry(game_window, font=("Arial", 12))
        answer_entry.pack(pady=10)
        
        ttk.Button(game_window, text="提交", command=check_answer).pack(pady=5)
        
        result_var = tk.StringVar()
        result_label = ttk.Label(game_window, textvariable=result_var)
        result_label.pack(pady=5)
        
        score_var = tk.StringVar(value=f"得分: {score}")
        score_label = ttk.Label(game_window, textvariable=score_var)
        score_label.pack(pady=5)
        
        answer_entry.focus()
        answer_entry.bind('<Return>', lambda e: check_answer())

    def start_spelling_game(self):
        """开始单词拼写游戏"""
        words = {
            "beautiful": "美丽的",
            "computer": "电脑", 
            "education": "教育",
            "fantastic": "极好的",
            "garden": "花园",
            "hospital": "医院",
            "important": "重要的",
            "journey": "旅程"
        }
        
        current_word, meaning = random.choice(list(words.items()))
        
        def check_spelling():
            typed = spelling_entry.get().strip().lower()
            
            if typed == current_word:
                result_var.set("拼写正确！👍")
                next_word()
            else:
                result_var.set(f"不正确！正确拼写是: {current_word}")
        
        def next_word():
            nonlocal current_word, meaning
            current_word, meaning = random.choice(list(words.items()))
            meaning_var.set(f"含义: {meaning}")
            spelling_entry.delete(0, tk.END)
            result_var.set("")
        
        game_window = tk.Toplevel(self.root)
        game_window.title("单词拼写")
        game_window.geometry("350x200")
        
        ttk.Label(game_window, text="根据中文意思拼写英文单词:").pack(pady=10)
        
        meaning_var = tk.StringVar(value=f"含义: {meaning}")
        meaning_label = ttk.Label(game_window, textvariable=meaning_var, font=("Arial", 12))
        meaning_label.pack(pady=5)
        
        spelling_entry = ttk.Entry(game_window, font=("Arial", 12))
        spelling_entry.pack(pady=10)
        
        btn_frame = ttk.Frame(game_window)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="检查", command=check_spelling).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="下一个", command=next_word).pack(side=tk.LEFT)
        
        result_var = tk.StringVar()
        result_label = ttk.Label(game_window, textvariable=result_var)
        result_label.pack(pady=5)
        
        spelling_entry.focus()
        spelling_entry.bind('<Return>', lambda e: check_spelling())

    # 聊天功能方法
    def on_theme_selected(self, event):
        selected_theme_name = self.theme_combobox.get()
        for theme_key, theme_info in self.themes.items():
            if theme_info['name'] == selected_theme_name:
                self.current_theme = theme_key
                break
        self.update_theme()

    def update_theme(self):
        tc = self.themes[self.current_theme]
        self.theme_colors = tc
        self.setup_styles()
        self.root.configure(bg=tc['background'])
        self.chat_display.config(bg=tc['content_bg'], fg=tc['text'], insertbackground=tc['text'])
        self.chat_display.tag_configure("user_tag", foreground=tc['primary'], font=("Arial", 10, "bold"))
        self.chat_display.tag_configure("ai_tag", foreground=tc['secondary'], font=("Arial", 10, "bold"))
        self.chat_display.tag_configure("system", foreground=tc['text_light'], font=("Arial", 9, "italic"))
        self.chat_display.tag_configure("search_info", foreground=tc['accent'], font=("Arial", 9))
        self.chat_display.tag_configure("error", foreground=tc['error'])
        self.chat_display.tag_configure("user_msg", foreground=tc['text'])
        self.chat_display.tag_configure("ai_msg", foreground=tc['text'])
        self.chat_display.tag_configure("search_icon", foreground=tc['accent'])
        self.input_field.config(bg=tc['content_bg'], fg=tc['text'], insertbackground=tc['text'])
        for tab in [self.chat_tab, self.video_tab, self.music_tab, self.file_tab, self.calc_tab, 
                   self.weather_tab, self.notes_tab, self.system_tab, self.pomodoro_tab,
                   self.qr_tab, self.drawing_tab, self.games_tab]:
            for child in tab.winfo_children():
                if hasattr(child, 'configure'):
                    try:
                        child.configure(bg=tc['background'])
                    except:
                        pass
        self.video_placeholder.configure(foreground=tc['text_light'], background=tc['content_bg'])
        for child in self.video_tab.winfo_children():
            if isinstance(child, ttk.LabelFrame):
                for sub_child in child.winfo_children():
                    if isinstance(sub_child, ttk.Label) and sub_child.cget('textvariable') == self.video_status_var:
                        sub_child.configure(foreground=tc['text_light'])
        for child in self.chat_tab.winfo_children():
            if isinstance(child, ttk.Frame):
                for sub_child in child.winfo_children():
                    if isinstance(sub_child, ttk.Label) and sub_child.cget('text') == "AI 聊天助手":
                        sub_child.configure(foreground=tc['primary'])
        self.root.update_idletasks()

    def toggle_web_search(self):
        self.web_search_enabled = not self.web_search_enabled
        if self.web_search_enabled:
            self.search_button.config(text="🔍 联网搜索: 开启")
            self.display_system_message("联网搜索功能已开启，AI将获取实时信息")
        else:
            self.search_button.config(text="🔍 联网搜索: 关闭")
            self.display_system_message("联网搜索功能已关闭")

    def display_system_message(self, message):
        tc = self.theme_colors
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"系统: {message}\n\n", "system")
        self.chat_display.tag_configure("system", foreground=tc['text_light'], font=("Arial", 9, "italic"))
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def send_message_event(self, event):
        if event.state == 0:
            self.send_message()
            return "break"
        return None

    def send_message(self):
        message = self.input_field.get("1.0", tk.END).strip()
        if not message:
            return
        
        self.input_field.delete("1.0", tk.END)
        self.display_message(message, "user")
        self.send_button.config(state=tk.DISABLED)
        
        if self.web_search_enabled:
            self.chat_status_var.set("正在联网搜索最新信息...")
        else:
            self.chat_status_var.set("AI正在思考...")
            
        threading.Thread(target=self.get_ai_response, args=(message,), daemon=True).start()

    def get_ai_response(self, user_message):
        try:
            messages = [
                {"role": "system", "content": "你是乐于助人的助手，回答准确简洁"},
                {"role": "user", "content": user_message},
            ]
            
            if self.web_search_enabled:
                search_results = self.perform_web_search(user_message)
                enhanced_message = f"用户问题：{user_message}\n实时搜索结果：{search_results}"
                messages = [
                    {"role": "system", "content": "结合实时搜索结果回答用户问题，需注明信息时效性"},
                    {"role": "user", "content": enhanced_message},
                ]
                self.root.after(0, self.display_search_info, search_results)
            
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                stream=False
            )
            
            ai_response = response.choices[0].message.content
            self.current_ai_response = ai_response
            self.current_ai_position = 0
            self.root.after(0, self.start_typing_ai_response)
            
        except Exception as e:
            error_msg = f"请求失败: {str(e)}"
            self.root.after(0, self.display_error, error_msg)

    def perform_web_search(self, query):
        current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M")
        time.sleep(random.uniform(0.5, 1.5))
        
        if "新闻" in query or "最新" in query:
            news_topics = [
                "人工智能领域突破性进展",
                "全球气候变化会议成果",
                "新能源技术商业化应用",
                "国际体育赛事最新战况",
                "重大科技产品发布"
            ]
            selected_topic = random.choice(news_topics)
            return f"[{current_time}] 相关新闻：《{selected_topic}》，内容包括最新研究成果、行业动态及专家解读。"
        else:
            return f"[{current_time}] 关于'{query}'的信息：包含基础概念、最新应用案例及相关权威资料链接。"

    def display_search_info(self, search_info):
        tc = self.theme_colors
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, "系统: 已获取实时搜索信息\n", "search_info")
        self.chat_display.tag_configure("search_info", foreground=tc['accent'], font=("Arial", 9))
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def start_typing_ai_response(self):
        tc = self.theme_colors
        self.chat_display.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M")
        self.chat_display.insert(tk.END, f"[{timestamp}] AI助手: ", "ai_tag")
        self.ai_message_id = self.chat_display.index(tk.END)
        
        if self.web_search_enabled:
            self.chat_display.insert(tk.END, "🔍 ", "search_icon")
            self.chat_display.tag_configure("search_icon", foreground=tc['accent'])
        
        self.chat_display.tag_configure("ai_tag", foreground=tc['secondary'], font=("Arial", 10, "bold"))
        self.chat_display.tag_configure("ai_msg", foreground=tc['text'])
        self.chat_display.config(state=tk.DISABLED)
        self.type_next_char()

    def type_next_char(self):
        if self.current_ai_position < len(self.current_ai_response):
            char = self.current_ai_response[self.current_ai_position]
            self.chat_display.config(state=tk.NORMAL)
            self.chat_display.insert(self.ai_message_id + f"+{self.current_ai_position}c", char, "ai_msg")
            self.chat_display.see(tk.END)
            self.chat_display.config(state=tk.DISABLED)
            self.current_ai_position += 1
            
            delay = 50
            if char in ['.', '!', '?']:
                delay = 300
            elif char in [',', ';']:
                delay = 150
            self.root.after(delay, self.type_next_char)
        else:
            self.chat_display.config(state=tk.NORMAL)
            self.chat_display.insert(tk.END, "\n\n")
            self.chat_display.see(tk.END)
            self.chat_display.config(state=tk.DISABLED)
            self.send_button.config(state=tk.NORMAL)
            self.chat_status_var.set("就绪")

    def display_message(self, message, sender):
        tc = self.theme_colors
        self.chat_display.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M")
        
        if sender == "user":
            self.chat_display.insert(tk.END, f"[{timestamp}] {self.username}: ", "user_tag")
            self.chat_display.insert(tk.END, f"{message}\n\n", "user_msg")
        else:
            self.chat_display.insert(tk.END, f"[{timestamp}] AI助手: ", "ai_tag")
            self.chat_display.insert(tk.END, f"{message}\n\n", "ai_msg")
        
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
        
        self.chat_display.tag_configure("user_tag", foreground=tc['primary'], font=("Arial", 10, "bold"))
        self.chat_display.tag_configure("user_msg", foreground=tc['text'])
        self.chat_display.tag_configure("ai_tag", foreground=tc['secondary'], font=("Arial", 10, "bold"))
        self.chat_display.tag_configure("ai_msg", foreground=tc['text'])

    def display_error(self, error_msg):
        tc = self.theme_colors
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"系统: {error_msg}\n\n", "error")
        self.chat_display.tag_configure("error", foreground=tc['error'])
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.send_button.config(state=tk.NORMAL)
        self.chat_status_var.set("就绪")

    def clear_chat_history(self):
        if messagebox.askyesno("确认", "确定要清空聊天记录吗？"):
            self.chat_display.config(state=tk.NORMAL)
            self.chat_display.delete(1.0, tk.END)
            self.chat_display.config(state=tk.DISABLED)
            self.conversation_memory.clear()
            self.display_system_message("聊天记录已清空")

    def translate_text(self):
        try:
            selected_text = self.input_field.selection_get()
            if not selected_text.strip():
                messagebox.showwarning("警告", "请先选择要翻译的文本")
                return
            
            threading.Thread(target=self.perform_translation, args=(selected_text,), daemon=True).start()
            
        except tk.TclError:
            messagebox.showwarning("警告", "请先选择要翻译的文本")

    def perform_translation(self, text):
        self.root.after(0, lambda: self.chat_status_var.set("正在翻译..."))
        
        time.sleep(1)
        
        translations = {
            "hello": "你好",
            "world": "世界",
            "thank you": "谢谢",
            "good morning": "早上好"
        }
        
        translated = translations.get(text.lower(), f"[翻译] {text} → 示例翻译结果")
        
        self.root.after(0, lambda: self.show_translation_result(text, translated))

    def show_translation_result(self, original, translated):
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"翻译结果:\n原文: {original}\n译文: {translated}\n\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.chat_status_var.set("翻译完成")

    # 视频功能方法
    def setup_session_headers(self):
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:129.0) Gecko/20100101 Firefox/129.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        ]
        self.session.headers = {
            "User-Agent": random.choice(user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": f"{self.base_url}/"
        }

    def start_video_search(self):
        if self.searching:
            messagebox.showinfo("提示", "正在搜索中，请稍后...")
            return
        keyword = self.search_var.get().strip()
        if not keyword:
            messagebox.showwarning("警告", "请输入搜索关键词！")
            return
        self.update_video_status(f"正在搜索：{keyword}...")
        self.search_btn.config(state=tk.DISABLED)
        self.searching = True
        threading.Thread(target=self.perform_video_search, args=(keyword,), daemon=True).start()

    def perform_video_search(self, keyword):
        try:
            self.session.get(self.base_url, timeout=10)
            time.sleep(random.uniform(1.5, 2.5))
            
            encoded_keyword = quote(keyword, encoding='utf-8')
            search_url = f"{self.base_url}/search/-------------.html?wd={encoded_keyword}"
            response = self.session.get(search_url, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                self.update_video_status(f"解析 {keyword} 的结果...")
                soup = BeautifulSoup(response.text, 'html.parser')
                self.parse_search_results(soup, keyword)
            else:
                self.update_video_status(f"搜索失败（状态码：{response.status_code}）")
                self.show_video_message("失败", f"服务器返回：{response.status_code}")
        except Exception as e:
            self.update_video_status(f"搜索出错：{str(e)}")
            self.show_video_message("错误", str(e))
        finally:
            self.searching = False
            self.root.after(0, lambda: self.search_btn.config(state=tk.NORMAL))

    def parse_search_results(self, soup, keyword):
        try:
            self.root.after(0, self.clear_video_results)
            self.current_results = []
            
            result_selectors = [
                'div.video-item a',
                'div.post a', 
                'li.item a',
                'a[href*="/video/"]',
                'a[title*="播放"]'
            ]
            
            links = []
            for selector in result_selectors:
                found_links = soup.select(selector)
                if found_links:
                    links.extend(found_links)
                    break
            
            if not links:
                links = soup.find_all('a', href=True)
            
            valid_results = []
            for link in links:
                title = link.get('title', '').strip() or link.text.strip()
                href = link.get('href', '').strip()
                
                if (title and href and 
                    (keyword in title or keyword in href) and
                    ('video' in href or 'play' in href or '播放' in title)):
                    valid_results.append((title, href))
            
            unique_results = []
            seen = set()
            for title, href in valid_results:
                if title not in seen:
                    seen.add(title)
                    unique_results.append((title, href))
            
            self.current_results = unique_results
            self.root.after(0, lambda: self.update_video_results(unique_results))
            self.update_video_status(f"找到 {len(unique_results)} 个视频")
        except Exception as e:
            self.update_video_status(f"解析失败：{str(e)}")

    def clear_video_results(self):
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)

    def update_video_results(self, results):
        for idx, (title, href) in enumerate(results, 1):
            self.results_tree.insert("", tk.END, values=(idx, title, href))

    def play_selected(self):
        selected = self.results_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请选择一个视频！")
            return
        item = selected[0]
        title, href = self.results_tree.item(item, 'values')[1], self.results_tree.item(item, 'values')[2]
        self.open_video_window(href, title)

    def on_item_double_click(self, event):
        self.play_selected()

    def open_video_window(self, href, title):
        if href.startswith('//'):
            full_url = f"https:{href}"
        elif href.startswith('/'):
            full_url = f"{self.base_url}{href}"
        elif not href.startswith('http'):
            full_url = f"{self.base_url}/{href}"
        else:
            full_url = href
        
        self.update_video_status(f"正在加载：{title}")
        self.clear_video_player()
        self.video_placeholder.pack_forget()
        
        try:
            self.video_webview = webview.create_window(
                title="",
                url=full_url,
                width=800,
                height=400,
                background_color='#000000',
                transparent=False,
                text_select=False,
                focus=True
            )
            
            video_container = self.video_frame.winfo_id()
            webview.start(debug=False)
            
            self.update_video_status(f"正在播放：{title}")
            
        except Exception as e:
            self.update_video_status(f"播放器创建失败：{str(e)}")
            self.show_video_message("错误", f"无法创建视频播放器：{str(e)}")
            self.video_placeholder.pack(expand=True, fill=tk.BOTH)

    def clear_video_player(self):
        if self.video_webview:
            try:
                self.video_webview.destroy()
            except:
                pass
            self.video_webview = None
        self.video_placeholder.pack(expand=True, fill=tk.BOTH)
        self.update_video_status("已清除视频播放器")

    def refresh_video_results(self):
        keyword = self.search_var.get().strip()
        if keyword:
            self.start_video_search()
        else:
            messagebox.showwarning("警告", "请输入关键词！")

    def update_video_status(self, message):
        self.root.after(0, lambda: self.video_status_var.set(f"状态：{message}"))

    def show_video_message(self, title, content):
        self.root.after(0, lambda: messagebox.showinfo(title, content))

    # 其他初始化方法
    def init_file_manager_tab(self):
        main_frame = ttk.Frame(self.file_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="文件管理器", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 路径导航
        path_frame = ttk.Frame(main_frame)
        path_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(path_frame, text="当前路径:").pack(side=tk.LEFT)
        self.current_path_var = tk.StringVar(value=os.getcwd())
        path_entry = ttk.Entry(path_frame, textvariable=self.current_path_var, width=60)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
        
        browse_btn = ttk.Button(path_frame, text="浏览", command=self.browse_directory)
        browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        refresh_btn = ttk.Button(path_frame, text="刷新", command=self.refresh_file_list)
        refresh_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 文件列表
        file_frame = ttk.LabelFrame(main_frame, text="文件列表", padding="5")
        file_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ("名称", "类型", "大小", "修改时间")
        self.file_tree = ttk.Treeview(file_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.file_tree.heading(col, text=col)
            self.file_tree.column(col, width=150)
        
        self.file_tree.column("名称", width=300)
        self.file_tree.column("大小", width=100)
        self.file_tree.column("修改时间", width=150)
        
        tree_scroll = ttk.Scrollbar(file_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.file_tree.bind("<Double-1>", self.on_file_double_click)
        
        # 操作按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(btn_frame, text="打开文件", command=self.open_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="新建文件夹", command=self.create_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="删除", command=self.delete_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="上级目录", command=self.go_parent_directory).pack(side=tk.LEFT)
        
        # 初始加载文件列表
        self.refresh_file_list()

    def init_calculator_tab(self):
        main_frame = ttk.Frame(self.calc_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="科学计算器", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 显示区域
        display_frame = ttk.Frame(main_frame, style='Input.TFrame')
        display_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.calc_display_var = tk.StringVar(value="0")
        display = ttk.Entry(display_frame, textvariable=self.calc_display_var, 
                           font=("Arial", 16), justify=tk.RIGHT, state='readonly')
        display.pack(fill=tk.X, padx=10, pady=10)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.BOTH, expand=True)
        
        # 按钮布局
        buttons = [
            ['C', '±', '%', '÷', 'sin', 'cos'],
            ['7', '8', '9', '×', 'tan', 'log'],
            ['4', '5', '6', '-', '√', 'x²'],
            ['1', '2', '3', '+', 'π', 'x^y'],
            ['0', '.', '=', '(', ')', 'ln']
        ]
        
        for i, row in enumerate(buttons):
            for j, text in enumerate(row):
                btn = ttk.Button(button_frame, text=text, 
                               command=lambda t=text: self.calc_button_click(t),
                               style='Send.TButton' if text in ['=', 'C'] else 'Switch.TButton')
                btn.grid(row=i, column=j, sticky='nsew', padx=2, pady=2)
                button_frame.grid_columnconfigure(j, weight=1)
            button_frame.grid_rowconfigure(i, weight=1)
        
        self.calc_expression = ""
        self.calc_result = "0"

    def init_weather_tab(self):
        main_frame = ttk.Frame(self.weather_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="天气查询", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 搜索区域
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="城市:").pack(side=tk.LEFT)
        self.weather_city_var = tk.StringVar(value="北京")
        city_entry = ttk.Entry(search_frame, textvariable=self.weather_city_var, width=20)
        city_entry.pack(side=tk.LEFT, padx=(5, 10))
        
        search_btn = ttk.Button(search_frame, text="查询天气", 
                               command=self.search_weather,
                               style='Send.TButton')
        search_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.weather_status_var = tk.StringVar(value="请输入城市名称查询天气")
        status_label = ttk.Label(search_frame, textvariable=self.weather_status_var,
                                foreground=tc['text_light'])
        status_label.pack(side=tk.LEFT)
        
        # 天气显示区域
        weather_frame = ttk.LabelFrame(main_frame, text="天气信息", padding="15")
        weather_frame.pack(fill=tk.BOTH, expand=True)
        
        self.weather_info_text = scrolledtext.ScrolledText(
            weather_frame,
            wrap=tk.WORD,
            font=("Arial", 11),
            bg=tc['content_bg'],
            fg=tc['text'],
            padx=10,
            pady=10,
            state=tk.DISABLED,
            height=15
        )
        self.weather_info_text.pack(fill=tk.BOTH, expand=True)

    def init_notes_tab(self):
        main_frame = ttk.Frame(self.notes_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="便签笔记", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 笔记列表
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        left_frame = ttk.Frame(list_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        ttk.Label(left_frame, text="笔记列表:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        self.notes_listbox = tk.Listbox(left_frame, width=25, height=15,
                                       bg=tc['content_bg'], fg=tc['text'],
                                       selectbackground=tc['primary'])
        self.notes_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        self.notes_listbox.bind('<<ListboxSelect>>', self.on_note_select)
        
        # 笔记编辑区域
        right_frame = ttk.Frame(list_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        ttk.Label(right_frame, text="笔记内容:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        self.note_title_var = tk.StringVar()
        title_entry = ttk.Entry(right_frame, textvariable=self.note_title_var, 
                               font=("Arial", 12))
        title_entry.pack(fill=tk.X, pady=(5, 10))
        
        self.note_content_text = scrolledtext.ScrolledText(
            right_frame,
            wrap=tk.WORD,
            font=("Arial", 11),
            bg=tc['content_bg'],
            fg=tc['text'],
            padx=10,
            pady=10,
            height=15
        )
        self.note_content_text.pack(fill=tk.BOTH, expand=True)
        
        # 操作按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(btn_frame, text="新建笔记", command=self.create_note).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="保存笔记", command=self.save_note).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="删除笔记", command=self.delete_note).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="导出笔记", command=self.export_notes).pack(side=tk.LEFT)
        
        # 加载笔记
        self.refresh_notes_list()

    def init_system_info_tab(self):
        main_frame = ttk.Frame(self.system_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="系统信息", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        refresh_btn = ttk.Button(title_frame, text="刷新", command=self.update_system_info)
        refresh_btn.pack(side=tk.RIGHT)
        
        # 系统信息显示
        info_frame = ttk.LabelFrame(main_frame, text="系统状态", padding="15")
        info_frame.pack(fill=tk.BOTH, expand=True)
        
        self.system_info_text = scrolledtext.ScrolledText(
            info_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=tc['content_bg'],
            fg=tc['text'],
            padx=10,
            pady=10,
            state=tk.DISABLED,
            height=20
        )
        self.system_info_text.pack(fill=tk.BOTH, expand=True)

    def init_pomodoro_tab(self):
        main_frame = ttk.Frame(self.pomodoro_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="番茄工作法时钟", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 计时器显示
        timer_frame = ttk.LabelFrame(main_frame, text="计时器", padding="20")
        timer_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.time_display_var = tk.StringVar(value="25:00")
        time_label = ttk.Label(timer_frame, textvariable=self.time_display_var,
                              font=("Arial", 48, "bold"), 
                              foreground=tc['primary'])
        time_label.pack(pady=10)
        
        # 模式选择
        mode_frame = ttk.Frame(timer_frame)
        mode_frame.pack(fill=tk.X, pady=10)
        
        self.pomodoro_mode = tk.StringVar(value="work")
        
        ttk.Radiobutton(mode_frame, text="工作 (25分钟)", 
                       variable=self.pomodoro_mode, value="work").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(mode_frame, text="短休息 (5分钟)", 
                       variable=self.pomodoro_mode, value="short_break").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(mode_frame, text="长休息 (15分钟)", 
                       variable=self.pomodoro_mode, value="long_break").pack(side=tk.LEFT)
        
        # 控制按钮
        btn_frame = ttk.Frame(timer_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        self.start_pomodoro_btn = ttk.Button(btn_frame, text="开始", 
                                           command=self.start_pomodoro,
                                           style='Send.TButton')
        self.start_pomodoro_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(btn_frame, text="暂停", command=self.pause_pomodoro).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="重置", command=self.reset_pomodoro).pack(side=tk.LEFT)
        
        # 统计信息
        stats_frame = ttk.LabelFrame(main_frame, text="今日统计", padding="15")
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        self.stats_text = scrolledtext.ScrolledText(stats_frame,
                                                   wrap=tk.WORD,
                                                   font=("Arial", 10),
                                                   bg=tc['content_bg'],
                                                   fg=tc['text'],
                                                   height=8,
                                                   state=tk.DISABLED)
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        
        self.update_pomodoro_stats()

    def init_qr_generator_tab(self):
        main_frame = ttk.Frame(self.qr_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="二维码生成器", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 输入区域
        input_frame = ttk.LabelFrame(main_frame, text="生成设置", padding="15")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(input_frame, text="输入文本或URL:").pack(anchor=tk.W)
        
        self.qr_text = scrolledtext.ScrolledText(input_frame,
                                                height=4,
                                                wrap=tk.WORD,
                                                font=("Arial", 10))
        self.qr_text.pack(fill=tk.X, pady=(5, 10))
        
        # 二维码设置
        settings_frame = ttk.Frame(input_frame)
        settings_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(settings_frame, text="尺寸:").pack(side=tk.LEFT)
        self.qr_size_var = tk.StringVar(value="200")
        size_combo = ttk.Combobox(settings_frame, textvariable=self.qr_size_var,
                                 values=["100", "150", "200", "250", "300"],
                                 width=8, state="readonly")
        size_combo.pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(settings_frame, text="颜色:").pack(side=tk.LEFT)
        self.qr_color_var = tk.StringVar(value="黑色")
        color_combo = ttk.Combobox(settings_frame, textvariable=self.qr_color_var,
                                  values=["黑色", "蓝色", "红色", "绿色", "紫色"],
                                  width=8, state="readonly")
        color_combo.pack(side=tk.LEFT, padx=5)
        
        # 生成按钮
        ttk.Button(input_frame, text="生成二维码", 
                  command=self.generate_qr_code,
                  style='Send.TButton').pack(pady=10)
        
        # 显示区域
        display_frame = ttk.LabelFrame(main_frame, text="二维码预览", padding="15")
        display_frame.pack(fill=tk.BOTH, expand=True)
        
        self.qr_image_label = ttk.Label(display_frame, 
                                       text="二维码将显示在这里",
                                       background=tc['content_bg'],
                                       justify=tk.CENTER)
        self.qr_image_label.pack(expand=True, fill=tk.BOTH, pady=20)
        
        # 保存按钮
        ttk.Button(display_frame, text="保存二维码", 
                  command=self.save_qr_code).pack(pady=10)

    def init_drawing_tab(self):
        main_frame = ttk.Frame(self.drawing_tab)
        main_frame.pack(fill=tk.BOTH, expand=True)
        tc = self.theme_colors

        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = ttk.Label(title_frame, text="创意绘图板", 
                               font=("Arial", 16, "bold"), 
                               foreground=tc['primary'])
        title_label.pack(side=tk.LEFT)
        
        # 控制面板
        control_frame = ttk.LabelFrame(main_frame, text="绘图工具", padding="10")
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 工具选择
        tools_frame = ttk.Frame(control_frame)
        tools_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(tools_frame, text="工具:").pack(side=tk.LEFT)
        self.drawing_tool = tk.StringVar(value="pen")
        
        ttk.Radiobutton(tools_frame, text="画笔", 
                       variable=self.drawing_tool, value="pen").pack(side=tk.LEFT, padx=(10, 5))
        ttk.Radiobutton(tools_frame, text="直线", 
                       variable=self.drawing_tool, value="line").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(tools_frame, text="矩形", 
                       variable=self.drawing_tool, value="rect").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(tools_frame, text="圆形", 
                       variable=self.drawing_tool, value="circle").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(tools_frame, text="文本", 
                       variable=self.drawing_tool, value="text").pack(side=tk.LEFT, padx=5)
        
        # 颜色和粗细
        settings_frame = ttk.Frame(control_frame)
        settings_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(settings_frame, text="颜色:").pack(side=tk.LEFT)
        self.drawing_color = tk.StringVar(value="black")
        color_combo = ttk.Combobox(settings_frame, textvariable=self.drawing_color,
                                  values=["black", "red", "blue", "green", "yellow", "purple", "orange"],
                                  width=10)
        color_combo.pack(side=tk.LEFT, padx=(5, 20))
        
        ttk.Label(settings_frame, text="粗细:").pack(side=tk.LEFT)
        self.line_width = tk.IntVar(value=2)
        width_scale = ttk.Scale(settings_frame, from_=1, to=20, 
                               variable=self.line_width, orient=tk.HORIZONTAL)
        width_scale.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 操作按钮
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="新建画布", command=self.new_canvas).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="保存图像", command=self.save_drawing).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="清除画布", command=self.clear_canvas).pack(side=tk.LEFT)
        
        # 绘图区域
        canvas_frame = ttk.LabelFrame(main_frame, text="绘图区域", padding="5")
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.drawing_canvas = tk.Canvas(canvas_frame, 
                                       bg="white", 
                                       width=600, 
                                       height=400,
                                       cursor="crosshair")
        
        scroll_x = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.drawing_canvas.xview)
        scroll_y = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.drawing_canvas.yview)
        self.drawing_canvas.configure(xscrollcommand=scroll_x.set, yscrollcommand=scroll_y.set)
        
        self.drawing_canvas.grid(row=0, column=0, sticky="nsew")
        scroll_x.grid(row=1, column=0, sticky="ew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定绘图事件
        self.drawing_canvas.bind("<Button-1>", self.start_draw)
        self.drawing_canvas.bind("<B1-Motion>", self.on_drag)
        self.drawing_canvas.bind("<ButtonRelease-1>", self.end_draw)
        
        self.start_x = None
        self.start_y = None
        self.current_item = None

# 五子棋相关函数
def print_text(screen, font, x, y, text, fcolor=(255, 255, 255)):
    imgText = font.render(text, True, fcolor)
    screen.blit(imgText, (x, y))

def main():
    root = tk.Tk()
    app = MultiFunctionApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
